from django.contrib import admin
from .models import Quotation, QuotationItem


class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 1
    readonly_fields = ['line_total']

    def line_total(self, obj):
        return obj.line_total
    line_total.short_description = 'Line Total'


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ['reference', 'title', 'customer', 'status', 'total', 'valid_until', 'created_at']
    list_filter = ['status', 'currency']
    search_fields = ['reference', 'title', 'customer__company_name']
    readonly_fields = ['reference', 'subtotal', 'tax_amount', 'discount_amount', 'total', 'created_at', 'updated_at']
    inlines = [QuotationItemInline]


@admin.register(QuotationItem)
class QuotationItemAdmin(admin.ModelAdmin):
    list_display = ['quotation', 'description', 'quantity', 'unit_price', 'tax_rate']
