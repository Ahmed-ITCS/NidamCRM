from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta


def default_validity():
    return timezone.now().date() + timedelta(days=30)


class Quotation(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        SENT = 'sent', 'Sent'
        ACCEPTED = 'accepted', 'Accepted'
        REJECTED = 'rejected', 'Rejected'
        EXPIRED = 'expired', 'Expired'

    reference = models.CharField(max_length=50, unique=True, blank=True)
    version = models.PositiveIntegerField(default=1)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='versions')
    customer = models.ForeignKey('crm.Customer', on_delete=models.PROTECT, related_name='quotations')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='quotations_created')
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='quotations_assigned')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    terms = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    issue_date = models.DateField(default=timezone.now)
    valid_until = models.DateField(default=default_validity)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0'))
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    currency = models.CharField(max_length=3, default='USD')
    sent_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.reference} - {self.title}"

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = self._generate_reference()
        # Save first to get PK, then recalculate if we have items
        super().save(*args, **kwargs)
        # Recalculate after save so related items are accessible
        totals = self._compute_totals()
        Quotation.objects.filter(pk=self.pk).update(**totals)
        for k, v in totals.items():
            setattr(self, k, v)

    def _generate_reference(self):
        year = timezone.now().year
        last = Quotation.objects.filter(reference__startswith=f'QT-{year}-').count()
        return f"QT-{year}-{last + 1:04d}"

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
        total = subtotal - discount + tax
        return {
            'subtotal': subtotal,
            'discount_amount': discount,
            'tax_amount': tax,
            'total': total,
        }

    def recalculate_totals(self):
        totals = self._compute_totals()
        for k, v in totals.items():
            setattr(self, k, v)

    @property
    def is_expired(self):
        return self.valid_until < timezone.now().date() and self.status not in ['accepted', 'rejected']

    def create_new_version(self):
        items = list(self.items.all())
        old_version = self.version
        self.pk = None
        self.reference = None
        self.version = old_version + 1
        self.status = Quotation.Status.DRAFT
        self.sent_at = None
        self.accepted_at = None
        self.save()
        for item in items:
            item.pk = None
            item.quotation = self
            item.save()
        return self


class QuotationItem(models.Model):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('crm.Product', on_delete=models.SET_NULL, null=True, blank=True)
    description = models.CharField(max_length=500)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('1'))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0'))
    unit = models.CharField(max_length=50, default='unit')
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'pk']

    def __str__(self):
        return f"{self.description} x{self.quantity}"

    @property
    def line_total(self):
        return self.quantity * self.unit_price

    @property
    def tax_amount(self):
        return self.line_total * Decimal(str(self.tax_rate)) / Decimal('100')

    @property
    def line_total_with_tax(self):
        return self.line_total + self.tax_amount
