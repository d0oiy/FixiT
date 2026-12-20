from django.core.management.base import BaseCommand

from accounts.models import CustomerProfile, TechnicianProfile, User
from marketplace.models import Category, Service, TechnicianService


class Command(BaseCommand):
    help = 'Seed initial FixIt categories, services, and demo users'

    def handle(self, *args, **options):
        category_data = [
            ('Listrik', 'listrik', 'Electrical Services'),
            ('AC', 'ac', 'Air Conditioner Services'),
            ('Komputer & IT', 'komputer-it', 'Computer and IT Services'),
            ('Pipa & Sanitasi', 'pipa-sanitasi', 'Plumbing Services'),
            ('Perbaikan Rumah', 'perbaikan-rumah', 'Home Improvement'),
            ('Peralatan Rumah', 'peralatan-rumah', 'Home Appliances'),
        ]
        categories = {}
        for name, slug, description in category_data:
            category, _ = Category.objects.get_or_create(slug=slug, defaults={'name': name, 'description': description})
            categories[name] = category

        service_data = [
            ('Pemasangan Listrik', 'pemasangan-listrik', 'Listrik', 150000),
            ('Service AC', 'service-ac', 'AC', 175000),
            ('Perbaikan Laptop', 'perbaikan-laptop', 'Komputer & IT', 120000),
            ('Perbaikan Pipa', 'perbaikan-pipa', 'Pipa & Sanitasi', 100000),
            ('Perbaikan Dinding', 'perbaikan-dinding', 'Perbaikan Rumah', 200000),
            ('Service Mesin Cuci', 'service-mesin-cuci', 'Peralatan Rumah', 140000),
        ]
        services = {}
        for name, slug, category_name, price in service_data:
            service, _ = Service.objects.get_or_create(
                slug=slug,
                defaults={'name': name, 'category': categories[category_name], 'starting_price': price},
            )
            services[name] = service

        admin_user, created = User.objects.get_or_create(username='admin', defaults={'role': User.Role.ADMIN, 'is_staff': True, 'is_superuser': True})
        if created:
            admin_user.set_password('admin123')
            admin_user.save()

        customer, created = User.objects.get_or_create(username='customer', defaults={'role': User.Role.CUSTOMER, 'email': 'customer@fixit.local'})
        if created:
            customer.set_password('customer123')
            customer.save()
        CustomerProfile.objects.get_or_create(user=customer)

        technician, created = User.objects.get_or_create(username='teknisi', defaults={'role': User.Role.TECHNICIAN, 'email': 'teknisi@fixit.local'})
        if created:
            technician.set_password('teknisi123')
            technician.save()
        profile, _ = TechnicianProfile.objects.get_or_create(
            user=technician,
            defaults={
                'display_name': 'Teknisi Budi',
                'bio': 'Berpengalaman menangani instalasi dan perawatan rumah.',
                'experience_years': 5,
                'city': 'Bandung',
                'service_area': 'Bandung dan sekitarnya',
                'base_price': 150000,
                'verification_status': TechnicianProfile.Verification.VERIFIED,
            },
        )
        for service in services.values():
            TechnicianService.objects.get_or_create(
                technician=profile,
                service=service,
                defaults={'custom_price': service.starting_price},
            )

        self.stdout.write(self.style.SUCCESS('FixIt seed data berhasil dibuat.'))
