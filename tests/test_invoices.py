from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.crm.models import Customer
from apps.invoices.models import Invoice, InvoiceItem, Payment
from decimal import Decimal

User = get_user_model()


class InvoiceModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='sales@test.com', email='sales@test.com',
            password='testpass123', role='sales'
        )
        self.customer = Customer.objects.create(
            first_name='Invoice', last_name='Customer',
            email='inv@test.com'
        )
        self.invoice = Invoice.objects.create(
            customer=self.customer,
            created_by=self.user,
            title='Test Invoice',
            discount_percent=10,
        )
        InvoiceItem.objects.create(
            invoice=self.invoice,
            description='Item A', quantity=5,
            unit_price=Decimal('200.00'), tax_rate=Decimal('20'),
        )
        self.invoice.save()

    def test_reference_generated(self):
        self.assertTrue(self.invoice.reference.startswith('INV-'))

    def test_totals_with_discount_and_tax(self):
        # subtotal = 5 * 200 = 1000
        # discount = 10% of 1000 = 100
        # tax = 20% of (1000 - 100) = 180
        # total = 900 + 180 = 1080
        self.assertEqual(float(self.invoice.subtotal), 1000.00)
        self.assertEqual(float(self.invoice.discount_amount), 100.00)
        self.assertEqual(float(self.invoice.total), 1080.00)
        self.assertEqual(float(self.invoice.balance_due), 1080.00)

    def test_payment_reduces_balance(self):
        Payment.objects.create(
            invoice=self.invoice,
            amount=Decimal('500.00'),
            method='bank_transfer',
            recorded_by=self.user,
        )
        self.invoice.refresh_from_db()
        self.assertEqual(float(self.invoice.amount_paid), 500.00)
        self.assertEqual(float(self.invoice.balance_due), 580.00)
        self.assertEqual(self.invoice.status, 'partial')

    def test_full_payment_marks_paid(self):
        Payment.objects.create(
            invoice=self.invoice,
            amount=Decimal('1080.00'),
            method='bank_transfer',
            recorded_by=self.user,
        )
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, 'paid')
        self.assertEqual(float(self.invoice.balance_due), 0.00)

    def test_invoice_list_view(self):
        c = Client()
        c.login(username='sales@test.com', password='testpass123')
        resp = c.get(reverse('invoice_list'))
        self.assertEqual(resp.status_code, 200)
