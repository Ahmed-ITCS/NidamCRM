"""
Management command: python manage.py seed_data
Creates demo users, customers, products, quotations and invoices.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed the database with demo data'

    def handle(self, *args, **kwargs):
        self.stdout.write('🌱 Seeding demo data...')

        # ── Users ──────────────────────────────────────────────────────────────
        users = {}
        specs = [
            ('admin@demo.com', 'Admin', 'User', 'admin'),
            ('manager@demo.com', 'Sarah', 'Manager', 'manager'),
            ('sales@demo.com', 'Tom', 'Sales', 'sales'),
            ('customer@demo.com', 'Alice', 'Customer', 'customer'),
        ]
        for email, fn, ln, role in specs:
            u, created = User.objects.get_or_create(
                email=email,
                defaults={'username': email, 'first_name': fn, 'last_name': ln, 'role': role}
            )
            if created:
                u.set_password('demo1234')
                u.save()
            users[role] = u
            self.stdout.write(f'  {"✓" if created else "·"} User: {email} / demo1234')

        # ── Products ───────────────────────────────────────────────────────────
        from apps.crm.models import Product
        products_data = [
            ('WD001', 'Web Development', 'service', Decimal('150.00'), 20),
            ('SEO01', 'SEO Package', 'service', Decimal('500.00'), 20),
            ('HOST1', 'Web Hosting (Annual)', 'service', Decimal('120.00'), 20),
            ('DES01', 'UI/UX Design', 'service', Decimal('200.00'), 20),
            ('CON01', 'Content Writing', 'service', Decimal('80.00'), 20),
        ]
        products = {}
        for code, name, ptype, price, tax in products_data:
            p, created = Product.objects.get_or_create(
                code=code, defaults={'name': name, 'product_type': ptype, 'unit_price': price, 'tax_rate': tax}
            )
            products[code] = p
            self.stdout.write(f'  {"✓" if created else "·"} Product: {name}')

        # ── Customers ──────────────────────────────────────────────────────────
        from apps.crm.models import Customer, Contact, Interaction
        customers_data = [
            ('TechCorp', 'Bob', 'Johnson', 'bob@techcorp.com', '+1 555 0101', 'Technology', 'active'),
            ('Design Studio', 'Emma', 'Williams', 'emma@designstudio.com', '+1 555 0102', 'Design', 'prospect'),
            ('StartupXYZ', 'Chris', 'Brown', 'chris@startupxyz.com', '+1 555 0103', 'Technology', 'lead'),
            ('Global Corp', 'Diana', 'Davis', 'diana@globalcorp.com', '+1 555 0104', 'Finance', 'active'),
        ]
        customers = []
        for company, fn, ln, email, phone, industry, status in customers_data:
            c, created = Customer.objects.get_or_create(
                email=email,
                defaults={
                    'company_name': company, 'first_name': fn, 'last_name': ln,
                    'phone': phone, 'industry': industry, 'status': status,
                    'assigned_to': users['sales'],
                    'address_line1': '123 Business Ave',
                    'city': 'New York', 'country': 'USA',
                }
            )
            customers.append(c)
            self.stdout.write(f'  {"✓" if created else "·"} Customer: {company}')

        # Contacts
        if customers:
            Contact.objects.get_or_create(
                customer=customers[0], email='contact@techcorp.com',
                defaults={'first_name': 'Alice', 'last_name': 'Tech', 'title': 'CTO', 'is_primary': True}
            )

        # Interactions
        if customers:
            Interaction.objects.get_or_create(
                customer=customers[0],
                subject='Initial Discovery Call',
                defaults={
                    'interaction_type': 'call',
                    'description': 'Discussed web development needs. They want a new CMS.',
                    'outcome': 'Positive — sending a proposal.',
                    'created_by': users['sales'],
                }
            )

        # ── Quotations ─────────────────────────────────────────────────────────
        from apps.quotations.models import Quotation, QuotationItem
        q1, created = Quotation.objects.get_or_create(
            customer=customers[0],
            title='Website Redesign Project',
            defaults={
                'created_by': users['sales'],
                'status': 'accepted',
                'valid_until': timezone.now().date() + timedelta(days=30),
            }
        )
        if created:
            QuotationItem.objects.create(quotation=q1, product=products['WD001'], description='Full website redesign', quantity=40, unit_price=150, tax_rate=20)
            QuotationItem.objects.create(quotation=q1, product=products['DES01'], description='UI/UX Design', quantity=20, unit_price=200, tax_rate=20)
            q1.save()

        q2, created = Quotation.objects.get_or_create(
            customer=customers[1],
            title='SEO & Content Package',
            defaults={
                'created_by': users['sales'],
                'status': 'sent',
                'valid_until': timezone.now().date() + timedelta(days=15),
            }
        )
        if created:
            QuotationItem.objects.create(quotation=q2, product=products['SEO01'], description='3-month SEO package', quantity=3, unit_price=500, tax_rate=20)
            QuotationItem.objects.create(quotation=q2, product=products['CON01'], description='Content writing', quantity=10, unit_price=80, tax_rate=20)
            q2.save()

        # ── Invoices ───────────────────────────────────────────────────────────
        from apps.invoices.models import Invoice, InvoiceItem, Payment
        inv1, created = Invoice.objects.get_or_create(
            customer=customers[0],
            title='Website Redesign Project — Phase 1',
            defaults={
                'created_by': users['sales'],
                'quotation': q1,
                'status': 'paid',
                'issue_date': timezone.now().date() - timedelta(days=30),
                'due_date': timezone.now().date() - timedelta(days=0),
            }
        )
        if created:
            InvoiceItem.objects.create(invoice=inv1, description='Web Development — Phase 1', quantity=20, unit_price=150, tax_rate=20)
            inv1.save()
            Payment.objects.create(invoice=inv1, amount=inv1.total, method='bank_transfer', recorded_by=users['sales'])

        inv2, created = Invoice.objects.get_or_create(
            customer=customers[3],
            title='Hosting & Support Q4',
            defaults={
                'created_by': users['sales'],
                'status': 'overdue',
                'issue_date': timezone.now().date() - timedelta(days=60),
                'due_date': timezone.now().date() - timedelta(days=30),
            }
        )
        if created:
            InvoiceItem.objects.create(invoice=inv2, description='Annual hosting', quantity=1, unit_price=120, tax_rate=20)
            inv2.save()

        self.stdout.write(self.style.SUCCESS('\n✅ Seed data created successfully!'))
        self.stdout.write('\nDemo credentials:')
        self.stdout.write('  Admin:    admin@demo.com   / demo1234')
        self.stdout.write('  Manager:  manager@demo.com / demo1234')
        self.stdout.write('  Sales:    sales@demo.com   / demo1234')
        self.stdout.write('  Customer: customer@demo.com/ demo1234')
