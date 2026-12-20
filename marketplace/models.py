import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from accounts.storage import (
    private_booking_storage,
    private_job_storage,
    private_payment_storage,
    private_portfolio_storage,
    private_complaint_storage,
)

from accounts.models import Address, TechnicianProfile, User


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'categories'
        indexes = [models.Index(fields=['name'], name='category_name_idx')]

    def __str__(self):
        return self.name


class Service(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='services')
    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    starting_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['name'], name='service_name_idx')]

    def __str__(self):
        return self.name


class TechnicianService(models.Model):
    class PricingType(models.TextChoices):
        FIXED = 'FIXED', 'Harga Tetap'
        STARTING = 'STARTING', 'Mulai dari'
        RANGE = 'RANGE', 'Estimasi Harga'
        INSPECTION = 'INSPECTION', 'Perlu Pemeriksaan'

    technician = models.ForeignKey(TechnicianProfile, on_delete=models.CASCADE, related_name='offered_services')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='technician_links')
    pricing_type = models.CharField(
        max_length=20,
        choices=PricingType.choices,
        default=PricingType.STARTING,
    )
    custom_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price_min = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price_max = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    scope_summary = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    estimated_duration_minutes = models.PositiveIntegerField(default=120)
    additional_fee_note = models.CharField(max_length=255, blank=True)
    requires_inspection = models.BooleanField(default=False)
    warranty_days = models.PositiveIntegerField(default=0)
    warranty_terms = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('technician', 'service')

    def clean(self):
        for field_name in ('custom_price', 'price_min', 'price_max'):
            val = getattr(self, field_name)
            if val is not None and val < 0:
                raise ValidationError({field_name: 'Harga tidak boleh bernilai negatif.'})
        if self.pricing_type == self.PricingType.FIXED:
            if self.custom_price <= 0:
                raise ValidationError({'custom_price': 'Harga tetap harus lebih besar dari 0.'})
            self.requires_inspection = False
            self.price_min = Decimal('0')
            self.price_max = Decimal('0')
        elif self.pricing_type == self.PricingType.STARTING:
            if self.custom_price <= 0:
                raise ValidationError({'custom_price': 'Harga mulai dari harus lebih besar dari 0.'})
            self.price_min = self.custom_price
            self.price_max = Decimal('0')
        elif self.pricing_type == self.PricingType.RANGE:
            if self.price_min <= 0 or self.price_max <= 0:
                raise ValidationError({'price_min': 'Rentang harga minimum dan maksimum harus lebih besar dari 0.'})
            if self.price_min > self.price_max:
                raise ValidationError({'price_min': 'Harga minimum tidak boleh melebihi harga maksimum.'})
            self.custom_price = self.price_min
        elif self.pricing_type == self.PricingType.INSPECTION:
            self.requires_inspection = True
            self.custom_price = Decimal('0')
            self.price_min = Decimal('0')
            self.price_max = Decimal('0')

    def price_summary(self):
        if self.pricing_type == self.PricingType.FIXED:
            return f'Rp {self.custom_price:,.0f}'.replace(',', '.')
        if self.pricing_type == self.PricingType.STARTING:
            return f'Mulai dari Rp {self.custom_price:,.0f}'.replace(',', '.')
        if self.pricing_type == self.PricingType.RANGE:
            min_txt = f'{self.price_min:,.0f}'.replace(',', '.')
            max_txt = f'{self.price_max:,.0f}'.replace(',', '.')
            return f'Rp {min_txt} - Rp {max_txt}'
        return 'Perlu Pemeriksaan'


class TechnicianWorkingHours(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, 'Senin'
        TUESDAY = 1, 'Selasa'
        WEDNESDAY = 2, 'Rabu'
        THURSDAY = 3, 'Kamis'
        FRIDAY = 4, 'Jumat'
        SATURDAY = 5, 'Sabtu'
        SUNDAY = 6, 'Minggu'

    technician = models.ForeignKey(TechnicianProfile, on_delete=models.CASCADE, related_name='working_hours')
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    is_working = models.BooleanField(default=True)
    start_time = models.TimeField(default='08:00')
    end_time = models.TimeField(default='17:00')
    break_start = models.TimeField(blank=True, null=True)
    break_end = models.TimeField(blank=True, null=True)

    class Meta:
        unique_together = ('technician', 'weekday')
        ordering = ('weekday',)

    def clean(self):
        if self.is_working and self.end_time <= self.start_time:
            raise ValidationError('Jam selesai kerja harus setelah jam mulai.')
        if bool(self.break_start) != bool(self.break_end):
            raise ValidationError('Jam mulai dan selesai istirahat harus diisi bersama.')
        if self.break_start and self.break_end:
            if self.break_end <= self.break_start:
                raise ValidationError('Jam selesai istirahat harus setelah jam mulai istirahat.')
            if self.break_start < self.start_time or self.break_end > self.end_time:
                raise ValidationError('Jam istirahat harus berada dalam jam kerja.')


class TechnicianUnavailableDate(models.Model):
    class ReasonType(models.TextChoices):
        HOLIDAY = 'HOLIDAY', 'Hari Libur'
        LEAVE = 'LEAVE', 'Cuti Sementara'
        UNAVAILABLE = 'UNAVAILABLE', 'Tidak Tersedia'

    technician = models.ForeignKey(TechnicianProfile, on_delete=models.CASCADE, related_name='unavailable_dates')
    date = models.DateField()
    reason_type = models.CharField(max_length=20, choices=ReasonType.choices, default=ReasonType.UNAVAILABLE)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('technician', 'date')
        ordering = ('date',)


class TechnicianAvailability(models.Model):
    technician = models.ForeignKey(TechnicianProfile, on_delete=models.CASCADE, related_name='availabilities')
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    is_booked = models.BooleanField(default=False)

    def clean(self):
        if self.end_at <= self.start_at:
            raise ValidationError('Waktu selesai harus setelah waktu mulai.')


class Favorite(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorites')
    technician = models.ForeignKey(TechnicianProfile, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('customer', 'technician')


class TechnicianPortfolio(models.Model):
    technician = models.ForeignKey(
        TechnicianProfile,
        on_delete=models.CASCADE,
        related_name='portfolios',
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    photo = models.ImageField(
        upload_to='',
        storage=private_portfolio_storage,
    )
    completed_at = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-completed_at', '-created_at')


class Booking(models.Model):
    class Status(models.TextChoices):
        REQUESTED = 'REQUESTED', 'Permintaan Masuk'
        WAITING_TECHNICIAN = 'WAITING_TECHNICIAN', 'Menunggu Teknisi'
        ACCEPTED = 'ACCEPTED', 'Diterima'
        TECHNICIAN_ON_THE_WAY = 'TECHNICIAN_ON_THE_WAY', 'Teknisi Dalam Perjalanan'
        ARRIVED = 'ARRIVED', 'Teknisi Tiba'
        INSPECTION = 'INSPECTION', 'Pemeriksaan'
        QUOTATION_SUBMITTED = 'QUOTATION_SUBMITTED', 'Quotation Terkirim'
        CUSTOMER_APPROVED = 'CUSTOMER_APPROVED', 'Disetujui Pelanggan'
        IN_PROGRESS = 'IN_PROGRESS', 'Sedang Dikerjakan'
        COMPLETED = 'COMPLETED', 'Selesai'
        CUSTOMER_CONFIRMED = 'CUSTOMER_CONFIRMED', 'Dikonfirmasi Pelanggan'
        PAYMENT_SETTLEMENT = 'PAYMENT_SETTLEMENT', 'Pembayaran Selesai'
        REVIEWED = 'REVIEWED', 'Sudah Diulas'
        REJECTED = 'REJECTED', 'Ditolak'
        CANCELLED = 'CANCELLED', 'Dibatalkan'
        RESCHEDULED = 'RESCHEDULED', 'Jadwal Diubah'
        DISPUTED = 'DISPUTED', 'Sengketa'
        REFUNDED = 'REFUNDED', 'Dana Dikembalikan'

    public_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    class Urgency(models.TextChoices):
        NORMAL = 'NORMAL', 'Normal'
        URGENT = 'URGENT', 'Urgent'
        EMERGENCY = 'EMERGENCY', 'Darurat'

    customer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='customer_bookings')
    technician = models.ForeignKey(TechnicianProfile, on_delete=models.PROTECT, related_name='bookings')
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name='bookings')
    address = models.ForeignKey(Address, on_delete=models.PROTECT, related_name='bookings')
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.REQUESTED)
    scheduled_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=120)
    urgency = models.CharField(max_length=20, choices=Urgency.choices, default=Urgency.NORMAL)
    description = models.TextField()
    damage_photo = models.ImageField(
        upload_to='',
        storage=private_booking_storage,
        blank=True,
        null=True,
    )
    pricing_type_snapshot = models.CharField(
        max_length=20,
        choices=TechnicianService.PricingType.choices,
        default=TechnicianService.PricingType.INSPECTION,
    )
    price_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price_min_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price_max_snapshot = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    scope_snapshot = models.CharField(max_length=255, blank=True)
    additional_fee_snapshot = models.CharField(max_length=255, blank=True)
    estimated_duration_snapshot = models.PositiveIntegerField(default=120)
    warranty_days_snapshot = models.PositiveIntegerField(default=0)
    warranty_terms_snapshot = models.TextField(blank=True)
    proposed_scheduled_at = models.DateTimeField(blank=True, null=True)
    reschedule_requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='reschedule_requests',
    )
    reschedule_note = models.CharField(max_length=255, blank=True)
    reschedule_status = models.CharField(max_length=20, default='NONE')
    cancelled_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='cancelled_bookings',
    )
    cancellation_reason = models.TextField(blank=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        indexes = [models.Index(fields=['status'], name='booking_status_idx')]

    def __str__(self):
        return str(self.public_code)

    @property
    def short_code(self):
        return f'FX-{str(self.public_code).split("-")[-1][:6].upper()}'

    def price_snapshot_summary(self):
        if self.pricing_type_snapshot == TechnicianService.PricingType.FIXED and self.price_snapshot > 0:
            return f'Rp {self.price_snapshot:,.0f}'.replace(',', '.')
        if self.pricing_type_snapshot == TechnicianService.PricingType.STARTING and self.price_snapshot > 0:
            return f'Mulai dari Rp {self.price_snapshot:,.0f}'.replace(',', '.')
        if self.pricing_type_snapshot == TechnicianService.PricingType.RANGE and self.price_max_snapshot > 0:
            low = f'{self.price_min_snapshot:,.0f}'.replace(',', '.')
            high = f'{self.price_max_snapshot:,.0f}'.replace(',', '.')
            return f'Rp {low} - Rp {high}'
        return 'Perlu Pemeriksaan'

    def whatsapp_eligible(self):
        return self.status not in (
            self.Status.REQUESTED,
            self.Status.WAITING_TECHNICIAN,
            self.Status.REJECTED,
            self.Status.CANCELLED,
            self.Status.REFUNDED,
        )


class BookingStatusLog(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='status_logs')
    status = models.CharField(max_length=30)
    changed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='booking_status_changes')
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class JobUpdate(models.Model):
    class Stage(models.TextChoices):
        STARTED = 'STARTED', 'Dimulai'
        INSPECTION = 'INSPECTION', 'Pemeriksaan'
        PROGRESS = 'PROGRESS', 'Progres'
        COMPLETED = 'COMPLETED', 'Selesai'
        CUSTOMER_CONFIRMED = 'CUSTOMER_CONFIRMED', 'Dikonfirmasi Pelanggan'

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='job_updates')
    technician = models.ForeignKey(TechnicianProfile, on_delete=models.PROTECT, related_name='job_updates')
    stage = models.CharField(max_length=30, choices=Stage.choices)
    description = models.TextField()
    photo = models.ImageField(
        upload_to='',
        storage=private_job_storage,
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)


class Quotation(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draf'
        SUBMITTED = 'SUBMITTED', 'Terkirim'
        APPROVED = 'APPROVED', 'Disetujui'
        REVISION_REQUESTED = 'REVISION_REQUESTED', 'Revisi Diminta'
        REJECTED = 'REJECTED', 'Ditolak'

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='quotations')
    version = models.PositiveIntegerField(default=1)
    description = models.TextField(blank=True)
    technician = models.ForeignKey(TechnicianProfile, on_delete=models.PROTECT, related_name='quotations')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    labor_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    material_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    additional_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    expires_at = models.DateTimeField(blank=True, null=True)
    notes = models.TextField(blank=True)
    revision_note = models.TextField(blank=True)
    submitted_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('booking', 'version')

    @property
    def total(self):
        return (
            self.labor_fee
            + self.material_fee
            + self.additional_fee
            + sum((item.subtotal for item in self.items.all()), Decimal('0'))
        )


class QuotationItem(models.Model):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=150)
    description = models.CharField(max_length=255, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def subtotal(self):
        return self.quantity * self.unit_price


class PaymentAccount(models.Model):
    bank_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    account_name = models.CharField(max_length=120)
    instructions = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'rekening pembayaran'
        verbose_name_plural = 'rekening pembayaran'

    def __str__(self):
        return f'{self.bank_name} - {self.account_number}'


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Menunggu'
        PROOF_SUBMITTED = 'PROOF_SUBMITTED', 'Bukti Dikirim'
        VERIFIED = 'VERIFIED', 'Terverifikasi'
        REJECTED = 'REJECTED', 'Ditolak'
        REFUND_REQUESTED = 'REFUND_REQUESTED', 'Pengembalian Diminta'
        REFUNDED = 'REFUNDED', 'Dana Dikembalikan'

    class Method(models.TextChoices):
        MANUAL = 'MANUAL', 'Transfer Manual'
        CASH = 'CASH', 'Tunai'

    booking = models.OneToOneField(Booking, on_delete=models.PROTECT, related_name='payment')
    customer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='payments', null=True, blank=True)
    transaction_code = models.CharField(max_length=32, unique=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    quotation_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    service_fee_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('15.00'))
    commission_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    technician_net_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    method = models.CharField(max_length=20, choices=Method.choices, default=Method.MANUAL)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    proof = models.ImageField(
        upload_to='',
        storage=private_payment_storage,
        blank=True,
        null=True,
    )
    submitted_at = models.DateTimeField(blank=True, null=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    verified_at = models.DateTimeField(blank=True, null=True)
    verified_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='verified_payments',
        blank=True,
        null=True,
    )
    rejection_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class PaymentVerificationLog(models.Model):
    class Action(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Dikirim'
        VERIFIED = 'VERIFIED', 'Diverifikasi'
        REJECTED = 'REJECTED', 'Ditolak'

    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='verification_logs')
    action = models.CharField(max_length=20, choices=Action.choices)
    actor = models.ForeignKey(User, on_delete=models.PROTECT, related_name='payment_verification_actions')
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Commission(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.PROTECT, related_name='commission')
    rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('15.00'))
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    net_earnings = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)


class TechnicianPayout(models.Model):
    class Status(models.TextChoices):
        REQUESTED = 'REQUESTED', 'Diminta'
        APPROVED = 'APPROVED', 'Disetujui'
        PAID = 'PAID', 'Sudah Dibayar'
        REJECTED = 'REJECTED', 'Ditolak'

    technician = models.ForeignKey(TechnicianProfile, on_delete=models.PROTECT, related_name='payouts')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
    bank_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    account_name = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)


class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='review')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    technician = models.ForeignKey(TechnicianProfile, on_delete=models.CASCADE, related_name='reviews')
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    is_hidden = models.BooleanField(default=False)
    moderation_note = models.TextField(blank=True)
    moderated_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='moderated_reviews',
        blank=True,
        null=True,
    )
    moderated_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['is_hidden', 'created_at'], name='review_visible_idx')]


class ReviewModerationLog(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='moderation_logs')
    actor = models.ForeignKey(User, on_delete=models.PROTECT, related_name='review_moderation_actions')
    action = models.CharField(max_length=20)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Conversation(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='conversation')
    participants = models.ManyToManyField(User, related_name='conversations')
    created_at = models.DateTimeField(auto_now_add=True)


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.PROTECT, related_name='sent_messages')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=150)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class Complaint(models.Model):
    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Terbuka'
        UNDER_REVIEW = 'UNDER_REVIEW', 'Sedang Ditinjau'
        RESOLVED = 'RESOLVED', 'Selesai'
        REJECTED = 'REJECTED', 'Ditolak'
        CLOSED = 'CLOSED', 'Ditutup'

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='complaints')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='complaints')
    subject = models.CharField(max_length=150)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    resolution = models.TextField(blank=True)
    admin_decision = models.TextField(blank=True)
    decided_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='complaint_decisions',
        blank=True,
        null=True,
    )
    technician_response = models.TextField(blank=True)
    is_warranty_claim = models.BooleanField(default=False)
    warranty = models.ForeignKey(
        'Warranty',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='complaints',
    )
    resolved_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ComplaintStatusLog(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='status_logs')
    status = models.CharField(max_length=20)
    actor = models.ForeignKey(User, on_delete=models.PROTECT, related_name='complaint_status_actions')
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ComplaintEvidence(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='evidence')
    uploaded_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='complaint_evidence')
    file = models.ImageField(
        upload_to='',
        storage=private_complaint_storage,
    )
    created_at = models.DateTimeField(auto_now_add=True)


class Warranty(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='warranty')
    days = models.PositiveIntegerField(default=30)
    starts_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    terms = models.TextField(blank=True)


class WarrantyClaim(models.Model):
    warranty = models.ForeignKey(Warranty, on_delete=models.CASCADE, related_name='claims')
    description = models.TextField()
    evidence_photo = models.ImageField(upload_to='warranty_claims/', blank=True, null=True)
    status = models.CharField(max_length=20, default='OPEN')
    created_at = models.DateTimeField(auto_now_add=True)


class HomeAsset(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='home_assets')
    name = models.CharField(max_length=150)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='home_assets')
    brand = models.CharField(max_length=100, blank=True)
    model = models.CharField(max_length=100, blank=True)
    purchase_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class AssetMaintenance(models.Model):
    asset = models.ForeignKey(HomeAsset, on_delete=models.CASCADE, related_name='maintenances')
    booking = models.ForeignKey(Booking, on_delete=models.SET_NULL, blank=True, null=True, related_name='asset_maintenances')
    scheduled_at = models.DateTimeField()
    notes = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)


class Voucher(models.Model):
    code = models.CharField(max_length=30, unique=True)
    discount_percent = models.PositiveSmallIntegerField(validators=[MaxValueValidator(100)])
    max_discount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    valid_until = models.DateTimeField()
    is_active = models.BooleanField(default=True)


class VoucherRedemption(models.Model):
    voucher = models.ForeignKey(Voucher, on_delete=models.PROTECT, related_name='redemptions')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='voucher_redemptions')
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='voucher_redemptions')
    redeemed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('voucher', 'booking')


class AuditLog(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name='audit_logs')
    action = models.CharField(max_length=100)
    object_type = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
