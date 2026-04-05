from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


class UserModelTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin@test.com', email='admin@test.com',
            password='testpass123', first_name='Admin', last_name='User',
            role='admin'
        )
        self.manager = User.objects.create_user(
            username='manager@test.com', email='manager@test.com',
            password='testpass123', role='manager'
        )
        self.sales = User.objects.create_user(
            username='sales@test.com', email='sales@test.com',
            password='testpass123', role='sales'
        )
        self.customer = User.objects.create_user(
            username='cust@test.com', email='cust@test.com',
            password='testpass123', role='customer'
        )

    def test_role_properties(self):
        self.assertTrue(self.admin.is_admin)
        self.assertTrue(self.admin.is_manager)
        self.assertTrue(self.admin.is_sales)

        self.assertFalse(self.manager.is_admin)
        self.assertTrue(self.manager.is_manager)
        self.assertTrue(self.manager.is_sales)

        self.assertFalse(self.sales.is_admin)
        self.assertFalse(self.sales.is_manager)
        self.assertTrue(self.sales.is_sales)

        self.assertTrue(self.customer.is_customer_role)
        self.assertFalse(self.customer.is_sales)

    def test_login_required_redirect(self):
        c = Client()
        resp = c.get(reverse('dashboard'))
        self.assertRedirects(resp, '/accounts/login/?next=/dashboard/')

    def test_login_success(self):
        c = Client()
        resp = c.post(reverse('login'), {'username': 'admin@test.com', 'password': 'testpass123'})
        self.assertRedirects(resp, '/dashboard/')

    def test_login_wrong_password(self):
        c = Client()
        resp = c.post(reverse('login'), {'username': 'admin@test.com', 'password': 'wrongpass'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Invalid')

    def test_dashboard_accessible(self):
        c = Client()
        c.login(username='admin@test.com', password='testpass123')
        resp = c.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 200)

    def test_user_list_admin_only(self):
        c = Client()
        c.login(username='sales@test.com', password='testpass123')
        resp = c.get(reverse('user_list'))
        self.assertRedirects(resp, reverse('dashboard'))

    def test_user_list_accessible_by_admin(self):
        c = Client()
        c.login(username='admin@test.com', password='testpass123')
        resp = c.get(reverse('user_list'))
        self.assertEqual(resp.status_code, 200)
