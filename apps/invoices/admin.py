from django.contrib import admin
from .models import Invoice, InvoiceItem, Payment


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ['created_at']


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['reference', 'title', 'customer', 'status', 'total', 'amount_paid', 'balance_due', 'due_date']
    list_filter = ['status', 'currency']
    search_fields = ['reference', 'title', 'customer__company_name']
    readonly_fields = ['reference', 'subtotal', 'tax_amount', 'discount_amount', 'total', 'amount_paid', 'balance_due', 'created_at', 'updated_at']
    inlines = [InvoiceItemInline, PaymentInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['invoice', 'amount', 'method', 'payment_date', 'recorded_by']
    list_filter = ['method']
    readonly_fields = ['created_at']
