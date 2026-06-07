from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Sum
from decimal import Decimal, InvalidOperation

from .models import Group, GroupMember, Expense, ExpenseSplit


# ─── Helpers ────────────────────────────────────────────────────────────────

def _get_group_for_member(group_id, user):
    """Return group if user is a member, else redirect sentinel None."""
    group = get_object_or_404(Group, id=group_id)
    if not group.is_member(user):
        return None
    return group


def _compute_balances(group):
    """Return list of balance dicts for every group member."""
    balances = []
    for user in group.get_members():
        paid = Expense.objects.filter(group=group, paid_by=user).aggregate(
            total=Sum('amount'))['total'] or Decimal('0')
        owes = ExpenseSplit.objects.filter(expense__group=group, user=user).aggregate(
            total=Sum('amount_owed'))['total'] or Decimal('0')
        balances.append({
            'user': user,
            'paid': paid,
            'owes': owes,
            'balance': paid - owes,
        })
    return balances


def _parse_decimal(value, default='0'):
    """Safely parse a decimal from a string."""
    try:
        return Decimal(str(value).strip() or default)
    except (InvalidOperation, ValueError):
        return Decimal(default)


def _save_splits(expense, participants_qs, split_type, post_data):
    """Delete old splits and create new ones based on split_type."""
    expense.splits.all().delete()

    if split_type == 'equal':
        count = participants_qs.count()
        if count == 0:
            return
        split_amount = expense.amount / count
        for user in participants_qs:
            ExpenseSplit.objects.create(expense=expense, user=user, amount_owed=split_amount)

    elif split_type == 'custom':
        for user in participants_qs:
            share = _parse_decimal(post_data.get(f'share_{user.id}', '0'))
            ExpenseSplit.objects.create(expense=expense, user=user, amount_owed=share)


# ─── Dashboard ──────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    # Only show groups the logged-in user belongs to
    groups = Group.objects.filter(memberships__user=request.user).distinct()
    return render(request, 'dashboard.html', {'groups': groups})


# ─── Create Group ────────────────────────────────────────────────────────────

@login_required
def create_group(request):
    users = User.objects.exclude(id=request.user.id).order_by('username')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        if not name:
            messages.error(request, 'Group name is required.')
            return render(request, 'create_group.html', {'users': users})

        group = Group.objects.create(name=name, created_by=request.user)
        # Creator is always a member
        GroupMember.objects.create(group=group, user=request.user)

        for user_id in request.POST.getlist('members'):
            try:
                user = User.objects.get(id=user_id)
                GroupMember.objects.get_or_create(group=group, user=user)
            except User.DoesNotExist:
                pass

        messages.success(request, f'Group "{name}" created successfully.')
        return redirect('dashboard')

    return render(request, 'create_group.html', {'users': users})


# ─── Group Detail ────────────────────────────────────────────────────────────

@login_required
def group_detail(request, group_id):
    group = _get_group_for_member(group_id, request.user)
    if group is None:
        messages.error(request, 'You are not a member of that group.')
        return redirect('dashboard')

    expenses = group.expenses.select_related('paid_by').all()
    members = group.get_members()
    return render(request, 'group_detail.html', {
        'group': group,
        'expenses': expenses,
        'members': members,
    })


# ─── Add Expense ─────────────────────────────────────────────────────────────

@login_required
def add_expense(request, group_id):
    group = _get_group_for_member(group_id, request.user)
    if group is None:
        messages.error(request, 'You are not a member of that group.')
        return redirect('dashboard')

    members = group.get_members()

    if request.method == 'POST':
        description = request.POST.get('description', '').strip()
        amount_value = request.POST.get('amount', '').strip()
        paid_by_id = request.POST.get('paid_by')
        split_type = request.POST.get('split_type', 'equal')
        participant_ids = request.POST.getlist('participants')

        # Validation
        if not description:
            messages.error(request, 'Description is required.')
            return render(request, 'add_expense.html', {'group': group, 'users': members})

        amount = _parse_decimal(amount_value)
        if amount <= 0:
            messages.error(request, 'Amount must be greater than zero.')
            return render(request, 'add_expense.html', {'group': group, 'users': members})

        if not participant_ids:
            messages.error(request, 'Select at least one participant.')
            return render(request, 'add_expense.html', {'group': group, 'users': members})

        try:
            paid_by = User.objects.get(id=paid_by_id)
        except (User.DoesNotExist, TypeError, ValueError):
            messages.error(request, 'Invalid payer selected.')
            return render(request, 'add_expense.html', {'group': group, 'users': members})

        expense = Expense.objects.create(
            group=group,
            paid_by=paid_by,
            amount=amount,
            description=description,
        )

        participants = User.objects.filter(id__in=participant_ids)
        _save_splits(expense, participants, split_type, request.POST)

        messages.success(request, f'Expense "{description}" added.')
        return redirect('group_detail', group_id=group.id)

    return render(request, 'add_expense.html', {'group': group, 'users': members})


# ─── Expense Detail ──────────────────────────────────────────────────────────

@login_required
def expense_detail(request, expense_id):
    expense = get_object_or_404(Expense, id=expense_id)
    group = _get_group_for_member(expense.group.id, request.user)
    if group is None:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')

    splits = expense.splits.select_related('user').all()
    return render(request, 'expense_detail.html', {'expense': expense, 'splits': splits})


# ─── Edit Expense ────────────────────────────────────────────────────────────

@login_required
def edit_expense(request, expense_id):
    expense = get_object_or_404(Expense, id=expense_id)
    group = _get_group_for_member(expense.group.id, request.user)
    if group is None:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')

    members = group.get_members()
    existing_splits = expense.splits.select_related('user').all()
    # Build a dict of existing split amounts for pre-filling the form
    split_map = {s.user_id: s.amount_owed for s in existing_splits}

    if request.method == 'POST':
        description = request.POST.get('description', '').strip()
        amount_value = request.POST.get('amount', '').strip()
        paid_by_id = request.POST.get('paid_by')
        split_type = request.POST.get('split_type', 'equal')
        participant_ids = request.POST.getlist('participants')

        amount = _parse_decimal(amount_value)
        if amount <= 0:
            messages.error(request, 'Amount must be greater than zero.')
            return render(request, 'edit_expense.html', {
                'expense': expense, 'splits': existing_splits, 'users': members, 'split_map': split_map,
            })

        if not participant_ids:
            messages.error(request, 'Select at least one participant.')
            return render(request, 'edit_expense.html', {
                'expense': expense, 'splits': existing_splits, 'users': members, 'split_map': split_map,
            })

        try:
            paid_by = User.objects.get(id=paid_by_id)
        except (User.DoesNotExist, TypeError, ValueError):
            messages.error(request, 'Invalid payer selected.')
            return render(request, 'edit_expense.html', {
                'expense': expense, 'splits': existing_splits, 'users': members, 'split_map': split_map,
            })

        expense.description = description
        expense.amount = amount
        expense.paid_by = paid_by
        expense.save()

        participants = User.objects.filter(id__in=participant_ids)
        _save_splits(expense, participants, split_type, request.POST)

        messages.success(request, 'Expense updated.')
        return redirect('expense_detail', expense_id=expense.id)

    return render(request, 'edit_expense.html', {
        'expense': expense,
        'splits': existing_splits,
        'users': members,
        'split_map': split_map,
    })


# ─── Delete Expense ──────────────────────────────────────────────────────────

@login_required
def delete_expense(request, expense_id):
    expense = get_object_or_404(Expense, id=expense_id)
    group = _get_group_for_member(expense.group.id, request.user)
    if group is None:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')

    if request.method == 'POST':
        group_id = expense.group.id
        expense.delete()
        messages.success(request, 'Expense deleted.')
        return redirect('group_detail', group_id=group_id)

    return render(request, 'confirm_delete.html', {'expense': expense})


# ─── Group Balances ──────────────────────────────────────────────────────────

@login_required
def group_balances(request, group_id):
    group = _get_group_for_member(group_id, request.user)
    if group is None:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')

    balances = _compute_balances(group)
    return render(request, 'group_balances.html', {'group': group, 'balances': balances})


# ─── Settlements ─────────────────────────────────────────────────────────────

@login_required
def group_settlement(request, group_id):
    group = _get_group_for_member(group_id, request.user)
    if group is None:
        messages.error(request, 'Access denied.')
        return redirect('dashboard')

    raw_balances = _compute_balances(group)

    creditors = [[b['user'].username, b['balance']] for b in raw_balances if b['balance'] > 0]
    debtors = [[b['user'].username, -b['balance']] for b in raw_balances if b['balance'] < 0]

    settlements = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        debtor_name, debt_amount = debtors[i]
        creditor_name, credit_amount = creditors[j]
        amount = min(debt_amount, credit_amount)
        settlements.append({'from': debtor_name, 'to': creditor_name, 'amount': round(amount, 2)})
        debtors[i][1] -= amount
        creditors[j][1] -= amount
        if debtors[i][1] <= Decimal('0.01'):
            i += 1
        if creditors[j][1] <= Decimal('0.01'):
            j += 1

    return render(request, 'settlements.html', {'group': group, 'settlements': settlements})
