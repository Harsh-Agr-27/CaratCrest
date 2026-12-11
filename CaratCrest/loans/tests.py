from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Mortgage, RepaidLoan


class MortgageWorkflowTests(TestCase):
    def mortgage_data(self, customer_name):
        return {
            "customer_name": customer_name,
            "material": "Gold",
            "article_type": "Ring",
            "weight": "12.5",
            "loan_amount": "10000",
            "monthly_interest": "99",
            "loan_period": "6",
        }

    def test_new_mortgages_have_generated_ids_and_fixed_interest(self):
        self.client.post(reverse("add_mortgage"), self.mortgage_data("Asha Rao"))
        self.client.post(reverse("add_mortgage"), self.mortgage_data("Mira Shah"))

        first, second = Mortgage.objects.order_by("id")
        self.assertEqual(first.monthly_interest, 3)
        self.assertEqual(second.monthly_interest, 3)
        self.assertNotEqual(first.customer_id, second.customer_id)
        self.assertRegex(first.customer_id, r"^CC-\d{6}$")
        self.assertContains(
            self.client.get(reverse("mortgage_list"), {"search": first.customer_id}),
            first.customer_id,
        )

    def test_dashboard_hides_portfolio_totals_and_greeting(self):
        response = self.client.get(reverse("dashboard"))

        self.assertContains(response, "View All Mortgage Detail")
        self.assertContains(response, "Gold")
        self.assertContains(response, "Generate Bill")
        self.assertNotContains(response, "Good morning")
        self.assertNotContains(response, "Loan portfolio")
        self.assertNotContains(response, "Repayment value")
        self.assertContains(response, "Loan calculator")

    def test_repayment_keeps_the_mortgage_customer_id(self):
        self.client.post(reverse("add_mortgage"), self.mortgage_data("Asha Rao"))
        mortgage = Mortgage.objects.get()
        customer_id = mortgage.customer_id

        response = self.client.post(reverse("repayment", args=[mortgage.pk]))

        self.assertRedirects(response, reverse("repaid_loans"))
        repaid_loan = RepaidLoan.objects.get()
        self.assertEqual(repaid_loan.customer_id, customer_id)
        self.assertEqual(repaid_loan.monthly_interest, 3)
        self.assertFalse(Mortgage.objects.exists())
        self.assertContains(self.client.get(reverse("repaid_loans")), customer_id)

    def test_repaid_history_record_can_be_deleted_with_post(self):
        loan = RepaidLoan.objects.create(
            customer_name="Asha Rao",
            date_of_issue=date(2026, 1, 1),
            date_of_repay=date(2026, 2, 1),
            material="Gold",
            article_type="Ring",
            weight=Decimal("12.500"),
            loan_amount=Decimal("10000.00"),
            monthly_interest=Decimal("3.00"),
            loan_period=6,
            repay_period=1,
            repay_amount=Decimal("10300.00"),
        )
        delete_url = reverse("delete_repaid_loan", args=[loan.pk])

        history_response = self.client.get(reverse("repaid_loans"))
        self.assertContains(history_response, "data-confirm-delete")
        self.assertContains(history_response, "Delete Asha Rao repayment record")
        self.assertEqual(self.client.get(delete_url).status_code, 405)
        self.assertTrue(RepaidLoan.objects.filter(pk=loan.pk).exists())

        response = self.client.post(delete_url, {"search": "Asha"})

        self.assertRedirects(response, f"{reverse('repaid_loans')}?search=Asha")
        self.assertFalse(RepaidLoan.objects.filter(pk=loan.pk).exists())
