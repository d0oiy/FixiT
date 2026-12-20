import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Address, CustomerProfile, TechnicianProfile, User
from marketplace.models import (
    Booking,
    BookingStatusLog,
    Category,
    Commission,
    Complaint,
    ComplaintStatusLog,
    JobUpdate,
    Payment,
    PaymentVerificationLog,
    Quotation,
    QuotationItem,
    Review,
    Service,
    TechnicianService,
)


class Command(BaseCommand):
    help = 'Create isolated demo accounts and acceptance data for local development'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            self.stderr.write(
                self.style.ERROR(
                    'Perintah ini hanya diperbolehkan saat DJANGO_DEBUG=True.'
                )
            )
            return

        with transaction.atomic():
            customer_password = secrets.token_urlsafe(10)
            technician_password = secrets.token_urlsafe(10)
            admin_password = secrets.token_urlsafe(10)

            customer, _ = User.objects.update_or_create(
                username='demo_customer',
                defaults={
                    'email': 'demo.customer@fixit.local',
                    'role': User.Role.CUSTOMER,
                    'first_name': 'Demo',
                    'last_name': 'Customer',
                    'phone': '081200000001',
                    'is_active': True,
                    'is_staff': False,
                    'is_superuser': False,
                },
            )
            customer.set_password(customer_password)
            customer.save(update_fields=['password'])
            CustomerProfile.objects.update_or_create(
                user=customer,
                defaults={'preferred_contact': 'WhatsApp', 'is_active_customer': True},
            )

            technician_user, _ = User.objects.update_or_create(
                username='demo_technician',
                defaults={
                    'email': 'demo.technician@fixit.local',
                    'role': User.Role.TECHNICIAN,
                    'first_name': 'Demo',
                    'last_name': 'Technician',
                    'phone': '081200000002',
                    'is_active': True,
                    'is_staff': False,
                    'is_superuser': False,
                },
            )
            technician_user.set_password(technician_password)
            technician_user.save(update_fields=['password'])
            technician_profile, _ = TechnicianProfile.objects.update_or_create(
                user=technician_user,
                defaults={
                    'display_name': 'Teknisi Demo FixIt',
                    'bio': 'Teknisi demonstrasi untuk instalasi dan perbaikan rumah.',
                    'experience_years': 5,
                    'city': 'Bandung',
                    'service_area': 'Bandung dan sekitarnya',
                    'base_price': Decimal('150000.00'),
                    'verification_status': TechnicianProfile.Verification.VERIFIED,
                    'is_available': True,
                    'rating_average': Decimal('0.00'),
                    'jobs_completed': 0,
                },
            )

            admin_user, _ = User.objects.update_or_create(
                username='demo_admin',
                defaults={
                    'email': 'demo.admin@fixit.local',
                    'role': User.Role.ADMIN,
                    'first_name': 'Demo',
                    'last_name': 'Administrator',
                    'phone': '081200000003',
                    'is_active': True,
                    'is_staff': True,
                    'is_superuser': True,
                },
            )
            admin_user.set_password(admin_password)
            admin_user.save(update_fields=['password'])

            category, _ = Category.objects.get_or_create(
                slug='electrical-demo',
                defaults={
                    'name': 'Electrical Demo',
                    'description': 'Kategori demonstrasi instalasi dan perbaikan listrik.',
                    'is_active': True,
                },
            )
            service, _ = Service.objects.update_or_create(
                slug='electrical-installation-demo',
                defaults={
                    'category': category,
                    'name': 'Electrical Installation Demo',
                    'description': 'Pemasangan dan pengecekan instalasi listrik rumah.',
                    'starting_price': Decimal('150000.00'),
                    'is_active': True,
                },
            )
            TechnicianService.objects.update_or_create(
                technician=technician_profile,
                service=service,
                defaults={
                    'custom_price': Decimal('150000.00'),
                    'is_active': True,
                },
            )

            address, _ = Address.objects.update_or_create(
                user=customer,
                label='Alamat Demo',
                defaults={
                    'recipient_name': 'Demo Customer',
                    'phone': customer.phone,
                    'address_line': 'Jl. Demo FixIt No. 8',
                    'city': 'Bandung',
                    'postal_code': '40111',
                    'is_primary': True,
                },
            )

            scheduled_at = timezone.now() + timedelta(days=2)
            booking, created = Booking.objects.get_or_create(
                customer=customer,
                technician=technician_profile,
                service=service,
                address=address,
                defaults={
                    'status': Booking.Status.REQUESTED,
                    'scheduled_at': scheduled_at,
                    'duration_minutes': 120,
                    'urgency': Booking.Urgency.NORMAL,
                    'description': 'Demo jalur lengkap booking dan pembayaran FixIt.',
                },
            )

            if created:
                BookingStatusLog.objects.create(
                    booking=booking,
                    status=Booking.Status.REQUESTED,
                    changed_by=customer,
                    note='Booking demonstrasi dibuat.',
                )

            booking.status = Booking.Status.CUSTOMER_CONFIRMED
            booking.save(update_fields=['status', 'updated_at'])

            BookingStatusLog.objects.get_or_create(
                booking=booking,
                status=Booking.Status.CUSTOMER_CONFIRMED,
                changed_by=customer,
                defaults={'note': 'Pekerjaan dikonfirmasi pada data demonstrasi.'},
            )

            quotation, _ = Quotation.objects.update_or_create(
                booking=booking,
                version=1,
                defaults={
                    'technician': technician_profile,
                    'description': 'Quotation demonstrasi instalasi listrik.',
                    'status': Quotation.Status.APPROVED,
                    'labor_fee': Decimal('150000.00'),
                    'material_fee': Decimal('75000.00'),
                    'additional_fee': Decimal('25000.00'),
                    'expires_at': timezone.now() + timedelta(days=30),
                    'submitted_at': timezone.now(),
                },
            )
            QuotationItem.objects.update_or_create(
                quotation=quotation,
                name='Material instalasi',
                defaults={
                    'description': 'Rincian bahan demonstrasi.',
                    'quantity': 1,
                    'unit_price': Decimal('0.00'),
                },
            )

            payment, _ = Payment.objects.update_or_create(
                booking=booking,
                defaults={
                    'customer': customer,
                    'transaction_code': f'DEMO-{booking.public_code.hex[:12].upper()}',
                    'amount': Decimal('255000.00'),
                    'quotation_amount': Decimal('250000.00'),
                    'service_fee_amount': Decimal('5000.00'),
                    'commission_rate': Decimal('15.00'),
                    'commission_amount': Decimal('37500.00'),
                    'technician_net_amount': Decimal('212500.00'),
                    'method': Payment.Method.MANUAL,
                    'status': Payment.Status.VERIFIED,
                    'submitted_at': timezone.now(),
                    'paid_at': timezone.now(),
                    'verified_at': timezone.now(),
                    'verified_by': admin_user,
                },
            )
            PaymentVerificationLog.objects.get_or_create(
                payment=payment,
                action='VERIFIED',
                actor=admin_user,
                defaults={'note': 'Pembayaran demonstrasi telah diverifikasi.'},
            )
            Commission.objects.update_or_create(
                booking=booking,
                defaults={
                    'rate': Decimal('15.00'),
                    'amount': Decimal('37500.00'),
                    'net_earnings': Decimal('212500.00'),
                },
            )

            JobUpdate.objects.update_or_create(
                booking=booking,
                technician=technician_profile,
                stage=JobUpdate.Stage.CUSTOMER_CONFIRMED,
                defaults={
                    'description': 'Pekerjaan demonstrasi dikonfirmasi selesai.',
                },
            )

            review, _ = Review.objects.update_or_create(
                booking=booking,
                defaults={
                    'customer': customer,
                    'technician': technician_profile,
                    'rating': 5,
                    'comment': 'Teknisi demonstrasi sangat membantu dan tepat waktu.',
                    'is_hidden': False,
                },
            )
            technician_profile.rating_average = Decimal('5.00')
            technician_profile.jobs_completed = 1
            technician_profile.save(update_fields=['rating_average', 'jobs_completed'])

            complaint, _ = Complaint.objects.update_or_create(
                booking=booking,
                customer=customer,
                defaults={
                    'subject': 'Demonstrasi keluhan',
                    'description': 'Keluhan demonstrasi untuk melihat alur penanganan admin.',
                    'status': Complaint.Status.OPEN,
                },
            )
            ComplaintStatusLog.objects.get_or_create(
                complaint=complaint,
                status=Complaint.Status.OPEN,
                actor=customer,
                defaults={'note': 'Keluhan demonstrasi dibuat.'},
            )

        self.stdout.write(
            self.style.WARNING(
                'Akun demo bersifat development-only. Password hanya ditampilkan sekali ini.'
            )
        )
        self.stdout.write(f'demo_customer={customer.username} password={customer_password}')
        self.stdout.write(f'demo_technician={technician_user.username} password={technician_password}')
        self.stdout.write(f'demo_admin={admin_user.username} password={admin_password}')
