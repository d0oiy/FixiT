from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator
from django.db import models

from .storage import private_document_storage


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = 'CUSTOMER', 'Pelanggan'
        TECHNICIAN = 'TECHNICIAN', 'Teknisi'
        ADMIN = 'ADMIN', 'Administrator'

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(max_length=20, blank=True)
    whatsapp_number = models.CharField(max_length=20, blank=True)
    whatsapp_consent = models.BooleanField(default=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    def is_customer(self):
        return self.role == self.Role.CUSTOMER

    def is_technician(self):
        return self.role == self.Role.TECHNICIAN

    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser


class CustomerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    date_of_birth = models.DateField(blank=True, null=True)
    preferred_contact = models.CharField(max_length=30, default='WhatsApp')
    is_active_customer = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class TechnicianProfile(models.Model):
    class Verification(models.TextChoices):
        PENDING = 'PENDING', 'Menunggu Verifikasi'
        VERIFIED = 'VERIFIED', 'Terverifikasi'
        REJECTED = 'REJECTED', 'Ditolak'

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='technician_profile')
    display_name = models.CharField(max_length=120)
    bio = models.TextField(blank=True)
    experience_years = models.PositiveSmallIntegerField(default=0)
    city = models.CharField(max_length=100, blank=True)
    service_area = models.CharField(max_length=255, blank=True)
    base_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    verification_status = models.CharField(max_length=20, choices=Verification.choices, default=Verification.PENDING)
    rating_average = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    jobs_completed = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    max_daily_bookings = models.PositiveSmallIntegerField(default=5)
    rejection_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.display_name


class TechnicianDocument(models.Model):
    technician = models.ForeignKey(TechnicianProfile, on_delete=models.CASCADE, related_name='documents')
    title = models.CharField(max_length=120)
    file = models.FileField(
        upload_to='technician_documents/',
        storage=private_document_storage,
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'jpeg', 'png'])],
    )
    is_verified = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)


class TechnicianVerificationLog(models.Model):
    technician = models.ForeignKey(TechnicianProfile, on_delete=models.CASCADE, related_name='verification_logs')
    status = models.CharField(max_length=20, choices=TechnicianProfile.Verification.choices)
    changed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='technician_verification_changes')
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Address(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    label = models.CharField(max_length=50, default='Rumah')
    recipient_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    address_line = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10, blank=True)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
