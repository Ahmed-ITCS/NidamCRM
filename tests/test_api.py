from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth import get_user_model
from apps.crm.models import Customer, Product
from apps.quotations.models import Quotation

User = get_user_model()


class APIAuthTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='api@test.com', email='api@test.com',
            password='testpass123', role='admin'
        )

    def test_obtain_jwt_token(self):
        resp = self.client.post('/api/v1/auth/token/', {
            'email': 'api@test.com', 'password': 'testpass123'
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('access', resp.data)
        self.assertIn('refresh', resp.data)

    def test_unauthorized_access_denied(self):
        resp = self.client.get('/api/v1/crm/customers/')
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authorized_access(self):
        token_resp = self.client.post('/api/v1/auth/token/', {
            'email': 'api@test.com', 'password': 'testpass123'
        })
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")
        resp = self.client.get('/api/v1/crm/customers/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)


class CustomerAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='api@test.com', email='api@test.com',
            password='testpass123', role='admin'
        )
        token_resp = self.client.post('/api/v1/auth/token/', {
            'email': 'api@test.com', 'password': 'testpass123'
        })
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

        self.customer = Customer.objects.create(
            first_name='API', last_name='Test',
            email='apitest@example.com', status='lead'
        )

    def test_list_customers(self):
        resp = self.client.get('/api/v1/crm/customers/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['count'], 1)

    def test_create_customer(self):
        resp = self.client.post('/api/v1/crm/customers/', {
            'first_name': 'New', 'last_name': 'Customer',
            'email': 'new@example.com', 'status': 'lead',
            'customer_type': 'individual',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Customer.objects.count(), 2)

    def test_retrieve_customer(self):
        resp = self.client.get(f'/api/v1/crm/customers/{self.customer.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['email'], 'apitest@example.com')

    def test_search_customers(self):
        resp = self.client.get('/api/v1/crm/customers/?search=API')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['count'], 1)
