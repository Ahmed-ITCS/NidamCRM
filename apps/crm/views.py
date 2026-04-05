from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse

from apps.accounts.decorators import role_required
from .models import Customer, Contact, Interaction, Product
from .forms import CustomerForm, ContactForm, InteractionForm, ProductForm


# ── Customers ──────────────────────────────────────────────────────────────────

@login_required
@role_required('sales')
def customer_list(request):
    qs = Customer.objects.select_related('assigned_to')
    q = request.GET.get('q', '')
    status = request.GET.get('status', '')
    if q:
        qs = qs.filter(
            Q(first_name__icontains=q) | Q(last_name__icontains=q) |
            Q(company_name__icontains=q) | Q(email__icontains=q)
        )
    if status:
        qs = qs.filter(status=status)
    return render(request, 'crm/customer_list.html', {
        'customers': qs, 'q': q, 'status': status,
        'status_choices': Customer.Status.choices,
    })


@login_required
@role_required('sales')
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    interactions = customer.interactions.select_related('created_by').order_by('-created_at')
    contacts = customer.contacts.all()
    from apps.quotations.models import Quotation
    from apps.invoices.models import Invoice
    quotations = Quotation.objects.filter(customer=customer).order_by('-created_at')
    invoices = Invoice.objects.filter(customer=customer).order_by('-created_at')
    return render(request, 'crm/customer_detail.html', {
        'customer': customer,
        'interactions': interactions,
        'contacts': contacts,
        'quotations': quotations,
        'invoices': invoices,
        'interaction_form': InteractionForm(),
        'contact_form': ContactForm(),
    })


@login_required
@role_required('sales')
def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        customer = form.save()
        messages.success(request, f'Customer "{customer}" created.')
        return redirect('customer_detail', pk=customer.pk)
    return render(request, 'crm/customer_form.html', {'form': form, 'title': 'New Customer'})


@login_required
@role_required('sales')
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Customer updated.')
        return redirect('customer_detail', pk=pk)
    return render(request, 'crm/customer_form.html', {'form': form, 'title': 'Edit Customer', 'customer': customer})


@login_required
@role_required('manager')
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        customer.delete()
        messages.success(request, 'Customer deleted.')
        return redirect('customer_list')
    return render(request, 'crm/customer_confirm_delete.html', {'customer': customer})


# ── Contacts ───────────────────────────────────────────────────────────────────

@login_required
@role_required('sales')
def contact_create(request, customer_pk):
    customer = get_object_or_404(Customer, pk=customer_pk)
    form = ContactForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        contact = form.save(commit=False)
        contact.customer = customer
        contact.save()
        messages.success(request, 'Contact added.')
        return redirect('customer_detail', pk=customer_pk)
    return render(request, 'crm/contact_form.html', {'form': form, 'customer': customer})


@login_required
@role_required('sales')
def contact_edit(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    form = ContactForm(request.POST or None, instance=contact)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Contact updated.')
        return redirect('customer_detail', pk=contact.customer.pk)
    return render(request, 'crm/contact_form.html', {'form': form, 'customer': contact.customer, 'contact': contact})


@login_required
@role_required('sales')
def contact_delete(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    customer_pk = contact.customer.pk
    if request.method == 'POST':
        contact.delete()
        messages.success(request, 'Contact deleted.')
    return redirect('customer_detail', pk=customer_pk)


# ── Interactions ───────────────────────────────────────────────────────────────

@login_required
@role_required('sales')
def interaction_create(request, customer_pk):
    customer = get_object_or_404(Customer, pk=customer_pk)
    form = InteractionForm(request.POST or None)
    # Limit contact choices to this customer
    form.fields['contact'].queryset = customer.contacts.all()
    if request.method == 'POST' and form.is_valid():
        interaction = form.save(commit=False)
        interaction.customer = customer
        interaction.created_by = request.user
        interaction.save()
        messages.success(request, 'Interaction logged.')
        return redirect('customer_detail', pk=customer_pk)
    return render(request, 'crm/interaction_form.html', {'form': form, 'customer': customer})


@login_required
@role_required('sales')
def interaction_edit(request, pk):
    interaction = get_object_or_404(Interaction, pk=pk)
    form = InteractionForm(request.POST or None, instance=interaction)
    form.fields['contact'].queryset = interaction.customer.contacts.all()
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Interaction updated.')
        return redirect('customer_detail', pk=interaction.customer.pk)
    return render(request, 'crm/interaction_form.html', {'form': form, 'customer': interaction.customer, 'interaction': interaction})


@login_required
@role_required('sales')
def interaction_delete(request, pk):
    interaction = get_object_or_404(Interaction, pk=pk)
    customer_pk = interaction.customer.pk
    if request.method == 'POST':
        interaction.delete()
        messages.success(request, 'Interaction deleted.')
    return redirect('customer_detail', pk=customer_pk)


# ── Products ───────────────────────────────────────────────────────────────────

@login_required
@role_required('manager')
def product_list(request):
    products = Product.objects.all()
    q = request.GET.get('q', '')
    if q:
        products = products.filter(Q(name__icontains=q) | Q(code__icontains=q))
    return render(request, 'crm/product_list.html', {'products': products, 'q': q})


@login_required
@role_required('manager')
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        product = form.save()
        messages.success(request, f'Product "{product.name}" created.')
        return redirect('product_list')
    return render(request, 'crm/product_form.html', {'form': form, 'title': 'New Product/Service'})


@login_required
@role_required('manager')
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Product updated.')
        return redirect('product_list')
    return render(request, 'crm/product_form.html', {'form': form, 'title': 'Edit Product', 'product': product})


@login_required
@role_required('manager')
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Product deleted.')
        return redirect('product_list')
    return render(request, 'crm/product_confirm_delete.html', {'product': product})


# ── AJAX helper ────────────────────────────────────────────────────────────────

@login_required
def product_price_api(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return JsonResponse({'price': str(product.unit_price), 'tax_rate': str(product.tax_rate), 'unit': product.unit})
