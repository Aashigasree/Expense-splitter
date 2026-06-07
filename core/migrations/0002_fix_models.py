from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # Add related_name to Group.created_by
        migrations.AlterField(
            model_name='group',
            name='created_by',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='created_groups',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        # Add related_name to GroupMember.group
        migrations.AlterField(
            model_name='groupmember',
            name='group',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='memberships',
                to='core.group',
            ),
        ),
        # Add related_name to GroupMember.user
        migrations.AlterField(
            model_name='groupmember',
            name='user',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='group_memberships',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        # Add unique_together to GroupMember
        migrations.AlterUniqueTogether(
            name='groupmember',
            unique_together={('group', 'user')},
        ),
        # Add related_name to Expense.group
        migrations.AlterField(
            model_name='expense',
            name='group',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='expenses',
                to='core.group',
            ),
        ),
        # Add related_name to Expense.paid_by
        migrations.AlterField(
            model_name='expense',
            name='paid_by',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='expenses_paid',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        # Add ordering to Expense
        migrations.AlterModelOptions(
            name='expense',
            options={'ordering': ['-date', '-id']},
        ),
        # Add related_name to ExpenseSplit.expense
        migrations.AlterField(
            model_name='expensesplit',
            name='expense',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='splits',
                to='core.expense',
            ),
        ),
        # Add related_name to ExpenseSplit.user
        migrations.AlterField(
            model_name='expensesplit',
            name='user',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='expense_splits',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        # Add unique_together to ExpenseSplit
        migrations.AlterUniqueTogether(
            name='expensesplit',
            unique_together={('expense', 'user')},
        ),
    ]
