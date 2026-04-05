from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from apps.crm.models import Customer, Contact, Interaction, Product

User = get_user_model()


class CustomerModelTest(TestCase):
    def setUp(self):
        self.sales_user = User.objects.create_user(
            username='sales@test.com', email='sales@test.com',
            password='testpass123', role='sales'
        )
        self.customer = Customer.objects.create(
            first_name='John', last_name='Doe',
            email='john@example.com', company_name='Acme Corp',
            status='active'
        )

    def test_customer_str(self):
        self.assertIn('John Doe', str(self.customer))
        self.assertIn('Acme Corp', str(self.customer))

    def test_get_full_name(self):
        self.assertEqual(self.customer.get_full_name(), 'John Doe')

    def test_get_tags_list(self):
        self.customer.tags = 'vip, enterprise, tech'
        self.assertEqual(self.customer.get_tags_list(), ['vip', 'enterprise', 'tech'])

    def test_customer_list_requires_login(self):
        c = Client()
        resp = c.get(reverse('customer_list'))
        self.assertEqual(resp.status_code, 302)

    def test_customer_list_accessible(self):
        c = Client()
        c.login(username='sales@test.com', password='testpass123')
        resp = c.get(reverse('customer_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'John Doe')

    def test_customer_create(self):
        c = Client()
        c.login(username='sales@test.com', password='testpass123')
        resp = c.post(reverse('customer_create'), {
            'first_name': 'Jane', 'last_name': 'Smith',
            'email': 'jane@example.com', 'customer_type': 'company',
            'status': 'lead', 'company_name': 'Smith Inc',
        })
        self.assertEqual(Customer.objects.count(), 2)

    def test_customer_search(self):
        c = Client()
        c.login(username='sales@test.com', password='testpass123')
        resp = c.get(reverse('customer_list') + '?q=Acme')
        self.assertContains(resp, 'Acme Corp')


class ProductModelTest(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name='Web Development', code='WD001',
            product_type='service', unit_price=150.00, tax_rate=20
        )

    def test_product_str(self):
        self.assertIn('WD001', str(self.product))
        self.assertIn('Web Development', str(self.product))
