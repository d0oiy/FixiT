from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from marketplace.models import Category, Service


class CustomUserFoundationTests(TestCase):
    def test_roles_are_available(self):
        User = get_user_model()
        self.assertEqual(
            {choice.value for choice in User.Role},
            {'CUSTOMER', 'TECHNICIAN', 'ADMIN'},
        )

    def test_password_is_hashed_and_email_is_unique(self):
        User = get_user_model()
        first = User.objects.create_user(
            username='foundation-user',
            email='foundation@fixit.local',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        self.assertTrue(first.check_password('StrongPass123!'))
        self.assertNotEqual(first.password, 'StrongPass123!')

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    username='foundation-user-two',
                    email='foundation@fixit.local',
                    password='StrongPass123!',
                    role=User.Role.CUSTOMER,
                )


class AuthenticationRoleTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.customer = User.objects.create_user(
            username='customer-role',
            email='customer-role@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        self.technician = User.objects.create_user(
            username='technician-role',
            email='technician-role@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        from accounts.models import TechnicianProfile
        TechnicianProfile.objects.create(
            user=self.technician,
            display_name='Teknisi Role',
            verification_status=TechnicianProfile.Verification.PENDING,
        )
        self.admin = User.objects.create_user(
            username='admin-role',
            email='admin-role@fixit.test',
            password='StrongPass123!',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        category = Category.objects.create(name='Listrik Auth', slug='listrik-auth')
        self.service = Service.objects.create(
            category=category,
            name='Pemasangan Auth',
            slug='pemasangan-auth',
            starting_price='100000',
        )

    def test_customer_registration_sets_server_role(self):
        response = self.client.post(reverse('register_customer'), {
            'username': 'pelanggan-baru',
            'first_name': 'Pelanggan',
            'last_name': 'Baru',
            'email': 'pelanggan-baru@fixit.test',
            'phone': '081234',
            'password1': 'FixItStrong123!',
            'password2': 'FixItStrong123!',
        })
        self.assertRedirects(response, reverse('customer_dashboard'), fetch_redirect_response=False)
        User = get_user_model()
        user = User.objects.get(username='pelanggan-baru')
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertTrue(hasattr(user, 'customer_profile'))

    def test_technician_registration_is_pending_and_has_profile(self):
        response = self.client.post(reverse('register_technician'), {
            'username': 'teknisi-baru',
            'first_name': 'Teknisi',
            'last_name': 'Baru',
            'email': 'teknisi-baru@fixit.test',
            'phone': '082345',
            'display_name': 'Teknisi Baru',
            'address_line': 'Jl. Teknisi 1',
            'city': 'Bandung',
            'postal_code': '40111',
            'bio': 'Ahli perbaikan rumah.',
            'services': [str(self.service.pk)],
            'password1': 'FixItStrong123!',
            'password2': 'FixItStrong123!',
        })
        self.assertRedirects(response, reverse('technician_dashboard'), fetch_redirect_response=False)
        User = get_user_model()
        user = User.objects.get(username='teknisi-baru')
        self.assertEqual(user.role, User.Role.TECHNICIAN)
        self.assertEqual(
            user.technician_profile.verification_status,
            'PENDING',
        )
        self.assertFalse(user.technician_profile.is_available)
        self.assertTrue(user.addresses.exists())
        self.assertTrue(user.technician_profile.offered_services.exists())

    def test_duplicate_email_is_rejected(self):
        response = self.client.post(reverse('register_customer'), {
            'username': 'email-sama',
            'first_name': 'Email',
            'last_name': 'Sama',
            'email': self.customer.email,
            'phone': '081234',
            'password1': 'FixItStrong123!',
            'password2': 'FixItStrong123!',
        })
        self.assertContains(response, 'Email ini sudah digunakan.')

    def test_invalid_password_is_rejected(self):
        response = self.client.post(reverse('register_customer'), {
            'username': 'password-salah',
            'first_name': 'Password',
            'last_name': 'Salah',
            'email': 'password-salah@fixit.test',
            'phone': '081234',
            'password1': '123',
            'password2': '456',
        })
        self.assertContains(response, 'password')

    def test_login_success_redirects_by_role(self):
        response = self.client.post(reverse('login'), {
            'username': self.customer.username,
            'password': 'StrongPass123!',
        })
        self.assertRedirects(response, reverse('customer_dashboard'), fetch_redirect_response=False)

    def test_technician_login_redirects_to_technician_dashboard(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {
            'username': self.technician.username,
            'password': 'StrongPass123!',
        })
        self.assertRedirects(response, reverse('technician_dashboard'), fetch_redirect_response=False)

    def test_admin_login_redirects_to_admin_dashboard(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {
            'username': self.admin.username,
            'password': 'StrongPass123!',
        })
        self.assertRedirects(response, reverse('admin_dashboard'), fetch_redirect_response=False)

    def test_login_failure(self):
        response = self.client.post(reverse('login'), {
            'username': self.customer.username,
            'password': 'PasswordSalah!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'benar')

    def test_logout(self):
        self.client.force_login(self.customer)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('home'), fetch_redirect_response=False)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_anonymous_dashboard_redirects_to_login(self):
        response = self.client.get(reverse('customer_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_customer_cannot_open_technician_dashboard(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse('technician_dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_technician_cannot_open_customer_dashboard(self):
        self.client.force_login(self.technician)
        response = self.client.get(reverse('customer_dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_customer_cannot_open_admin_dashboard(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 403)


class TechnicianPhaseTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.customer = User.objects.create_user(
            username='phase4-customer',
            email='phase4-customer@fixit.test',
            password='StrongPass123!',
            role=User.Role.CUSTOMER,
        )
        self.pending_user = User.objects.create_user(
            username='phase4-pending',
            email='phase4-pending@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        self.verified_user = User.objects.create_user(
            username='phase4-verified',
            email='phase4-verified@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        self.rejected_user = User.objects.create_user(
            username='phase4-rejected',
            email='phase4-rejected@fixit.test',
            password='StrongPass123!',
            role=User.Role.TECHNICIAN,
        )
        self.admin = User.objects.create_user(
            username='phase4-admin',
            email='phase4-admin@fixit.test',
            password='StrongPass123!',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        from accounts.models import TechnicianProfile
        self.pending = TechnicianProfile.objects.create(
            user=self.pending_user,
            display_name='Teknisi Menunggu',
            verification_status=TechnicianProfile.Verification.PENDING,
        )
        self.verified = TechnicianProfile.objects.create(
            user=self.verified_user,
            display_name='Teknisi Terverifikasi',
            verification_status=TechnicianProfile.Verification.VERIFIED,
            is_available=True,
        )
        self.rejected = TechnicianProfile.objects.create(
            user=self.rejected_user,
            display_name='Teknisi Ditolak',
            verification_status=TechnicianProfile.Verification.REJECTED,
            is_available=False,
        )
        category = Category.objects.create(name='Kategori Phase 4', slug='kategori-phase-4')
        self.service = Service.objects.create(
            category=category,
            name='Layanan Phase 4',
            slug='layanan-phase-4',
            is_active=True,
        )

    def test_only_verified_technician_appears_in_public_search(self):
        response = self.client.get(reverse('technician_listing'))
        self.assertContains(response, 'Teknisi Terverifikasi')
        self.assertNotContains(response, 'Teknisi Menunggu')
        self.assertNotContains(response, 'Teknisi Ditolak')

    def test_service_filter_is_applied(self):
        from marketplace.models import TechnicianService
        TechnicianService.objects.create(
            technician=self.verified,
            service=self.service,
            is_active=True,
        )
        response = self.client.get(
            reverse('technician_listing'),
            {'service': self.service.pk},
        )
        self.assertContains(response, 'Teknisi Terverifikasi')

    def test_customer_cannot_open_verification_page(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse('technician_verification'))
        self.assertEqual(response.status_code, 403)

    def test_technician_cannot_verify_self(self):
        self.client.force_login(self.pending_user)
        response = self.client.post(
            reverse('technician_verification_action', args=[self.pending.pk]),
            {'status': 'VERIFIED'},
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_can_verify_technician_and_record_log(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse('technician_verification_action', args=[self.pending.pk]),
            {'status': 'VERIFIED', 'note': 'Dokumen lengkap'},
        )
        self.assertRedirects(response, reverse('technician_verification'), fetch_redirect_response=False)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.verification_status, 'VERIFIED')
        self.assertTrue(self.pending.is_available)
        self.assertTrue(self.pending.verification_logs.exists())

    def test_admin_category_management_is_protected(self):
        self.client.force_login(self.customer)
        response = self.client.get('/admin/marketplace/category/')
        self.assertIn(response.status_code, (302, 403))

    def test_technician_document_is_not_public(self):
        from accounts.models import TechnicianDocument
        document_file = SimpleUploadedFile(
            'document.txt',
            b'private document',
            content_type='text/plain',
        )
        document = TechnicianDocument.objects.create(
            technician=self.pending,
            title='KTP',
            file=document_file,
        )
        response = self.client.get(reverse('technician_document', args=[document.pk]))
        self.assertEqual(response.status_code, 302)
