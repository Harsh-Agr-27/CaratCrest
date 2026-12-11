"""
URL configuration for CaratCrest project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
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
from django.contrib import admin
from django.urls import path

from loans import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.dashboard, name='dashboard'),
    path('loans/add/', views.add_mortgage, name='add_mortgage'),
    path('loans/', views.mortgage_list, name='mortgage_list'),
    path('loans/<int:loan_id>/repayment/', views.repayment, name='repayment'),
    path('repaid/', views.repaid_loans, name='repaid_loans'),
    path('repaid/<int:loan_id>/delete/', views.delete_repaid_loan, name='delete_repaid_loan'),
]
