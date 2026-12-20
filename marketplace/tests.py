from django.test import TestCase
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from accounts.models import Address, CustomerProfile, TechnicianProfile, User
from marketplace.models import (
    Booking, Category, Commission, Notification, Payment, Review, Service,
)


class BookingAccessTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='pelanggan',
            email='pelanggan@fixit.test',
            password='testpass123',
            role=User.Role.CUSTOMER,
        )
        CustomerProfile.objects.create(user=self.customer)
        self.technician = User.objects.create_user(
            username='teknisi',
            email='teknisi@fixit.test',
            password='testpass123',
            role=User.Role.TECHNICIAN,
        )
        self.profile = TechnicianProfile.objects.create(
            user=self.technician,
            display_name='Teknisi Uji',
            verification_status=TechnicianProfile.Verification.VERIFIED,
        )
        category = Category.objects.create(name='Listrik', slug='listrik')
        self.service = Service.objects.create(category=category, name='Pemasangan', slug='pemasangan')
        self.address = Address.objects.create(
            user=self.customer,
            recipient_name='Pelanggan',
            phone='0812',
            address_line='Jl. Uji',
            city='Bandung',
        )

    def test_customer_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_technician_cannot_start_without_approved_quotation(self):
        self.client.force_login(self.technician)
        booking = Booking.objects.create(
            customer=self.customer,
            technician=self.profile,
            service=self.service,
            address=self.address,
            status=Booking.Status.INSPECTION,
            scheduled_at='2026-12-20T10:00:00Z',
            description='Perbaikan',
        )
        response = self.client.post(
            reverse('change_booking_status', args=[booking.public_code]),
            {'status': 'IN_PROGRESS'},
        )
        booking.refresh_from_db()
        self.assertNotEqual(booking.status, Booking.Status.IN_PROGRESS)
        self.assertEqual(response.status_code, 302)


class HomepageUITests(TestCase):
    def test_homepage_returns_without_placeholder_technician_or_category(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'public/home.html')
        self.assertContains(response, 'Solusi mudah untuk')
        self.assertContains(response, 'Cara kerja FixIt')
        self.assertContains(response, 'Belum ada kategori layanan yang tersedia.')


class Phase4ModelTests(TestCase):
    def test_portfolio_rejects_non_image_extension(self):
        from marketplace.forms import TechnicianPortfolioForm
        uploaded = SimpleUploadedFile(
            'malware.exe',
            b'MZ',
            content_type='application/octet-stream',
        )
        form = TechnicianPortfolioForm(files={'photo': uploaded}, data={
            'title': 'Pekerjaan Uji',
            'description': 'Deskripsi',
            'completed_at': '2026-12-01',
        })
        self.assertFalse(form.is_valid())


class Phase5BookingQuotationTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='booking-customer',
            email='booking-customer@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        CustomerProfile.objects.create(user=self.customer)
        self.other_customer = User.objects.create_user(
            username='booking-other',
            email='booking-other@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        self.technician = User.objects.create_user(
            username='booking-technician',
            email='booking-technician@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        self.profile = TechnicianProfile.objects.create(
            user=self.technician,
            display_name='Teknisi Booking',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
        )
        self.address = Address.objects.create(
            user=self.customer,
            recipient_name='Pelanggan',
            phone='081234',
            address_line='Jl. Booking',
            city='Bandung',
        )
        category = Category.objects.create(name='Booking Category', slug='booking-category')
        self.service = Service.objects.create(
            category=category,
            name='Booking Service',
            slug='booking-service',
            is_active=True,
        )
        from .models import TechnicianService
        TechnicianService.objects.create(
            technician=self.profile,
            service=self.service,
            is_active=True,
        )
        self.booking = Booking.objects.create(
            customer=self.customer,
            technician=self.profile,
            service=self.service,
            address=self.address,
            status=Booking.Status.REQUESTED,
            scheduled_at=timezone.now() + timedelta(days=2),
            description='Perbaikan booking',
        )

    def test_customer_only_sees_own_booking(self):
        self.client.force_login(self.other_customer)
        response = self.client.get(
            reverse('booking_detail', args=[self.booking.public_code])
        )
        self.assertEqual(response.status_code, 404)

    def test_technician_only_sees_assigned_booking(self):
        self.client.force_login(self.technician)
        response = self.client.get(
            reverse('booking_detail', args=[self.booking.public_code])
        )
        self.assertEqual(response.status_code, 200)

    def test_technician_accepts_booking_and_records_log(self):
        self.client.force_login(self.technician)
        response = self.client.post(
            reverse('change_booking_status', args=[self.booking.public_code]),
            {'status': 'ACCEPTED'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.ACCEPTED)
        self.assertTrue(self.booking.status_logs.filter(status='ACCEPTED').exists())
        self.assertTrue(Notification.objects.filter(
            user=self.customer,
            title='Booking diterima',
        ).exists())

    def test_technician_rejects_booking(self):
        self.client.force_login(self.technician)
        response = self.client.post(
            reverse('change_booking_status', args=[self.booking.public_code]),
            {'status': 'REJECTED', 'note': 'Jadwal tidak tersedia'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.REJECTED)
        self.assertTrue(Notification.objects.filter(
            user=self.customer,
            title='Booking ditolak',
        ).exists())

    def test_invalid_status_transition_is_rejected(self):
        self.client.force_login(self.technician)
        response = self.client.post(
            reverse('change_booking_status', args=[self.booking.public_code]),
            {'status': 'COMPLETED'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.REQUESTED)

    def test_quotation_total_is_calculated_server_side(self):
        from .models import Quotation, QuotationItem
        quotation = Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=1,
            labor_fee=Decimal('100000.00'),
            material_fee=Decimal('25000.00'),
            additional_fee=Decimal('5000.00'),
        )
        QuotationItem.objects.create(
            quotation=quotation,
            name='Komponen',
            quantity=2,
            unit_price=Decimal('15000.00'),
        )
        self.assertEqual(quotation.total, Decimal('160000.00'))

    def test_customer_cannot_approve_other_customer_quotation(self):
        from .models import Quotation
        quotation = Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=1,
            status='SUBMITTED',
            labor_fee=Decimal('100000.00'),
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.client.force_login(self.other_customer)
        response = self.client.post(
            reverse('quotation_decision', args=[self.booking.public_code, quotation.pk]),
            {'decision': 'approve'},
        )
        quotation.refresh_from_db()
        self.assertNotEqual(quotation.status, 'APPROVED')

    def test_customer_cannot_approve_expired_quotation(self):
        from .models import Quotation
        quotation = Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=1,
            status='SUBMITTED',
            labor_fee=Decimal('100000.00'),
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('quotation_decision', args=[self.booking.public_code, quotation.pk]),
            {'decision': 'approve'},
        )
        quotation.refresh_from_db()
        self.assertEqual(quotation.status, 'SUBMITTED')

    def test_approved_quotation_is_not_editable(self):
        from .models import Quotation
        quotation = Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=1,
            status='APPROVED',
            labor_fee=Decimal('100000.00'),
        )
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('quotation_decision', args=[self.booking.public_code, quotation.pk]),
            {'decision': 'approve'},
        )
        quotation.refresh_from_db()
        self.assertEqual(quotation.status, 'APPROVED')

    def test_in_progress_requires_approved_quotation(self):
        self.client.force_login(self.technician)
        self.booking.status = Booking.Status.CUSTOMER_APPROVED
        self.booking.save(update_fields=['status'])
        response = self.client.post(
            reverse('change_booking_status', args=[self.booking.public_code]),
            {'status': 'IN_PROGRESS'},
        )
        self.booking.refresh_from_db()
        self.assertNotEqual(self.booking.status, Booking.Status.IN_PROGRESS)

    def test_pending_and_rejected_technicians_cannot_accept_booking(self):
        self.profile.verification_status = TechnicianProfile.Verification.PENDING
        self.profile.save(update_fields=['verification_status'])
        self.client.force_login(self.technician)
        response = self.client.post(
            reverse('change_booking_status', args=[self.booking.public_code]),
            {'status': 'ACCEPTED'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.REQUESTED)

        self.profile.verification_status = TechnicianProfile.Verification.REJECTED
        self.profile.save(update_fields=['verification_status'])
        response = self.client.post(
            reverse('change_booking_status', args=[self.booking.public_code]),
            {'status': 'ACCEPTED'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.REQUESTED)

    def test_customer_can_create_booking_for_verified_technician(self):
        self.client.force_login(self.customer)
        scheduled_at = (timezone.now() + timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(reverse('create_booking'), {
            'technician': self.profile.pk,
            'service': self.service.pk,
            'address': self.address.pk,
            'scheduled_at': scheduled_at,
            'duration_minutes': '120',
            'urgency': Booking.Urgency.NORMAL,
            'description': 'Booking dibuat melalui test.',
        })
        created = Booking.objects.filter(customer=self.customer).exclude(pk=self.booking.pk).first()
        self.assertIsNotNone(created)
        self.assertEqual(created.status, Booking.Status.REQUESTED)
        self.assertTrue(created.status_logs.filter(status='REQUESTED').exists())

    def test_customer_can_approve_valid_quotation(self):
        from .models import Quotation
        quotation = Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=1,
            status='SUBMITTED',
            labor_fee=Decimal('100000.00'),
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.booking.status = Booking.Status.QUOTATION_SUBMITTED
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('quotation_decision', args=[self.booking.public_code, quotation.pk]),
            {'decision': 'approve'},
        )
        quotation.refresh_from_db()
        self.booking.refresh_from_db()
        self.assertEqual(quotation.status, 'APPROVED')
        self.assertEqual(self.booking.status, Booking.Status.CUSTOMER_APPROVED)

    def test_reschedule_records_status_and_notification(self):
        self.booking.status = Booking.Status.ACCEPTED
        self.booking.save(update_fields=['status'])
        new_schedule = (timezone.now() + timedelta(days=4)).strftime('%Y-%m-%dT%H:%M')
        self.client.force_login(self.technician)
        response = self.client.post(
            reverse('reschedule_booking', args=[self.booking.public_code]),
            {'scheduled_at': new_schedule},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.RESCHEDULED)
        self.assertTrue(self.booking.status_logs.filter(status='RESCHEDULED').exists())
        self.assertTrue(Notification.objects.filter(
            user=self.customer,
            title='Jadwal booking berubah',
        ).exists())

    def test_schedule_conflict_is_rejected(self):
        conflict = Booking.objects.create(
            customer=self.other_customer,
            technician=self.profile,
            service=self.service,
            address=self.address,
            status=Booking.Status.ACCEPTED,
            scheduled_at=self.booking.scheduled_at,
            description='Booking benturan',
        )
        scheduled_at = (self.booking.scheduled_at + timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M')
        self.client.force_login(self.technician)
        response = self.client.post(reverse('create_booking'), {
            'technician': self.profile.pk,
            'service': self.service.pk,
            'address': self.address.pk,
            'scheduled_at': scheduled_at,
            'duration_minutes': '120',
            'urgency': Booking.Urgency.NORMAL,
            'description': 'Harus ditolak',
        })
        self.assertFalse(
            Booking.objects.filter(
                customer=self.customer,
                description='Harus ditolak',
            ).exists()
        )

    def test_duration_overlap_uses_existing_booking_duration(self):
        from .forms import BookingForm
        existing_end = self.booking.scheduled_at + timedelta(minutes=180)
        attempted_start = timezone.localtime(existing_end - timedelta(minutes=30))
        self.booking.duration_minutes = 180
        self.booking.save(update_fields=['duration_minutes'])
        form = BookingForm(
            data={
                'technician': self.profile.pk,
                'service': self.service.pk,
                'address': self.address.pk,
                'scheduled_at': attempted_start.strftime('%Y-%m-%dT%H:%M'),
                'duration_minutes': 60,
                'urgency': Booking.Urgency.NORMAL,
                'description': 'Benturan durasi',
            },
            user=self.customer,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('jadwal benturan', str(form.errors).lower())

    def test_cancelled_booking_does_not_block_schedule(self):
        from .forms import BookingForm
        self.booking.status = Booking.Status.CANCELLED
        self.booking.duration_minutes = 180
        self.booking.save(update_fields=['status', 'duration_minutes'])
        form = BookingForm(
            data={
                'technician': self.profile.pk,
                'service': self.service.pk,
                'address': self.address.pk,
                'scheduled_at': self.booking.scheduled_at.strftime('%Y-%m-%dT%H:%M'),
                'duration_minutes': 60,
                'urgency': Booking.Urgency.NORMAL,
                'description': 'Slot kembali tersedia',
            },
            user=self.customer,
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_repeated_accept_request_creates_only_one_notification(self):
        self.client.force_login(self.technician)
        url = reverse('change_booking_status', args=[self.booking.public_code])
        self.client.post(url, {'status': 'ACCEPTED'})
        self.client.post(url, {'status': 'ACCEPTED'})
        self.assertEqual(Notification.objects.filter(
            user=self.customer,
            title='Booking diterima',
        ).count(), 1)

    def test_revision_preserves_old_quotation_and_new_version_is_new(self):
        from .models import Quotation
        old = Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=1,
            status='SUBMITTED',
            labor_fee=Decimal('100000.00'),
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.booking.status = Booking.Status.QUOTATION_SUBMITTED
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.customer)
        self.client.post(
            reverse('quotation_decision', args=[self.booking.public_code, old.pk]),
            {'decision': 'revision', 'revision_note': 'Turunkan biaya'},
        )
        old.refresh_from_db()
        self.assertEqual(old.status, 'REVISION_REQUESTED')
        self.assertEqual(old.revision_note, 'Turunkan biaya')
        self.booking.status = Booking.Status.INSPECTION
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.technician)
        response = self.client.post(
            reverse('quotation_create', args=[self.booking.public_code]),
            {
                'description': 'Versi revisi',
                'labor_fee': '90000',
                'material_fee': '0',
                'additional_fee': '0',
                'expires_at': (timezone.now() + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M'),
                'notes': 'Sudah direvisi',
                'items-TOTAL_FORMS': '1',
                'items-INITIAL_FORMS': '0',
                'items-MIN_NUM_FORMS': '0',
                'items-MAX_NUM_FORMS': '1000',
                'items-0-name': 'Komponen',
                'items-0-description': '',
                'items-0-quantity': '1',
                'items-0-unit_price': '0',
            },
        )
        new_quote = self.booking.quotations.order_by('-version').first()
        self.assertIsNotNone(new_quote)
        self.assertEqual(new_quote.version, 2)
        self.assertEqual(old.version, 1)
        self.assertEqual(old.status, 'REVISION_REQUESTED')

    def test_old_quotation_version_cannot_be_approved_after_revision(self):
        from .models import Quotation
        old = Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=1,
            status='SUBMITTED',
            labor_fee=Decimal('100000.00'),
            expires_at=timezone.now() + timedelta(days=1),
        )
        new = Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=2,
            status='SUBMITTED',
            labor_fee=Decimal('90000.00'),
            expires_at=timezone.now() + timedelta(days=1),
        )
        self.booking.status = Booking.Status.QUOTATION_SUBMITTED
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.customer)
        self.client.post(
            reverse('quotation_decision', args=[self.booking.public_code, old.pk]),
            {'decision': 'approve'},
        )
        old.refresh_from_db()
        new.refresh_from_db()
        self.assertEqual(old.status, 'SUBMITTED')
        self.assertEqual(new.status, 'SUBMITTED')

    def test_technician_document_uses_private_storage(self):
        from accounts.models import TechnicianDocument
        document = TechnicianDocument(
            technician=self.profile,
            title='KTP',
        )
        self.assertNotEqual(
            str(document.file.storage.location),
            str(settings.MEDIA_ROOT),
        )

    def test_portfolio_rejects_file_over_size_limit(self):
        from marketplace.forms import TechnicianPortfolioForm
        uploaded = SimpleUploadedFile(
            'large.jpg',
            b'x' * (5 * 1024 * 1024 + 1),
            content_type='image/jpeg',
        )
        form = TechnicianPortfolioForm(files={'photo': uploaded}, data={
            'title': 'Pekerjaan Uji',
            'description': 'Deskripsi',
            'completed_at': '2026-12-01',
        })
        self.assertFalse(form.is_valid())


class Phase6JobPaymentTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='phase6-customer',
            email='phase6-customer@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        self.other_customer = User.objects.create_user(
            username='phase6-other',
            email='phase6-other@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        self.technician = User.objects.create_user(
            username='phase6-technician',
            email='phase6-technician@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        self.other_technician = User.objects.create_user(
            username='phase6-other-technician',
            email='phase6-other-technician@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        self.admin = User.objects.create_user(
            username='phase6-admin',
            email='phase6-admin@fixit.test',
            password='StrongPass123!',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.profile = TechnicianProfile.objects.create(
            user=self.technician,
            display_name='Teknisi Phase 6',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
        )
        self.other_profile = TechnicianProfile.objects.create(
            user=self.other_technician,
            display_name='Teknisi Phase 6 Lain',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
        )
        self.address = Address.objects.create(
            user=self.customer,
            recipient_name='Pelanggan Phase 6',
            phone='081234',
            address_line='Jl. Phase 6',
            city='Bandung',
        )
        category = Category.objects.create(name='Phase 6 Category', slug='phase-6-category')
        self.service = Service.objects.create(
            category=category,
            name='Phase 6 Service',
            slug='phase-6-service',
            is_active=True,
        )
        from marketplace.models import TechnicianService
        TechnicianService.objects.create(
            technician=self.profile,
            service=self.service,
            is_active=True,
        )
        self.booking = Booking.objects.create(
            customer=self.customer,
            technician=self.profile,
            service=self.service,
            address=self.address,
            status=Booking.Status.CUSTOMER_APPROVED,
            scheduled_at=timezone.now() + timedelta(days=2),
            duration_minutes=120,
            description='Pekerjaan phase 6',
        )

    def valid_image(self, name='proof.jpg'):
        from io import BytesIO
        from PIL import Image
        output = BytesIO()
        Image.new('RGB', (20, 20), color=(255, 255, 255)).save(output, format='JPEG')
        return SimpleUploadedFile(name, output.getvalue(), content_type='image/jpeg')

    def create_approved_quotation(self):
        from marketplace.models import Quotation
        return Quotation.objects.create(
            booking=self.booking,
            technician=self.profile,
            version=1,
            status='APPROVED',
            labor_fee=Decimal('150000.00'),
            material_fee=Decimal('75000.00'),
            additional_fee=Decimal('25000.00'),
            expires_at=timezone.now() + timedelta(days=3),
        )

    def test_technician_cannot_access_other_job(self):
        self.client.force_login(self.other_technician)
        response = self.client.get(reverse('job_detail', args=[self.booking.public_code]))
        self.assertEqual(response.status_code, 404)

    def test_customer_can_only_view_own_job(self):
        self.client.force_login(self.other_customer)
        response = self.client.get(reverse('job_detail', args=[self.booking.public_code]))
        self.assertEqual(response.status_code, 404)

    def test_job_cannot_start_without_approved_quotation(self):
        self.client.force_login(self.technician)
        response = self.client.post(
            reverse('job_update', args=[self.booking.public_code]),
            {'stage': 'STARTED', 'description': 'Mulai pekerjaan'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.CUSTOMER_APPROVED)

    def test_job_progress_and_complete_are_recorded(self):
        quotation = self.create_approved_quotation()
        self.client.force_login(self.technician)
        start = self.client.post(
            reverse('job_update', args=[self.booking.public_code]),
            {'stage': 'STARTED', 'description': 'Mulai pekerjaan'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.IN_PROGRESS)
        self.assertTrue(self.booking.job_updates.filter(stage='STARTED').exists())

        progress = self.client.post(
            reverse('job_update', args=[self.booking.public_code]),
            {'stage': 'PROGRESS', 'description': 'Perbaikan setengah selesai'},
        )
        self.assertTrue(self.booking.job_updates.filter(stage='PROGRESS').exists())

        complete = self.client.post(
            reverse('job_complete', args=[self.booking.public_code]),
            {'note': 'Pekerjaan selesai'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.COMPLETED)

    def test_customer_can_confirm_own_job(self):
        quotation = self.create_approved_quotation()
        self.booking.status = Booking.Status.COMPLETED
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('job_confirm', args=[self.booking.public_code]),
            {'note': 'Sudah sesuai'},
        )
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.CUSTOMER_CONFIRMED)
        self.assertTrue(self.booking.job_updates.filter(stage='CUSTOMER_CONFIRMED').exists())

    def test_customer_cannot_confirm_other_job(self):
        self.booking.status = Booking.Status.COMPLETED
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.other_customer)
        response = self.client.post(
            reverse('job_confirm', args=[self.booking.public_code]),
            {'note': 'Tidak berhak'},
        )
        self.assertEqual(response.status_code, 404)

    def test_payment_calculation_from_quotation_is_server_side(self):
        quotation = self.create_approved_quotation()
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {
                'method': 'MANUAL',
                'proof': self.valid_image(),
                'amount': '1',
                'commission_rate': '1',
            },
        )
        payment = Payment.objects.get(booking=self.booking)
        self.assertEqual(payment.status, 'PROOF_SUBMITTED')
        self.assertEqual(payment.quotation_amount, Decimal('250000.00'))
        self.assertEqual(payment.service_fee_amount, Decimal('5000.00'))
        self.assertEqual(payment.amount, Decimal('255000.00'))
        self.assertEqual(payment.commission_amount, Decimal('37500.00'))
        self.assertEqual(payment.technician_net_amount, Decimal('212500.00'))
        self.client.force_login(self.admin)
        payment = Payment.objects.get(booking=self.booking)
        self.client.post(
            reverse('payment_verify', args=[payment.pk]),
            {'action': 'verify', 'note': ''},
        )
        commission = Commission.objects.get(booking=self.booking)
        self.assertEqual(commission.amount, Decimal('37500.00'))
        self.assertEqual(commission.net_earnings, Decimal('212500.00'))

    def test_customer_cannot_verify_payment(self):
        quotation = self.create_approved_quotation()
        self.client.force_login(self.customer)
        self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {'method': 'MANUAL', 'proof': self.valid_image()},
        )
        payment = Payment.objects.get(booking=self.booking)
        self.client.post(
            reverse('payment_verify', args=[payment.pk]),
            {'action': 'verify', 'note': ''},
        )
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'PROOF_SUBMITTED')

    def test_admin_verify_is_idempotent_and_rejection_allows_resubmit(self):
        self.create_approved_quotation()
        self.client.force_login(self.customer)
        self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {'method': 'MANUAL', 'proof': self.valid_image()},
        )
        payment = Payment.objects.get(booking=self.booking)

        self.client.force_login(self.admin)
        verify_url = reverse('payment_verify', args=[payment.pk])
        self.client.post(verify_url, {'action': 'verify', 'note': ''})
        self.client.post(verify_url, {'action': 'verify', 'note': ''})
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'VERIFIED')
        self.assertEqual(
            payment.verification_logs.filter(action='VERIFIED').count(),
            1,
        )

    def test_rejected_payment_can_be_resubmitted_and_is_logged(self):
        self.create_approved_quotation()
        self.client.force_login(self.customer)
        self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {'method': 'MANUAL', 'proof': self.valid_image()},
        )
        payment = Payment.objects.get(booking=self.booking)
        self.client.force_login(self.admin)
        self.client.post(
            reverse('payment_verify', args=[payment.pk]),
            {'action': 'reject', 'note': 'Bukti tidak terbaca'},
        )
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'REJECTED')
        self.assertEqual(payment.rejection_note, 'Bukti tidak terbaca')

        self.client.force_login(self.customer)
        self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {'method': 'MANUAL', 'proof': self.valid_image('resubmit.jpg')},
        )
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'PROOF_SUBMITTED')

    def test_invalid_payment_proof_is_rejected(self):
        self.create_approved_quotation()
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {
                'method': 'MANUAL',
                'proof': SimpleUploadedFile(
                    'proof.txt',
                    b'not an image',
                    content_type='text/plain',
                ),
            },
        )
        self.assertFalse(Payment.objects.filter(booking=self.booking).exists())

    def test_payment_and_job_files_are_not_public_to_unauthorized_user(self):
        quotation = self.create_approved_quotation()
        self.client.force_login(self.customer)
        self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {'method': 'MANUAL', 'proof': self.valid_image()},
        )
        payment = Payment.objects.get(booking=self.booking)
        self.client.force_login(self.other_customer)
        payment_response = self.client.get(reverse('payment_proof', args=[payment.pk]))
        self.assertEqual(payment_response.status_code, 404)

    def test_phase6_financial_example_uses_exact_snapshot(self):
        from marketplace.services import calculate_payment_snapshot
        quotation = self.create_approved_quotation()
        snapshot = calculate_payment_snapshot(quotation)
        self.assertEqual(snapshot['quotation_amount'], Decimal('250000.00'))
        self.assertEqual(snapshot['service_fee_amount'], Decimal('5000.00'))
        self.assertEqual(snapshot['customer_amount'], Decimal('255000.00'))
        self.assertEqual(snapshot['commission_amount'], Decimal('37500.00'))
        self.assertEqual(snapshot['technician_net_amount'], Decimal('212500.00'))

    def test_commission_is_not_created_before_admin_verification(self):
        self.create_approved_quotation()
        self.client.force_login(self.customer)
        self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {'method': 'MANUAL', 'proof': self.valid_image()},
        )
        self.assertFalse(Commission.objects.filter(booking=self.booking).exists())

    def test_admin_verification_creates_one_commission_snapshot(self):
        self.create_approved_quotation()
        self.client.force_login(self.customer)
        self.client.post(
            reverse('payment_create', args=[self.booking.public_code]),
            {'method': 'MANUAL', 'proof': self.valid_image()},
        )
        payment = Payment.objects.get(booking=self.booking)
        self.client.force_login(self.admin)
        url = reverse('payment_verify', args=[payment.pk])
        self.client.post(url, {'action': 'verify', 'note': ''})
        self.client.post(url, {'action': 'verify', 'note': ''})
        payment.refresh_from_db()
        commissions = Commission.objects.filter(booking=self.booking)
        self.assertEqual(commissions.count(), 1)
        commission = commissions.get()
        self.assertEqual(commission.rate, Decimal('15.00'))
        self.assertEqual(commission.amount, Decimal('37500.00'))
        self.assertEqual(commission.net_earnings, Decimal('212500.00'))

    def test_booking_and_portfolio_use_private_storage(self):
        from accounts.storage import private_booking_storage, private_portfolio_storage
        self.assertNotEqual(
            str(private_booking_storage().location),
            str(settings.MEDIA_ROOT),
        )
        self.assertNotEqual(
            str(private_portfolio_storage().location),
            str(settings.MEDIA_ROOT),
        )

    def test_job_update_form_excludes_terminal_stages(self):
        from marketplace.forms import JobUpdateForm
        form = JobUpdateForm(data={
            'stage': 'COMPLETED',
            'description': 'Tahap terminal tidak boleh lewat form update',
        })
        self.assertFalse(form.is_valid())

    def test_job_complete_twice_creates_one_completed_update(self):
        quotation = self.create_approved_quotation()
        self.booking.status = Booking.Status.IN_PROGRESS
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.technician)
        url = reverse('job_complete', args=[self.booking.public_code])
        self.client.post(url, {'note': 'Selesai'})
        self.client.post(url, {'note': 'Selesai lagi'})
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, Booking.Status.COMPLETED)
        self.assertEqual(
            self.booking.job_updates.filter(stage='COMPLETED').count(),
            1,
        )


class Phase7ReviewComplaintAdminTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='phase7-customer',
            email='phase7-customer@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        self.other_customer = User.objects.create_user(
            username='phase7-other',
            email='phase7-other@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        self.technician = User.objects.create_user(
            username='phase7-technician',
            email='phase7-technician@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        self.other_technician = User.objects.create_user(
            username='phase7-other-tech',
            email='phase7-other-tech@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        self.admin = User.objects.create_user(
            username='phase7-admin',
            email='phase7-admin@fixit.test',
            password='StrongPass123!',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        from accounts.models import CustomerProfile
        CustomerProfile.objects.create(user=self.customer)
        self.profile = TechnicianProfile.objects.create(
            user=self.technician,
            display_name='Teknisi Phase 7',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
        )
        self.other_profile = TechnicianProfile.objects.create(
            user=self.other_technician,
            display_name='Teknisi Phase 7 Lain',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
        )
        self.address = Address.objects.create(
            user=self.customer,
            recipient_name='Pelanggan Phase 7',
            phone='081234',
            address_line='Jl. Phase 7',
            city='Bandung',
        )
        category = Category.objects.create(name='Phase 7 Category', slug='phase-7-category')
        self.service = Service.objects.create(
            category=category,
            name='Phase 7 Service',
            slug='phase-7-service',
            is_active=True,
        )
        self.booking = Booking.objects.create(
            customer=self.customer,
            technician=self.profile,
            service=self.service,
            address=self.address,
            status=Booking.Status.CUSTOMER_CONFIRMED,
            scheduled_at=timezone.now() + timedelta(days=1),
            description='Booking phase 7',
        )

    def valid_image(self, name='phase7.jpg'):
        from io import BytesIO
        from PIL import Image
        output = BytesIO()
        Image.new('RGB', (20, 20), color=(255, 255, 255)).save(output, format='JPEG')
        return SimpleUploadedFile(name, output.getvalue(), content_type='image/jpeg')

    def test_customer_cannot_access_admin_dashboard(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_customer_cannot_review_other_customer_booking(self):
        self.client.force_login(self.other_customer)
        response = self.client.post(
            reverse('add_review', args=[self.booking.public_code]),
            {'rating': 5, 'comment': 'Tidak berhak'},
        )
        self.assertEqual(response.status_code, 404)

    def test_review_before_confirmation_is_rejected(self):
        self.booking.status = Booking.Status.COMPLETED
        self.booking.save(update_fields=['status'])
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('add_review', args=[self.booking.public_code]),
            {'rating': 5, 'comment': 'Terlalu cepat'},
        )
        self.assertFalse(Review.objects.filter(booking=self.booking).exists())

    def test_customer_can_create_one_review_and_duplicate_is_rejected(self):
        self.client.force_login(self.customer)
        url = reverse('add_review', args=[self.booking.public_code])
        first = self.client.post(url, {'rating': 5, 'comment': 'Sangat baik'})
        second = self.client.post(url, {'rating': 4, 'comment': 'Duplikat'})
        self.assertEqual(Review.objects.filter(booking=self.booking).count(), 1)
        review = Review.objects.get(booking=self.booking)
        self.assertEqual(review.rating, 5)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.rating_average, Decimal('5.00'))

    def test_hidden_review_is_excluded_from_public_rating(self):
        review = Review.objects.create(
            booking=self.booking,
            customer=self.customer,
            technician=self.profile,
            rating=1,
        )
        self.profile.rating_average = Decimal('1.00')
        self.profile.save(update_fields=['rating_average'])
        self.client.force_login(self.admin)
        self.client.post(
            reverse('review_moderate', args=[review.pk]),
            {'action': 'hide', 'note': 'Konten tidak sesuai'},
        )
        review.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertTrue(review.is_hidden)
        self.assertEqual(self.profile.rating_average, Decimal('0.00'))
        self.assertTrue(review.moderation_logs.filter(action='HIDDEN').exists())

    def test_customer_cannot_create_complaint_for_other_booking(self):
        self.client.force_login(self.other_customer)
        response = self.client.post(
            reverse('complaint_create', args=[self.booking.public_code]),
            {'subject': 'Tidak berhak', 'description': 'Booking milik orang lain'},
        )
        self.assertEqual(response.status_code, 404)

    def test_customer_cannot_decide_complaint(self):
        from marketplace.models import Complaint
        complaint = Complaint.objects.create(
            booking=self.booking,
            customer=self.customer,
            subject='Keluhan',
            description='Deskripsi keluhan',
        )
        self.client.force_login(self.customer)
        response = self.client.post(
            reverse('complaint_decision', args=[complaint.pk]),
            {'status': 'RESOLVED', 'decision': 'Keputusan sendiri'},
        )
        complaint.refresh_from_db()
        self.assertNotEqual(complaint.status, 'RESOLVED')

    def test_technician_cannot_access_other_complaint(self):
        from marketplace.models import Complaint
        complaint = Complaint.objects.create(
            booking=self.booking,
            customer=self.customer,
            subject='Keluhan',
            description='Deskripsi keluhan',
        )
        self.client.force_login(self.other_technician)
        response = self.client.get(reverse('complaint_detail', args=[complaint.pk]))
        self.assertEqual(response.status_code, 404)

    def test_only_admin_can_resolve_complaint(self):
        from marketplace.models import Complaint
        complaint = Complaint.objects.create(
            booking=self.booking,
            customer=self.customer,
            subject='Keluhan',
            description='Deskripsi keluhan',
        )
        self.client.force_login(self.technician)
        technician_response = self.client.post(
            reverse('complaint_technician_response', args=[complaint.pk]),
            {'response': 'Teknisi memberikan tanggapan'},
        )
        complaint.refresh_from_db()
        self.assertEqual(complaint.status, 'UNDER_REVIEW')

        self.client.force_login(self.admin)
        decision = self.client.post(
            reverse('complaint_decision', args=[complaint.pk]),
            {'status': 'RESOLVED', 'decision': 'Keluhan telah diselesaikan'},
        )
        complaint.refresh_from_db()
        self.assertEqual(complaint.status, 'RESOLVED')
        self.assertTrue(complaint.status_logs.filter(status='RESOLVED').exists())

    def test_admin_statistics_only_count_verified_payments(self):
        Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            transaction_code='TEST-UNVERIFIED',
            amount=Decimal('255000.00'),
            commission_amount=Decimal('37500.00'),
            technician_net_amount=Decimal('212500.00'),
            status='PROOF_SUBMITTED',
        )
        self.client.force_login(self.admin)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertContains(response, '0')

    def test_private_booking_photo_authorization(self):
        self.booking.damage_photo = self.valid_image('booking.jpg')
        self.booking.save(update_fields=['damage_photo'])
        url = reverse('booking_document', args=[self.booking.public_code])

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.other_customer)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.other_technician)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.profile.user)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_private_payment_proof_authorization(self):
        payment = Payment.objects.create(
            booking=self.booking,
            customer=self.customer,
            transaction_code='PHASE7-PRIVATE',
            amount=Decimal('255000.00'),
            status='PROOF_SUBMITTED',
            proof=self.valid_image('payment.jpg'),
        )
        url = reverse('payment_proof', args=[payment.pk])

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.other_customer)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.profile.user)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_private_job_document_authorization(self):
        from marketplace.models import JobUpdate
        update = JobUpdate.objects.create(
            booking=self.booking,
            technician=self.profile,
            stage='PROGRESS',
            description='Update privat',
            photo=self.valid_image('job.jpg'),
        )
        url = reverse('job_document', args=[self.booking.public_code, update.pk])

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.other_customer)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.other_profile.user)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.profile.user)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_private_direct_media_urls_not_expose_phase7_files(self):
        self.booking.damage_photo = self.valid_image('direct.jpg')
        self.booking.save(update_fields=['damage_photo'])
        direct_url = f"/media/{self.booking.damage_photo.name}"
        self.client.force_login(self.other_customer)
        response = self.client.get(direct_url)
        self.assertNotEqual(response.status_code, 200)

    def test_sensitive_media_directory_is_blocked_by_url(self):
        self.client.logout()
        paths = (
            '/media/technician_documents/document.txt',
            '/media/payment_proofs/proof.jpg',
            '/media/booking_photos/booking.jpg',
            '/media/technician_portfolio/portfolio.jpg',
            '/media/job_updates/job.jpg',
        )
        for path in paths:
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_private_portfolio_authorization(self):
        from marketplace.models import TechnicianPortfolio
        portfolio = TechnicianPortfolio.objects.create(
            technician=self.profile,
            title='Portofolio Phase 7',
            photo=self.valid_image('portfolio.jpg'),
        )
        url = reverse('technician_portfolio_document', args=[portfolio.pk])

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.profile.user)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.other_profile.user)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_private_technician_document_authorization(self):
        from accounts.models import TechnicianDocument
        document = TechnicianDocument.objects.create(
            technician=self.profile,
            title='KTP Phase 7',
            file=SimpleUploadedFile(
                'ktp.pdf',
                b'%PDF-1.4 private',
                content_type='application/pdf',
            ),
        )
        url = reverse('technician_document', args=[document.pk])

        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.other_profile.user)
        self.assertEqual(self.client.get(url).status_code, 404)

        self.client.force_login(self.profile.user)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)
