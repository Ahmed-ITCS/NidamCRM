from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.template.loader import render_to_string
from django.db.models import Q

from apps.accounts.decorators import role_required
from .models import Quotation, QuotationItem
from .forms import QuotationForm, QuotationItemFormSet


@login_required
@role_required('sales')
def quotation_list(request):
    user = request.user
    qs = Quotation.objects.select_related('customer', 'created_by')

    # Customers only see their own
    if user.is_customer_role:
        try:
            from apps.crm.models import Customer
            customer = Customer.objects.get(user=user)
            qs = qs.filter(customer=customer)
        except Exception:
            qs = qs.none()

    q = request.GET.get('q', '')
    status = request.GET.get('status', '')
    if q:
        qs = qs.filter(Q(reference__icontains=q) | Q(title__icontains=q) | Q(customer__company_name__icontains=q))
    if status:
        qs = qs.filter(status=status)

    return render(request, 'quotations/quotation_list.html', {
        'quotations': qs, 'q': q, 'status': status,
        'status_choices': Quotation.Status.choices,
    })


@login_required
@role_required('sales')
def quotation_detail(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    _check_customer_access(request, quotation.customer)
    return render(request, 'quotations/quotation_detail.html', {'quotation': quotation})


@login_required
@role_required('sales')
def quotation_create(request):
    if request.method == 'POST':
        form = QuotationForm(request.POST)
        formset = QuotationItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            quotation = form.save(commit=False)
            quotation.created_by = request.user
            quotation.save()
            formset.instance = quotation
            formset.save()
            quotation.save()  # recalculate totals
            messages.success(request, f'Quotation {quotation.reference} created.')
            return redirect('quotation_detail', pk=quotation.pk)
    else:
        form = QuotationForm()
        formset = QuotationItemFormSet()

    from apps.crm.models import Product
    return render(request, 'quotations/quotation_form.html', {
        'form': form, 'formset': formset, 'title': 'New Quotation',
        'products': Product.objects.filter(is_active=True),
    })


@login_required
@role_required('sales')
def quotation_edit(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    if request.method == 'POST':
        form = QuotationForm(request.POST, instance=quotation)
        formset = QuotationItemFormSet(request.POST, instance=quotation)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            quotation.save()  # recalculate
            messages.success(request, 'Quotation updated.')
            return redirect('quotation_detail', pk=pk)
    else:
        form = QuotationForm(instance=quotation)
        formset = QuotationItemFormSet(instance=quotation)

    from apps.crm.models import Product
    return render(request, 'quotations/quotation_form.html', {
        'form': form, 'formset': formset, 'title': 'Edit Quotation',
        'quotation': quotation, 'products': Product.objects.filter(is_active=True),
    })


@login_required
@role_required('manager')
def quotation_delete(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    if request.method == 'POST':
        quotation.delete()
        messages.success(request, 'Quotation deleted.')
        return redirect('quotation_list')
    return render(request, 'quotations/quotation_confirm_delete.html', {'quotation': quotation})


@login_required
@role_required('sales')
def quotation_send(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    if request.method == 'POST':
        email = request.POST.get('email', quotation.customer.email)
        try:
            subject = f"Quotation {quotation.reference} from {settings.COMPANY_NAME}"
            body = render_to_string('quotations/email_quotation.html', {
                'quotation': quotation, 'company_name': settings.COMPANY_NAME
            })
            send_mail(subject, '', settings.DEFAULT_FROM_EMAIL, [email], html_message=body)
            quotation.status = Quotation.Status.SENT
            quotation.sent_at = timezone.now()
            quotation.save()
            messages.success(request, f'Quotation sent to {email}.')
        except Exception as e:
            messages.error(request, f'Failed to send email: {e}')
    return redirect('quotation_detail', pk=pk)


@login_required
@role_required('sales')
def quotation_status_update(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Quotation.Status.choices):
            quotation.status = new_status
            if new_status == Quotation.Status.ACCEPTED:
                quotation.accepted_at = timezone.now()
            quotation.save()
            messages.success(request, f'Status updated to {quotation.get_status_display()}.')
    return redirect('quotation_detail', pk=pk)


@login_required
@role_required('sales')
def quotation_new_version(request, pk):
    original = get_object_or_404(Quotation, pk=pk)
    if request.method == 'POST':
        new = original.create_new_version()
        messages.success(request, f'New version {new.reference} v{new.version} created.')
        return redirect('quotation_edit', pk=new.pk)
    return redirect('quotation_detail', pk=pk)


@login_required
@role_required('sales')
def quotation_pdf(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    _check_customer_access(request, quotation.customer)
    html = render_to_string('quotations/quotation_pdf.html', {
        'quotation': quotation,
        'company_name': settings.COMPANY_NAME,
        'company_address': settings.COMPANY_ADDRESS,
        'company_email': settings.COMPANY_EMAIL,
        'company_phone': settings.COMPANY_PHONE,
    })
    response = HttpResponse(html, content_type='text/html')
    response['Content-Disposition'] = f'inline; filename="quotation_{quotation.reference}.html"'
    return response


@login_required
@role_required('sales')
def quotation_convert_to_invoice(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    if request.method == 'POST':
        from apps.invoices.models import Invoice, InvoiceItem
        from datetime import date
        invoice = Invoice.objects.create(
            customer=quotation.customer,
            quotation=quotation,
            created_by=request.user,
            title=quotation.title,
            notes=quotation.notes,
            terms=quotation.terms,
            currency=quotation.currency,
            discount_percent=quotation.discount_percent,
            issue_date=date.today(),
            due_date=date.today(),
        )
        for item in quotation.items.all():
            InvoiceItem.objects.create(
                invoice=invoice,
                product=item.product,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                tax_rate=item.tax_rate,
                unit=item.unit,
                sort_order=item.sort_order,
            )
        invoice.save()
        messages.success(request, f'Invoice {invoice.reference} created from quotation.')
        return redirect('invoice_detail', pk=invoice.pk)
    return redirect('quotation_detail', pk=pk)


def _check_customer_access(request, customer):
    """Raise 403 if customer-role user tries to access another customer's data."""
    user = request.user
    if user.is_customer_role:
        try:
            from apps.crm.models import Customer as CustomerModel
            my_customer = CustomerModel.objects.get(user=user)
            if my_customer != customer:
                from django.core.exceptions import PermissionDenied
                raise PermissionDenied
        except Exception:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
