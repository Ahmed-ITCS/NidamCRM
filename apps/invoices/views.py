from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.template.loader import render_to_string
from django.db.models import Q, Sum

from apps.accounts.decorators import role_required
from .models import Invoice, InvoiceItem, Payment
from .forms import InvoiceForm, InvoiceItemFormSet, PaymentForm


@login_required
@role_required('sales')
def invoice_list(request):
    user = request.user
    qs = Invoice.objects.select_related('customer', 'created_by')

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

    totals = qs.aggregate(
        total_amount=Sum('total'),
        total_paid=Sum('amount_paid'),
        total_balance=Sum('balance_due'),
    )

    return render(request, 'invoices/invoice_list.html', {
        'invoices': qs, 'q': q, 'status': status,
        'status_choices': Invoice.Status.choices,
        'totals': totals,
    })


@login_required
@role_required('sales')
def invoice_detail(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    payment_form = PaymentForm()
    return render(request, 'invoices/invoice_detail.html', {
        'invoice': invoice,
        'payment_form': payment_form,
        'payments': invoice.payments.all(),
    })


@login_required
@role_required('sales')
def invoice_create(request):
    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        formset = InvoiceItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            invoice = form.save(commit=False)
            invoice.created_by = request.user
            invoice.save()
            formset.instance = invoice
            formset.save()
            invoice.save()
            messages.success(request, f'Invoice {invoice.reference} created.')
            return redirect('invoice_detail', pk=invoice.pk)
    else:
        form = InvoiceForm()
        formset = InvoiceItemFormSet()

    from apps.crm.models import Product
    return render(request, 'invoices/invoice_form.html', {
        'form': form, 'formset': formset, 'title': 'New Invoice',
        'products': Product.objects.filter(is_active=True),
    })


@login_required
@role_required('sales')
def invoice_edit(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        form = InvoiceForm(request.POST, instance=invoice)
        formset = InvoiceItemFormSet(request.POST, instance=invoice)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            invoice.save()
            messages.success(request, 'Invoice updated.')
            return redirect('invoice_detail', pk=pk)
    else:
        form = InvoiceForm(instance=invoice)
        formset = InvoiceItemFormSet(instance=invoice)

    from apps.crm.models import Product
    return render(request, 'invoices/invoice_form.html', {
        'form': form, 'formset': formset, 'title': 'Edit Invoice',
        'invoice': invoice, 'products': Product.objects.filter(is_active=True),
    })


@login_required
@role_required('manager')
def invoice_delete(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        invoice.delete()
        messages.success(request, 'Invoice deleted.')
        return redirect('invoice_list')
    return render(request, 'invoices/invoice_confirm_delete.html', {'invoice': invoice})


@login_required
@role_required('sales')
def invoice_send(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        email = request.POST.get('email', invoice.customer.email)
        try:
            subject = f"Invoice {invoice.reference} from {settings.COMPANY_NAME}"
            body = render_to_string('invoices/email_invoice.html', {
                'invoice': invoice, 'company_name': settings.COMPANY_NAME
            })
            send_mail(subject, '', settings.DEFAULT_FROM_EMAIL, [email], html_message=body)
            if invoice.status == Invoice.Status.DRAFT:
                invoice.status = Invoice.Status.PENDING
            invoice.sent_at = timezone.now()
            invoice.save()
            messages.success(request, f'Invoice sent to {email}.')
        except Exception as e:
            messages.error(request, f'Failed to send email: {e}')
    return redirect('invoice_detail', pk=pk)


@login_required
@role_required('sales')
def payment_create(request, invoice_pk):
    invoice = get_object_or_404(Invoice, pk=invoice_pk)
    form = PaymentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        payment = form.save(commit=False)
        payment.invoice = invoice
        payment.recorded_by = request.user
        payment.save()  # triggers invoice.save() via model
        messages.success(request, f'Payment of {payment.amount} recorded.')
        return redirect('invoice_detail', pk=invoice_pk)
    return render(request, 'invoices/payment_form.html', {'form': form, 'invoice': invoice})


@login_required
@role_required('manager')
def payment_delete(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    invoice_pk = payment.invoice.pk
    if request.method == 'POST':
        payment.delete()
        payment.invoice.save()  # recalculate
        messages.success(request, 'Payment deleted.')
    return redirect('invoice_detail', pk=invoice_pk)


@login_required
@role_required('sales')
def invoice_pdf(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    html = render_to_string('invoices/invoice_pdf.html', {
        'invoice': invoice,
        'company_name': settings.COMPANY_NAME,
        'company_address': settings.COMPANY_ADDRESS,
        'company_email': settings.COMPANY_EMAIL,
        'company_phone': settings.COMPANY_PHONE,
    })
    response = HttpResponse(html, content_type='text/html')
    response['Content-Disposition'] = f'inline; filename="invoice_{invoice.reference}.html"'
    return response


@login_required
@role_required('sales')
def invoice_mark_sent(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if request.method == 'POST':
        invoice.status = Invoice.Status.PENDING
        invoice.sent_at = timezone.now()
        invoice.save()
        messages.success(request, 'Invoice marked as sent.')
    return redirect('invoice_detail', pk=pk)
