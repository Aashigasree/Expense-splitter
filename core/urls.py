"""
URL configuration for Expensesplitter project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path
from . import views

urlpatterns = [
    path("", views.add_expense, name="add_expense"),  # homepage
    path("expenses/", views.expense_list, name="expense_list"),
    path("group/<int:group_id>/balances/", views.group_balances, name="group_balances"),
    path("group/<int:group_id>/settlements/", views.group_settlement, name="group_settlement"),
    path("expense/<int:expense_id>/", views.expense_detail, name="expense_detail"),
    path("expense/<int:expense_id>/edit/", views.edit_expense, name="edit_expense"),
    path("expense/<int:expense_id>/delete/", views.delete_expense, name="delete_expense"),
    path("dashboard/", views.dashboard),
    path("group/create/", views.create_group),
    path("group/<int:group_id>/", views.group_detail),
]