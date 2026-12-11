from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import (
    ARTICLE_CHOICES,
    MATERIAL_CHOICES,
    MONTHLY_INTEREST_RATE,
    Mortgage,
    RepaidLoan,
)


def dashboard(request):
    context = {
        "mortgage_count": Mortgage.objects.count(),
        "repaid_count": RepaidLoan.objects.count(),
        "recent_loans": Mortgage.objects.all()[:6],
        "gold_count": Mortgage.objects.filter(material="Gold").count(),
        "silver_count": Mortgage.objects.filter(material="Silver").count(),
        "platinum_count": Mortgage.objects.filter(material="Platinum").count(),
        "materials": MATERIAL_CHOICES,
        "article_types": ARTICLE_CHOICES,
        "monthly_interest_rate": MONTHLY_INTEREST_RATE,
    }
    return render(request, "loans/dashboard.html", context)


def add_mortgage(request):
    if request.method == "POST":
        try:
            name = request.POST.get("customer_name", "").strip().title()
            material = request.POST.get("material", "")
            article_type = request.POST.get("article_type", "")
            weight = Decimal(request.POST.get("weight", ""))
            loan_amount = Decimal(request.POST.get("loan_amount", ""))
            period = int(request.POST.get("loan_period", ""))

            if (
                not all([name, material, article_type])
                or material not in dict(MATERIAL_CHOICES)
                or article_type not in dict(ARTICLE_CHOICES)
                or weight <= 0
                or loan_amount <= 0
                or period <= 0
            ):
                raise ValueError

            mortgage = Mortgage.objects.create(
                customer_name=name,
                material=material,
                article_type=article_type,
                weight=weight,
                loan_amount=loan_amount,
                monthly_interest=MONTHLY_INTEREST_RATE,
                loan_period=period,
            )
            messages.success(
                request,
                f"Mortgage added successfully. Customer ID: {mortgage.customer_id}",
            )
        except (InvalidOperation, ValueError, TypeError):
            messages.error(request, "Please enter valid values in every field.")
        return redirect("dashboard")
    return redirect("dashboard")


def mortgage_list(request):
    loans = Mortgage.objects.all()
    material = request.GET.get("material", "")
    search = request.GET.get("search", "").strip()

    if material:
        loans = loans.filter(material=material)
    if search:
        customer_id_suffix = search.upper().removeprefix("CC-")
        if search.upper().startswith("CC-") and customer_id_suffix.isdigit():
            loans = loans.filter(pk=int(customer_id_suffix))
        else:
            loans = loans.filter(
                Q(customer_name__icontains=search)
                | Q(article_type__icontains=search)
            )

    context = {
        "loans": loans,
        "materials": MATERIAL_CHOICES,
        "selected_material": material,
        "search": search,
    }
    return render(request, "loans/mortgages.html", context)


def repayment(request, loan_id):
    mortgage = get_object_or_404(Mortgage, pk=loan_id)
    repay_period = (date.today().year - mortgage.date_of_issue.year) * 12 + date.today().month - mortgage.date_of_issue.month
    repay_period = max(repay_period, 0)
    repay_amount = mortgage.loan_amount + mortgage.loan_amount * mortgage.monthly_interest * Decimal(repay_period) / 100

    if request.method == "POST":
        RepaidLoan.objects.create(
            customer_id=mortgage.customer_id,
            customer_name=mortgage.customer_name,
            date_of_issue=mortgage.date_of_issue,
            date_of_repay=date.today(),
            material=mortgage.material,
            article_type=mortgage.article_type,
            weight=mortgage.weight,
            loan_amount=mortgage.loan_amount,
            monthly_interest=mortgage.monthly_interest,
            loan_period=mortgage.loan_period,
            repay_period=repay_period,
            repay_amount=repay_amount,
        )
        mortgage.delete()
        messages.success(request, f"{mortgage.customer_name}'s repayment was completed.")
        return redirect("repaid_loans")

    context = {
        "mortgage": mortgage,
        "repay_period": repay_period,
        "repay_amount": repay_amount,
    }
    return render(request, "loans/repayment.html", context)


def repaid_loans(request):
    loans = RepaidLoan.objects.all()
    search = request.GET.get("search", "").strip()
    if search:
        loans = loans.filter(
            Q(customer_name__icontains=search)
            | Q(material__icontains=search)
            | Q(article_type__icontains=search)
            | Q(customer_id__iexact=search)
        )
    return render(request, "loans/repaid.html", {"loans": loans, "search": search})


@require_POST
def delete_repaid_loan(request, loan_id):
    loan = get_object_or_404(RepaidLoan, pk=loan_id)
    customer_name = loan.customer_name
    loan.delete()
    messages.success(request, f"{customer_name}'s repayment record was deleted.")

    search = request.POST.get("search", "").strip()
    redirect_url = reverse("repaid_loans")
    if search:
        redirect_url = f"{redirect_url}?{urlencode({'search': search})}"
    return redirect(redirect_url)
