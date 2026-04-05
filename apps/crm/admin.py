from django.contrib import admin
from .models import Customer, Contact, Interaction, Product


class ContactInline(admin.TabularInline):
    model = Contact
    extra = 1


class InteractionInline(admin.TabularInline):
    model = Interaction
    extra = 0
    readonly_fields = ['created_at']


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'company_name', 'email', 'status', 'assigned_to', 'created_at']
    list_filter = ['status', 'customer_type', 'industry']
    search_fields = ['first_name', 'last_name', 'email', 'company_name']
    inlines = [ContactInline, InteractionInline]
    readonly_fields = ['created_at', 'updated_at']

    def get_full_name(self, obj):
        return obj.get_full_name()
    get_full_name.short_description = 'Name'


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'customer', 'email', 'phone', 'is_primary']
    list_filter = ['is_primary']
    search_fields = ['first_name', 'last_name', 'email']

    def get_full_name(self, obj):
        return obj.get_full_name()
    get_full_name.short_description = 'Name'


@admin.register(Interaction)
class InteractionAdmin(admin.ModelAdmin):
    list_display = ['subject', 'customer', 'interaction_type', 'created_by', 'created_at']
    list_filter = ['interaction_type']
    search_fields = ['subject', 'customer__first_name', 'customer__last_name']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'product_type', 'unit_price', 'tax_rate', 'is_active']
    list_filter = ['product_type', 'is_active']
    search_fields = ['name', 'code']
