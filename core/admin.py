from django.contrib import admin
from .models import Group, GroupMember, Expense, ExpenseSplit


class GroupMemberInline(admin.TabularInline):
    model = GroupMember
    extra = 1


class ExpenseSplitInline(admin.TabularInline):
    model = ExpenseSplit
    extra = 0


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_by', 'created_at')
    inlines = [GroupMemberInline]


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('description', 'group', 'paid_by', 'amount', 'date')
    list_filter = ('group',)
    inlines = [ExpenseSplitInline]


@admin.register(GroupMember)
class GroupMemberAdmin(admin.ModelAdmin):
    list_display = ('user', 'group')


@admin.register(ExpenseSplit)
class ExpenseSplitAdmin(admin.ModelAdmin):
    list_display = ('user', 'expense', 'amount_owed')
