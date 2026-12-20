from datetime import timedelta
from decimal import Decimal
from urllib.parse import unquote

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Address, CustomerProfile, TechnicianProfile
from accounts.validators import build_whatsapp_url, normalize_indonesian_phone
from marketplace.models import Booking, Category, Service
from marketplace.utils.whatsapp import generate_booking_whatsapp_url, get_booking_whatsapp_context


User = get_user_model()


class WhatsAppIntegrationTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='wa-customer',
            email='wa-customer@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
            phone='081234567890',
            whatsapp_number='6281234567890',
            whatsapp_consent=True,
        )
        CustomerProfile.objects.create(user=self.customer)

        self.other_customer = User.objects.create_user(
            username='wa-other-customer',
            email='wa-other@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
            phone='081211112222',
            whatsapp_number='6281211112222',
        )

        self.tech_user = User.objects.create_user(
            username='wa-tech',
            email='wa-tech@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
            phone='081355556666',
            whatsapp_number='6281355556666',
            whatsapp_consent=True,
        )
        self.admin_user = User.objects.create_user(
            username='wa-admin',
            email='wa-admin@fixit.test',
            password='StrongPass123!',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.other_tech_user = User.objects.create_user(
            username='wa-other-tech',
            email='wa-other-tech@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
            phone='081399990000',
            whatsapp_number='6281399990000',
        )
        self.tech = TechnicianProfile.objects.create(
            user=self.tech_user,
            display_name='Teknisi WhatsApp',
            city='Bandung',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
        )
        self.other_tech = TechnicianProfile.objects.create(
            user=self.other_tech_user,
            display_name='Teknisi Lain',
            city='Jakarta',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
        )
        self.address = Address.objects.create(
            user=self.customer,
            label='Rumah',
            recipient_name='Pelanggan WA',
            phone='081234567890',
            address_line='Jl. Asia Afrika 88',
            city='Bandung',
        )
        self.category = Category.objects.create(name='AC WA', slug='ac-wa')
        self.service = Service.objects.create(
            category=self.category,
            name='AC Cleaning',
            slug='ac-cleaning-wa',
            starting_price=Decimal('75000.00'),
        )
        self.booking = Booking.objects.create(
            customer=self.customer,
            technician=self.tech,
            service=self.service,
            address=self.address,
            status=Booking.Status.ACCEPTED,
            scheduled_at=timezone.now() + timedelta(days=2),
            description='Pembersihan unit AC',
        )

    # --- Phone validation tests ---
    def test_indonesian_phone_normalization(self):
        self.assertEqual(normalize_indonesian_phone('081234567890'), '6281234567890')
        self.assertEqual(normalize_indonesian_phone('6281234567890'), '6281234567890')
        self.assertEqual(normalize_indonesian_phone('+6281234567890'), '6281234567890')
        self.assertEqual(normalize_indonesian_phone('0812-3456-7890'), '6281234567890')
        self.assertEqual(normalize_indonesian_phone(''), '')

    def test_invalid_phone_numbers_rejected(self):
        with self.assertRaises(ValidationError):
            normalize_indonesian_phone('08123')
        with self.assertRaises(ValidationError):
            normalize_indonesian_phone('0812abc7890')
        with self.assertRaises(ValidationError):
            normalize_indonesian_phone('123456789012')

    # --- WhatsApp URL tests ---
    def test_whatsapp_url_generation_and_encoding(self):
        url = generate_booking_whatsapp_url(self.customer, self.booking)
        self.assertTrue(url.startswith('https://wa.me/6281355556666?text='))
        decoded = unquote(url.split('text=', 1)[1])
        self.assertIn(self.booking.short_code, decoded)
        self.assertIn('AC Cleaning', decoded)

        tech_url = generate_booking_whatsapp_url(self.tech_user, self.booking)
        self.assertTrue(tech_url.startswith('https://wa.me/6281234567890?text='))
        decoded_tech = unquote(tech_url.split('text=', 1)[1])
        self.assertIn(self.booking.short_code, decoded_tech)
        self.assertIn('AC Cleaning', decoded_tech)

        self.assertEqual(build_whatsapp_url('', 'Halo'), '')

    # --- Authorization & Privacy tests ---
    def test_booking_parties_can_access_whatsapp_and_others_denied(self):
        # Anonymous user denied (redirect to login)
        resp_anon = self.client.get(reverse('booking_whatsapp_redirect', args=[self.booking.public_code]))
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn(reverse('login'), resp_anon.url)

        # Booking owner customer allowed
        self.client.force_login(self.customer)
        resp_cust = self.client.get(reverse('booking_whatsapp_redirect', args=[self.booking.public_code]))
        self.assertEqual(resp_cust.status_code, 302)
        self.assertTrue(resp_cust.url.startswith('https://wa.me/6281355556666?text='))

        # Assigned technician allowed
        self.client.force_login(self.tech_user)
        resp_tech = self.client.get(reverse('booking_whatsapp_redirect', args=[self.booking.public_code]))
        self.assertEqual(resp_tech.status_code, 302)
        self.assertTrue(resp_tech.url.startswith('https://wa.me/6281234567890?text='))

        # Unrelated customer denied
        self.client.force_login(self.other_customer)
        self.assertEqual(
            self.client.get(reverse('booking_whatsapp_redirect', args=[self.booking.public_code])).status_code,
            404,
        )

        # Unassigned technician denied
        self.client.force_login(self.other_tech_user)
        self.assertEqual(
            self.client.get(reverse('booking_whatsapp_redirect', args=[self.booking.public_code])).status_code,
            404,
        )

    def test_rejected_cancelled_and_missing_number_or_consent_do_not_expose_whatsapp(self):
        for status in (Booking.Status.REQUESTED, Booking.Status.REJECTED, Booking.Status.CANCELLED):
            self.booking.status = status
            self.booking.save(update_fields=['status'])
            self.assertFalse(get_booking_whatsapp_context(self.customer, self.booking)['allowed'])
            self.client.force_login(self.customer)
            detail = self.client.get(reverse('booking_detail', args=[self.booking.public_code]))
            self.assertNotContains(detail, 'Chat via WhatsApp')

        # Eligible status, but consent revoked
        self.booking.status = Booking.Status.ACCEPTED
        self.booking.save(update_fields=['status'])
        self.tech_user.whatsapp_consent = False
        self.tech_user.save(update_fields=['whatsapp_consent'])
        self.assertFalse(get_booking_whatsapp_context(self.customer, self.booking)['allowed'])

        # Consent restored, but missing number
        self.tech_user.whatsapp_consent = True
        self.tech_user.whatsapp_number = ''
        self.tech_user.phone = ''
        self.tech_user.save(update_fields=['whatsapp_consent', 'whatsapp_number', 'phone'])
        self.assertEqual(generate_booking_whatsapp_url(self.customer, self.booking), '')
        detail_missing = self.client.get(reverse('booking_detail', args=[self.booking.public_code]))
        self.assertContains(detail_missing, 'Nomor WhatsApp belum tersedia.')
        self.assertNotContains(detail_missing, 'Hubungi Teknisi via WhatsApp')

    def test_admin_can_access_both_customer_and_technician_whatsapp(self):
        self.client.force_login(self.admin_user)
        resp_cust = self.client.get(
            reverse('booking_whatsapp_redirect', args=[self.booking.public_code]) + '?target=customer'
        )
        self.assertEqual(resp_cust.status_code, 302)
        self.assertTrue(resp_cust.url.startswith('https://wa.me/6281234567890?text='))

        resp_tech = self.client.get(
            reverse('booking_whatsapp_redirect', args=[self.booking.public_code]) + '?target=technician'
        )
        self.assertEqual(resp_tech.status_code, 302)
        self.assertTrue(resp_tech.url.startswith('https://wa.me/6281355556666?text='))

        detail = self.client.get(reverse('booking_detail', args=[self.booking.public_code]))
        self.assertContains(detail, 'Chat dengan Customer')
        self.assertContains(detail, 'Chat dengan Teknisi')

    def test_dashboards_and_job_detail_show_whatsapp_for_eligible_parties(self):
        self.client.force_login(self.customer)
        cust_dash = self.client.get(reverse('customer_dashboard'))
        self.assertContains(cust_dash, 'Hubungi Teknisi via WhatsApp')

        self.client.force_login(self.tech_user)
        tech_dash = self.client.get(reverse('technician_dashboard'))
        self.assertContains(tech_dash, 'Hubungi Customer via WhatsApp')

        job_resp = self.client.get(reverse('job_detail', args=[self.booking.public_code]))
        self.assertContains(job_resp, 'Hubungi Customer via WhatsApp')

    def test_public_technician_page_does_not_expose_raw_phone(self):
        resp = self.client.get(reverse('technician_detail', args=[self.tech.pk]))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, '6281355556666')
        self.assertNotContains(resp, '081355556666')
