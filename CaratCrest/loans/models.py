from decimal import Decimal

from django.db import models


MONTHLY_INTEREST_RATE = Decimal("3.00")

MATERIAL_CHOICES = [
    ("Gold", "Gold"),
    ("Silver", "Silver"),
    ("Platinum", "Platinum"),
]

ARTICLE_CHOICES = [
    ("Anklet", "Anklet"),
    ("Bangles", "Bangles"),
    ("Bracelets", "Bracelets"),
    ("Chain", "Chain"),
    ("Earrings", "Earrings"),
    ("Necklace", "Necklace"),
    ("Ring", "Ring"),
    ("Other", "Other"),
]


class Mortgage(models.Model):
    date_of_issue = models.DateField(auto_now_add=True)
    customer_name = models.CharField(max_length=80)
    material = models.CharField(max_length=10, choices=MATERIAL_CHOICES)
    article_type = models.CharField(max_length=20, choices=ARTICLE_CHOICES)
    weight = models.DecimalField(max_digits=10, decimal_places=3)
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2)
    monthly_interest = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=MONTHLY_INTEREST_RATE,
        editable=False,
    )
    loan_period = models.PositiveIntegerField()

    class Meta:
        ordering = ["-date_of_issue", "-id"]

    def __str__(self):
        return f"{self.customer_name} - {self.material}"

    @property
    def customer_id(self):
        if self.pk is None:
            return ""
        return f"CC-{self.pk:06d}"

    @property
    def monthly_installment(self):
        return self.loan_amount * self.monthly_interest / 100

    @property
    def scheduled_total(self):
        return self.loan_amount + (self.monthly_installment * self.loan_period)


class RepaidLoan(models.Model):
    customer_id = models.CharField(max_length=16, default="", editable=False)
    customer_name = models.CharField(max_length=80)
    date_of_issue = models.DateField()
    date_of_repay = models.DateField()
    material = models.CharField(max_length=10)
    article_type = models.CharField(max_length=20)
    weight = models.DecimalField(max_digits=10, decimal_places=3)
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2)
    monthly_interest = models.DecimalField(max_digits=6, decimal_places=2)
    loan_period = models.PositiveIntegerField()
    repay_period = models.PositiveIntegerField()
    repay_amount = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ["-date_of_repay", "-id"]
