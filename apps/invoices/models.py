from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta


def default_due():
    return timezone.now().date() + timedelta(days=30)


class Invoice(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        PENDING = 'pending', 'Pending'
        PARTIAL = 'partial', 'Partially Paid'
        PAID = 'paid', 'Paid'
        OVERDUE = 'overdue', 'Overdue'
        CANCELLED = 'cancelled', 'Cancelled'

    reference = models.CharField(max_length=50, unique=True, blank=True)
    quotation = models.ForeignKey('quotations.Quotation', on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices')
    customer = models.ForeignKey('crm.Customer', on_delete=models.PROTECT, related_name='invoices')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='invoices_created')
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices_assigned')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    terms = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    issue_date = models.DateField(default=timezone.now)
    due_date = models.DateField(default=default_due)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    amount_paid = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    balance_due = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    currency = models.CharField(max_length=3, default='USD')
    sent_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.reference} - {self.title}"

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = self._generate_reference()
        super().save(*args, **kwargs)
        totals = self._compute_totals()
        new_status = self._compute_status(totals)
        update_fields = {**totals, 'status': new_status}
        # Update paid_at if newly paid
        if new_status == self.Status.PAID and not self.paid_at:
            update_fields['paid_at'] = timezone.now()
        Invoice.objects.filter(pk=self.pk).update(**update_fields)
        for k, v in update_fields.items():
            setattr(self, k, v)

    def _generate_reference(self):
        year = timezone.now().year
        last = Invoice.objects.filter(reference__startswith=f'INV-{year}-').count()
        return f"INV-{year}-{last + 1:04d}"

    def _compute_totals(self):
        D = Decimal
        items = list(self.items.all())
        subtotal = sum(item.line_total for item in items) or D('0')
        disc_pct = D(str(self.discount_percent))
        discount = subtotal * disc_pct / D('100')
        tax = sum(
            (item.line_total - item.line_total * disc_pct / D('100')) * D(str(item.tax_rate)) / D('100')
            for item in items
        ) or D('0')
        paid = sum(p.amount for p in self.payments.all()) or D('0')
        total = subtotal - discount + tax
        return {
            'subtotal': subtotal,
            'discount_amount': discount,
            'tax_amount': tax,
            'total': total,
            'amount_paid': paid,
            'balance_due': total - paid,
        }

    def _compute_status(self, totals):
        if self.status == self.Status.CANCELLED:
            return self.Status.CANCELLED
        today = timezone.now().date()
        bal = totals['balance_due']
        paid = totals['amount_paid']
        total = totals['total']
        if total > 0 and bal <= 0:
            return self.Status.PAID
        elif paid > 0:
            return self.Status.PARTIAL
        elif self.due_date and self.due_date < today and self.status != self.Status.DRAFT:
            return self.Status.OVERDUE
        return self.status

    @property
    def is_overdue(self):
        return self.due_date < timezone.now().date() and self.status not in ['paid', 'cancelled']


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('crm.Product', on_delete=models.SET_NULL, null=True, blank=True)
    description = models.CharField(max_length=500)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1'))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    unit = models.CharField(max_length=50, default='unit')
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'pk']

    @property
    def line_total(self):
        return self.quantity * self.unit_price

    @property
    def tax_amount(self):
        return self.line_total * Decimal(str(self.tax_rate)) / Decimal('100')


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        BANK_TRANSFER = 'bank_transfer', 'Bank Transfer'
        CREDIT_CARD = 'credit_card', 'Credit Card'
        CHEQUE = 'cheque', 'Cheque'
        OTHER = 'other', 'Other'

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    method = models.CharField(max_length=30, choices=Method.choices, default=Method.BANK_TRANSFER)
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    payment_date = models.DateField(default=timezone.now)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='payments_recorded')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-payment_date']

    def __str__(self):
        return f"Payment of {self.amount} for {self.invoice.reference}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.invoice.save()
