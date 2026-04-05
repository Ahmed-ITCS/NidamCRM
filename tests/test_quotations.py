from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.crm.models import Customer, Product
from apps.quotations.models import Quotation, QuotationItem

User = get_user_model()


class QuotationModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='sales@test.com', email='sales@test.com',
            password='testpass123', role='sales'
        )
        self.customer = Customer.objects.create(
            first_name='Test', last_name='Customer',
            email='customer@test.com'
        )
        self.product = Product.objects.create(
            name='Test Service', code='TS001',
            unit_price=100.00, tax_rate=10
        )
        self.quotation = Quotation.objects.create(
            customer=self.customer,
            created_by=self.user,
            title='Test Quotation',
            discount_percent=0,
        )
        QuotationItem.objects.create(
            quotation=self.quotation,
            description='Test Item',
            quantity=2,
            unit_price=100.00,
            tax_rate=10,
        )
        self.quotation.save()  # recalculate

    def test_reference_generated(self):
        self.assertTrue(self.quotation.reference.startswith('QT-'))

    def test_totals_calculated(self):
        self.assertEqual(float(self.quotation.subtotal), 200.00)
        self.assertEqual(float(self.quotation.tax_amount), 20.00)
        self.assertEqual(float(self.quotation.total), 220.00)

    def test_quotation_list_view(self):
        c = Client()
        c.login(username='sales@test.com', password='testpass123')
        resp = c.get(reverse('quotation_list'))
        self.assertEqual(resp.status_code, 200)

    def test_quotation_detail_view(self):
        c = Client()
        c.login(username='sales@test.com', password='testpass123')
        resp = c.get(reverse('quotation_detail', args=[self.quotation.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.quotation.reference)

    def test_quotation_status_update(self):
        c = Client()
        c.login(username='sales@test.com', password='testpass123')
        c.post(reverse('quotation_status_update', args=[self.quotation.pk]), {'status': 'sent'})
        self.quotation.refresh_from_db()
        self.assertEqual(self.quotation.status, 'sent')
