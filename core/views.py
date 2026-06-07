from django.shortcuts import render, redirect
from .models import Group, GroupMember, Expense, ExpenseSplit
from django.contrib.auth.models import User
from decimal import Decimal
from django.db.models import Sum
from django.contrib.auth.decorators import login_required


# ---------------- DASHBOARD ----------------

@login_required
def dashboard(request):
    groups = Group.objects.filter(members=request.user)

    return render(request, "dashboard.html", {
        "groups": groups
    })


# ---------------- CREATE GROUP ----------------

@login_required
def create_group(request):

    users = User.objects.exclude(id=request.user.id)

    if request.method == "POST":

        name = request.POST.get("name")
        members = request.POST.getlist("members")

        group = Group.objects.create(name=name)

        group.members.add(request.user)

        for user_id in members:
            user = User.objects.get(id=user_id)
            group.members.add(user)

        return redirect("/")

    return render(request, "create_group.html", {
        "users": users
    })


# ---------------- GROUP DETAIL ----------------

@login_required
def group_detail(request, group_id):

    group = Group.objects.get(id=group_id)

    if request.user not in group.members.all():
        return redirect("/")

    expenses = Expense.objects.filter(group=group)

    return render(request, "group_detail.html", {
        "group": group,
        "expenses": expenses
    })


# ---------------- ADD EXPENSE ----------------

@login_required
def add_expense(request, group_id):

    group = Group.objects.get(id=group_id)

    if request.user not in group.members.all():
        return redirect("/")

    users = group.members.all()

    if request.method == "POST":

        paid_by_id = request.POST.get("paid_by")

        amount_value = request.POST.get("amount")

        if not amount_value:
            return redirect(f"/group/{group_id}/")

        amount = Decimal(amount_value)

        description = request.POST.get("description")
        split_type = request.POST.get("split_type")

        paid_by = User.objects.get(id=paid_by_id)

        expense = Expense.objects.create(
            group=group,
            paid_by=paid_by,
            amount=amount,
            description=description
        )

        participants = request.POST.getlist("participants")
        users = User.objects.filter(id__in=participants)

        if users.count() == 0:
            return redirect(f"/group/{group_id}/")

        # -------- EQUAL SPLIT --------

        if split_type == "equal":

            split_amount = amount / users.count()

            for user in users:
                ExpenseSplit.objects.create(
                    expense=expense,
                    user=user,
                    amount_owed=split_amount
                )

        # -------- CUSTOM SPLIT --------

        elif split_type == "custom":

            for user in users:

                share_value = request.POST.get(f"share_{user.id}", "0")

                if share_value == "":
                    share_value = "0"

                share = Decimal(share_value)

                ExpenseSplit.objects.create(
                    expense=expense,
                    user=user,
                    amount_owed=share
                )

        return redirect(f"/group/{group_id}/")

    return render(request, "add_expense.html", {
        "group": group,
        "users": users
    })


# ---------------- EXPENSE LIST ----------------

@login_required
def expense_list(request):

    expenses = Expense.objects.all()

    return render(request, "expense_list.html", {
        "expenses": expenses
    })


# ---------------- EXPENSE DETAIL ----------------

@login_required
def expense_detail(request, expense_id):

    expense = Expense.objects.get(id=expense_id)

    splits = ExpenseSplit.objects.filter(expense=expense)

    return render(request, "expense_detail.html", {
        "expense": expense,
        "splits": splits
    })


# ---------------- EDIT EXPENSE ----------------

@login_required
def edit_expense(request, expense_id):

    expense = Expense.objects.get(id=expense_id)
    group = expense.group

    if request.user not in group.members.all():
        return redirect("/")

    splits = ExpenseSplit.objects.filter(expense=expense)
    users = group.members.all()

    if request.method == "POST":

        amount_value = request.POST.get("amount")

        if not amount_value:
            return redirect(f"/expense/{expense.id}/")

        amount = Decimal(amount_value)

        description = request.POST.get("description")
        paid_by_id = request.POST.get("paid_by")

        paid_by = User.objects.get(id=paid_by_id)

        expense.amount = amount
        expense.description = description
        expense.paid_by = paid_by
        expense.save()

        splits.delete()

        participants = request.POST.getlist("participants")
        users = User.objects.filter(id__in=participants)

        split_type = request.POST.get("split_type")

        if split_type == "equal":

            split_amount = amount / users.count()

            for user in users:
                ExpenseSplit.objects.create(
                    expense=expense,
                    user=user,
                    amount_owed=split_amount
                )

        elif split_type == "custom":

            for user in users:

                share_value = request.POST.get(f"share_{user.id}", "0")

                if share_value == "":
                    share_value = "0"

                share = Decimal(share_value)

                ExpenseSplit.objects.create(
                    expense=expense,
                    user=user,
                    amount_owed=share
                )

        return redirect(f"/expense/{expense.id}/")

    return render(request, "edit_expense.html", {
        "expense": expense,
        "splits": splits,
        "users": users
    })


# ---------------- DELETE EXPENSE ----------------

@login_required
def delete_expense(request, expense_id):

    expense = Expense.objects.get(id=expense_id)
    group_id = expense.group.id

    expense.delete()

    return redirect(f"/group/{group_id}/")


# ---------------- GROUP BALANCES ----------------

@login_required
def group_balances(request, group_id):

    group = Group.objects.get(id=group_id)

    members = group.members.all()

    balances = []

    for user in members:

        total_paid = Expense.objects.filter(
            group=group,
            paid_by=user
        ).aggregate(Sum("amount"))["amount__sum"] or 0

        total_owes = ExpenseSplit.objects.filter(
            expense__group=group,
            user=user
        ).aggregate(Sum("amount_owed"))["amount_owed__sum"] or 0

        balance = total_paid - total_owes

        balances.append({
            "user": user,
            "paid": total_paid,
            "owes": total_owes,
            "balance": balance
        })

    return render(request, "group_balances.html", {
        "group": group,
        "balances": balances
    })


# ---------------- SETTLEMENTS ----------------

@login_required
def group_settlement(request, group_id):

    group = Group.objects.get(id=group_id)

    members = group.members.all()

    balances = {}

    for user in members:

        total_paid = Expense.objects.filter(
            group=group,
            paid_by=user
        ).aggregate(Sum("amount"))["amount__sum"] or 0

        total_owes = ExpenseSplit.objects.filter(
            expense__group=group,
            user=user
        ).aggregate(Sum("amount_owed"))["amount_owed__sum"] or 0

        balances[user.username] = total_paid - total_owes

    creditors = []
    debtors = []

    for user, balance in balances.items():

        if balance > 0:
            creditors.append([user, balance])

        elif balance < 0:
            debtors.append([user, -balance])

    settlements = []

    i = j = 0

    while i < len(debtors) and j < len(creditors):

        debtor_name, debt_amount = debtors[i]
        creditor_name, credit_amount = creditors[j]

        amount = min(debt_amount, credit_amount)

        settlements.append({
            "from": debtor_name,
            "to": creditor_name,
            "amount": amount
        })

        debtors[i][1] -= amount
        creditors[j][1] -= amount

        if debtors[i][1] == 0:
            i += 1

        if creditors[j][1] == 0:
            j += 1

    return render(request, "settlements.html", {
        "group": group,
        "settlements": settlements
    })