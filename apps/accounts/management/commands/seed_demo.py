"""Management command to seed demo users and sample data."""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed demo users and sample data'

    def handle(self, *args, **options):
        self.stdout.write('Seeding demo data...')

        # Create superuser / admin
        if not User.objects.filter(email='admin@demo.com').exists():
            User.objects.create_superuser(
                username='admin@demo.com', email='admin@demo.com',
                password='Admin1234!', first_name='Alice', last_name='Admin',
                role='admin'
            )
            self.stdout.write(self.style.SUCCESS('  Created admin@demo.com / Admin1234!'))

        # Manager
        if not User.objects.filter(email='manager@demo.com').exists():
            u = User.objects.create_user(
                username='manager@demo.com', email='manager@demo.com',
                password='Manager1234!', first_name='Mark', last_name='Manager',
                role='manager'
            )
            self.stdout.write(self.style.SUCCESS(f'  Created {u.email} / Manager1234!'))

        # Sales
        if not User.objects.filter(email='sales@demo.com').exists():
            u = User.objects.create_user(
                username='sales@demo.com', email='sales@demo.com',
                password='Sales1234!', first_name='Sam', last_name='Sales',
                role='sales'
            )
            self.stdout.write(self.style.SUCCESS(f'  Created {u.email} / Sales1234!'))

        # Sample customers and products
        from apps.crm.models import Customer, Product
        sales_user = User.objects.get(email='sales@demo.com')

        customers_data = [
            {'company_name': 'Acme Corp', 'first_name': 'John', 'last_name': 'Doe',
             'email': 'john@acme.com', 'phone': '+1 555 0100', 'status': 'active', 'industry': 'Manufacturing'},
            {'company_name': 'Global Tech', 'first_name': 'Jane', 'last_name': 'Smith',
             'email': 'jane@globaltech.com', 'phone': '+1 555 0200', 'status': 'prospect', 'industry': 'Technology'},
            {'company_name': '', 'first_name': 'Robert', 'last_name': 'Johnson',
             'email': 'robert.j@email.com', 'phone': '+1 555 0300', 'status': 'lead', 'industry': ''},
        ]
        for cd in customers_data:
            if not Customer.objects.filter(email=cd['email']).exists():
                Customer.objects.create(**cd, assigned_to=sales_user)
                self.stdout.write(f'  Created customer: {cd["email"]}')

        products_data = [
            {'name': 'Web Development', 'code': 'WEB-001', 'product_type': 'service',
             'unit_price': 5000, 'unit': 'project', 'tax_rate': 20},
            {'name': 'Monthly Support', 'code': 'SUP-001', 'product_type': 'service',
             'unit_price': 500, 'unit': 'month', 'tax_rate': 20},
            {'name': 'Server License', 'code': 'LIC-001', 'product_type': 'product',
             'unit_price': 1200, 'unit': 'year', 'tax_rate': 20},
        ]
        for pd in products_data:
            if not Product.objects.filter(code=pd['code']).exists():
                Product.objects.create(**pd)
                self.stdout.write(f'  Created product: {pd["code"]}')

        self.stdout.write(self.style.SUCCESS('\nDone! Seed complete.'))
