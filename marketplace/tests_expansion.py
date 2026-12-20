from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Address, CustomerProfile, TechnicianProfile
from accounts.validators import build_whatsapp_url, normalize_indonesian_phone
from marketplace.models import (
    Booking,
    Category,
    Complaint,
    Favorite,
    Notification,
    Service,
    TechnicianService,
    TechnicianUnavailableDate,
    TechnicianWorkingHours,
    Warranty,
)
from marketplace.services import transition_booking


User = get_user_model()


class FeatureExpansionTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='exp-customer',
            email='exp-customer@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
            phone='081234567890',
            whatsapp_number='6281234567890',
        )
        CustomerProfile.objects.create(user=self.customer)
        self.other_customer = User.objects.create_user(
            username='exp-other-customer',
            email='exp-other@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
            phone='081299998888',
            whatsapp_number='6281299998888',
        )
        self.tech_user = User.objects.create_user(
            username='exp-tech',
            email='exp-tech@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
            phone='081355556666',
            whatsapp_number='6281355556666',
        )
        self.other_tech_user = User.objects.create_user(
            username='exp-other-tech',
            email='exp-other-tech@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
            phone='081377778888',
            whatsapp_number='6281377778888',
        )
        self.tech = TechnicianProfile.objects.create(
            user=self.tech_user,
            display_name='Teknisi Ekspansi',
            city='Bandung',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
            max_daily_bookings=2,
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
            recipient_name='Pelanggan Ekspansi',
            phone='081234567890',
            address_line='Jl. Merdeka 10',
            city='Bandung',
        )
        self.category = Category.objects.create(name='AC Ekspansi', slug='ac-ekspansi')
        self.service = Service.objects.create(
            category=self.category,
            name='Cuci AC Split',
            slug='cuci-ac-split',
            starting_price=Decimal('75000.00'),
            is_active=True,
        )
        self.tech_service = TechnicianService.objects.create(
            technician=self.tech,
            service=self.service,
            pricing_type=TechnicianService.PricingType.FIXED,
            custom_price=Decimal('85000.00'),
            scope_summary='Cuci indoor, outdoor, dan cek tekanan freon',
            estimated_duration_minutes=90,
            warranty_days=14,
            warranty_terms='Garansi kebocoran air 14 hari.',
            is_active=True,
        )

    def _future_dt(self, days=2, hour=10, minute=0):
        base = timezone.localtime(timezone.now() + timedelta(days=days))
        return base.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # --- PRICING TESTS ---
    def test_technician_can_create_and_edit_pricing(self):
        self.client.force_login(self.tech_user)
        new_service = Service.objects.create(
            category=self.category,
            name='Isi Freon AC',
            slug='isi-freon-ac',
            starting_price=Decimal('150000.00'),
            is_active=True,
        )
        response = self.client.post(reverse('technician_pricing_list'), {
            'service': new_service.pk,
            'pricing_type': 'RANGE',
            'custom_price': '0',
            'price_min': '150000',
            'price_max': '250000',
            'scope_summary': 'Pengisian freon R32',
            'description': 'Termasuk pengecekan kebocoran',
            'estimated_duration_minutes': '60',
            'additional_fee_note': 'Biaya las pipa bila ada kebocoran',
            'warranty_days': '30',
            'warranty_terms': 'Garansi 30 hari',
            'is_active': 'on',
        })
        self.assertRedirects(response, reverse('technician_pricing_list'))
        ts = TechnicianService.objects.get(technician=self.tech, service=new_service)
        self.assertEqual(ts.pricing_type, 'RANGE')
        self.assertEqual(ts.price_min, Decimal('150000.00'))
        self.assertEqual(ts.price_max, Decimal('250000.00'))

    def test_technician_cannot_edit_other_technician_pricing(self):
        self.client.force_login(self.other_tech_user)
        response = self.client.get(reverse('technician_pricing_edit', args=[self.tech_service.pk]))
        self.assertEqual(response.status_code, 404)

    def test_invalid_prices_are_rejected(self):
        self.client.force_login(self.tech_user)
        response = self.client.post(reverse('technician_pricing_edit', args=[self.tech_service.pk]), {
            'service': self.service.pk,
            'pricing_type': 'RANGE',
            'custom_price': '0',
            'price_min': '300000',
            'price_max': '100000',
            'estimated_duration_minutes': '60',
            'warranty_days': '0',
        })
        self.assertEqual(response.status_code, 200)
        self.tech_service.refresh_from_db()
        self.assertEqual(self.tech_service.pricing_type, 'FIXED')

    def test_fixed_price_snapshot_immutable_after_catalog_change(self):
        self.client.force_login(self.customer)
        scheduled = self._future_dt(days=3, hour=10)
        response = self.client.post(reverse('create_booking'), {
            'technician': self.tech.pk,
            'service': self.service.pk,
            'address': self.address.pk,
            'scheduled_at': scheduled.strftime('%Y-%m-%dT%H:%M'),
            'duration_minutes': 90,
            'urgency': 'NORMAL',
            'description': 'AC kurang dingin',
        })
        self.assertEqual(response.status_code, 302)
        booking = Booking.objects.get(customer=self.customer, service=self.service)
        self.assertEqual(booking.pricing_type_snapshot, 'FIXED')
        self.assertEqual(booking.price_snapshot, Decimal('85000.00'))

        # Change catalog price later; existing booking snapshot must remain 85000
        self.tech_service.custom_price = Decimal('120000.00')
        self.tech_service.save()
        booking.refresh_from_db()
        self.assertEqual(booking.price_snapshot, Decimal('85000.00'))

    def test_estimated_price_cannot_skip_quotation_approval(self):
        self.tech_service.pricing_type = TechnicianService.PricingType.RANGE
        self.tech_service.price_min = Decimal('100000.00')
        self.tech_service.price_max = Decimal('200000.00')
        self.tech_service.save()

        booking = Booking.objects.create(
            customer=self.customer,
            technician=self.tech,
            service=self.service,
            address=self.address,
            status=Booking.Status.ARRIVED,
            scheduled_at=self._future_dt(days=3, hour=11),
            description='Cek estimasi',
            pricing_type_snapshot='RANGE',
            price_min_snapshot=Decimal('100000.00'),
            price_max_snapshot=Decimal('200000.00'),
        )
        with self.assertRaises(ValueError):
            transition_booking(booking, self.tech_user, 'IN_PROGRESS')

    def test_fixed_price_booking_auto_creates_approved_quotation_on_accept(self):
        booking = Booking.objects.create(
            customer=self.customer,
            technician=self.tech,
            service=self.service,
            address=self.address,
            status=Booking.Status.REQUESTED,
            scheduled_at=self._future_dt(days=3, hour=12),
            description='Cuci AC tetap',
            pricing_type_snapshot='FIXED',
            price_snapshot=Decimal('85000.00'),
        )
        transition_booking(booking, self.tech_user, 'ACCEPTED')
        self.assertTrue(booking.quotations.filter(status='APPROVED', labor_fee=Decimal('85000.00')).exists())
        transition_booking(booking, self.tech_user, 'TECHNICIAN_ON_THE_WAY')
        transition_booking(booking, self.tech_user, 'ARRIVED')
        transition_booking(booking, self.tech_user, 'IN_PROGRESS')
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.IN_PROGRESS)

    # --- WHATSAPP TESTS ---
    def test_phone_normalization_and_invalid_rejection(self):
        self.assertEqual(normalize_indonesian_phone('0812-3456-7890'), '6281234567890')
        self.assertEqual(normalize_indonesian_phone('+62 812 3456 7890'), '6281234567890')
        with self.assertRaises(ValidationError):
            normalize_indonesian_phone('12345')
        with self.assertRaises(ValidationError):
            normalize_indonesian_phone('not-a-number')
        url = build_whatsapp_url('081234567890', 'Halo FixIt')
        self.assertTrue(url.startswith('https://wa.me/6281234567890?text='))

    def test_whatsapp_authorization_and_status_gating(self):
        booking = Booking.objects.create(
            customer=self.customer,
            technician=self.tech,
            service=self.service,
            address=self.address,
            status=Booking.Status.REQUESTED,
            scheduled_at=self._future_dt(days=3, hour=14),
            description='Uji WA',
        )
        # REQUESTED booking should not redirect to wa.me
        self.client.force_login(self.customer)
        resp_req = self.client.get(reverse('booking_whatsapp_redirect', args=[booking.public_code]))
        self.assertEqual(resp_req.status_code, 302)
        self.assertNotIn('wa.me', resp_req.url)

        # ACCEPTED booking allows customer and technician
        booking.status = Booking.Status.ACCEPTED
        booking.save(update_fields=['status'])
        resp_cust = self.client.get(reverse('booking_whatsapp_redirect', args=[booking.public_code]))
        self.assertEqual(resp_cust.status_code, 302)
        self.assertIn('https://wa.me/6281355556666', resp_cust.url)

        self.client.force_login(self.tech_user)
        resp_tech = self.client.get(reverse('booking_whatsapp_redirect', args=[booking.public_code]))
        self.assertEqual(resp_tech.status_code, 302)
        self.assertIn('https://wa.me/6281234567890', resp_tech.url)

        # Unrelated customer or technician gets 404
        self.client.force_login(self.other_customer)
        self.assertEqual(self.client.get(reverse('booking_whatsapp_redirect', args=[booking.public_code])).status_code, 404)
        self.client.force_login(self.other_tech_user)
        self.assertEqual(self.client.get(reverse('booking_whatsapp_redirect', args=[booking.public_code])).status_code, 404)

        # Cancelled booking blocks WhatsApp
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=['status'])
        self.client.force_login(self.customer)
        resp_cancel = self.client.get(reverse('booking_whatsapp_redirect', args=[booking.public_code]))
        self.assertNotIn('wa.me', resp_cancel.url)

    # --- AVAILABILITY TESTS ---
    def test_booking_outside_working_hours_and_unavailable_dates_rejected(self):
        target_dt = self._future_dt(days=4, hour=10)
        TechnicianWorkingHours.objects.create(
            technician=self.tech,
            weekday=target_dt.weekday(),
            is_working=True,
            start_time=time(8, 0),
            end_time=time(17, 0),
            break_start=time(12, 0),
            break_end=time(13, 0),
        )
        self.client.force_login(self.customer)

        # Outside working hours (19:00)
        late_dt = target_dt.replace(hour=19)
        resp_late = self.client.post(reverse('create_booking'), {
            'technician': self.tech.pk,
            'service': self.service.pk,
            'address': self.address.pk,
            'scheduled_at': late_dt.strftime('%Y-%m-%dT%H:%M'),
            'duration_minutes': 60,
            'urgency': 'NORMAL',
            'description': 'Malam hari',
        })
        self.assertEqual(resp_late.status_code, 200)
        self.assertFalse(Booking.objects.filter(customer=self.customer, scheduled_at=late_dt).exists())

        # During break (12:15)
        break_dt = target_dt.replace(hour=12, minute=15)
        resp_break = self.client.post(reverse('create_booking'), {
            'technician': self.tech.pk,
            'service': self.service.pk,
            'address': self.address.pk,
            'scheduled_at': break_dt.strftime('%Y-%m-%dT%H:%M'),
            'duration_minutes': 60,
            'urgency': 'NORMAL',
            'description': 'Jam istirahat',
        })
        self.assertEqual(resp_break.status_code, 200)
        self.assertFalse(Booking.objects.filter(customer=self.customer).exists())

        # Unavailable date
        TechnicianUnavailableDate.objects.create(
            technician=self.tech,
            date=target_dt.date(),
            reason_type='HOLIDAY',
            note='Libur',
        )
        resp_hol = self.client.post(reverse('create_booking'), {
            'technician': self.tech.pk,
            'service': self.service.pk,
            'address': self.address.pk,
            'scheduled_at': target_dt.strftime('%Y-%m-%dT%H:%M'),
            'duration_minutes': 60,
            'urgency': 'NORMAL',
            'description': 'Hari libur',
        })
        self.assertEqual(resp_hol.status_code, 200)
        self.assertFalse(Booking.objects.filter(customer=self.customer).exists())

    # --- RESCHEDULE & CANCELLATION TESTS ---
    def test_mutual_reschedule_and_cancellation_history(self):
        booking = Booking.objects.create(
            customer=self.customer,
            technician=self.tech,
            service=self.service,
            address=self.address,
            status=Booking.Status.ACCEPTED,
            scheduled_at=self._future_dt(days=3, hour=10),
            description='Jadwal awal',
        )
        new_dt = self._future_dt(days=5, hour=14)
        self.client.force_login(self.tech_user)
        self.client.post(reverse('reschedule_propose', args=[booking.public_code]), {
            'scheduled_at': new_dt.strftime('%Y-%m-%dT%H:%M'),
            'note': 'Geser ke siang',
        })
        booking.refresh_from_db()
        self.assertEqual(booking.reschedule_status, 'PENDING')

        # Proposer cannot accept their own proposal
        self.client.post(reverse('reschedule_respond', args=[booking.public_code]), {'decision': 'accept'})
        booking.refresh_from_db()
        self.assertEqual(booking.reschedule_status, 'PENDING')

        # Customer accepts proposal
        self.client.force_login(self.customer)
        self.client.post(reverse('reschedule_respond', args=[booking.public_code]), {'decision': 'accept'})
        booking.refresh_from_db()
        self.assertEqual(booking.reschedule_status, 'ACCEPTED')
        self.assertEqual(booking.status, Booking.Status.RESCHEDULED)

        # Cancellation records actor & reason
        self.client.post(reverse('change_booking_status', args=[booking.public_code]), {
            'status': 'CANCELLED',
            'note': 'Berhalangan hadir',
        })
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.CANCELLED)
        self.assertEqual(booking.cancelled_by, self.customer)
        self.assertEqual(booking.cancellation_reason, 'Berhalangan hadir')
        self.assertIsNotNone(booking.cancelled_at)

    # --- FAVORITES, COMPARISON, REBOOK, WARRANTY ---
    def test_favorites_uniqueness_and_comparison_and_rebook(self):
        self.client.force_login(self.customer)
        self.client.get(reverse('toggle_favorite', args=[self.tech.pk]))
        self.assertEqual(Favorite.objects.filter(customer=self.customer, technician=self.tech).count(), 1)
        # Toggling again removes instead of duplicating
        self.client.get(reverse('toggle_favorite', args=[self.tech.pk]))
        self.assertEqual(Favorite.objects.filter(customer=self.customer, technician=self.tech).count(), 0)

        compare_resp = self.client.get(reverse('technician_compare'), {'service': self.service.pk})
        self.assertEqual(compare_resp.status_code, 200)
        self.assertContains(compare_resp, self.tech.display_name)

        booking = Booking.objects.create(
            customer=self.customer,
            technician=self.tech,
            service=self.service,
            address=self.address,
            status=Booking.Status.COMPLETED,
            scheduled_at=self._future_dt(days=2, hour=9),
            description='Selesai',
        )
        rebook_resp = self.client.get(reverse('rebook_booking', args=[booking.public_code]))
        self.assertEqual(rebook_resp.status_code, 302)
        self.assertIn(f'service={self.service.pk}', rebook_resp.url)

    def test_warranty_creation_and_expired_claim_rejection(self):
        booking = Booking.objects.create(
            customer=self.customer,
            technician=self.tech,
            service=self.service,
            address=self.address,
            status=Booking.Status.IN_PROGRESS,
            scheduled_at=self._future_dt(days=2, hour=9),
            description='Pekerjaan bergaransi',
            warranty_days_snapshot=14,
            warranty_terms_snapshot='Garansi 14 hari',
        )
        transition_booking(booking, self.tech_user, 'COMPLETED')
        self.assertTrue(hasattr(booking, 'warranty'))
        self.assertEqual(booking.warranty.days, 14)

        # Active warranty claim succeeds
        self.client.force_login(self.customer)
        resp_ok = self.client.post(reverse('complaint_create', args=[booking.public_code]), {
            'subject': 'Masih menetes',
            'description': 'Air menetes lagi setelah 2 hari',
            'is_warranty_claim': 'on',
        })
        self.assertEqual(resp_ok.status_code, 302)
        self.assertTrue(Complaint.objects.filter(booking=booking, is_warranty_claim=True).exists())

        # Expired warranty claim is rejected
        booking.warranty.expires_at = timezone.now() - timedelta(days=1)
        booking.warranty.save(update_fields=['expires_at'])
        resp_exp = self.client.post(reverse('complaint_create', args=[booking.public_code]), {
            'subject': 'Klaim kadaluarsa',
            'description': 'Sudah lewat masa garansi',
            'is_warranty_claim': 'on',
        })
        self.assertEqual(resp_exp.status_code, 200)
        self.assertFalse(Complaint.objects.filter(booking=booking, subject='Klaim kadaluarsa').exists())
