import os
from datetime import timedelta

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils import timezone
from PIL import Image

from decimal import Decimal
from .models import (
    Booking, Complaint, Payment, Quotation, QuotationItem,
    Review, Service, TechnicianPortfolio, JobUpdate, ComplaintEvidence,
    TechnicianService, TechnicianUnavailableDate, TechnicianWorkingHours,
)
from .services import validate_technician_schedule


class CategoryAdminForm(forms.ModelForm):
    class Meta:
        from .models import Category
        model = Category
        fields = '__all__'


class ServiceAdminForm(forms.ModelForm):
    class Meta:
        from .models import Service
        model = Service
        fields = '__all__'


class TechnicianPortfolioForm(forms.ModelForm):
    class Meta:
        model = TechnicianPortfolio
        fields = ('title', 'description', 'photo', 'completed_at')
        widgets = {'completed_at': forms.DateInput(attrs={'type': 'date'})}

    def clean_photo(self):
        photo = self.cleaned_data['photo']
        if not photo:
            return photo
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
        extension = os.path.splitext(photo.name)[1].lower()
        if extension not in allowed_extensions:
            raise ValidationError('Foto harus berformat JPG, JPEG, PNG, atau WebP.')
        if photo.size > 5 * 1024 * 1024:
            raise ValidationError('Ukuran foto maksimal 5 MB.')
        try:
            photo.seek(0)
            with Image.open(photo) as image:
                image.verify()
        except Exception as exc:
            raise ValidationError('Isi foto portofolio bukan gambar yang valid.') from exc
        finally:
            photo.seek(0)
        return photo


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = (
            'technician', 'service', 'address', 'scheduled_at',
            'duration_minutes', 'urgency', 'description', 'damage_photo',
        )
        widgets = {
            'scheduled_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user is not None:
            self.fields['address'].queryset = user.addresses.all()
        self.fields['technician'].queryset = self.fields['technician'].queryset.filter(
            verification_status='VERIFIED',
            is_available=True,
        )

    def clean_scheduled_at(self):
        scheduled_at = self.cleaned_data['scheduled_at']
        if timezone.is_naive(scheduled_at):
            scheduled_at = timezone.make_aware(scheduled_at, timezone.get_current_timezone())
        if scheduled_at < timezone.now() + timedelta(minutes=30):
            raise ValidationError('Jadwal harus minimal 30 menit dari waktu sekarang.')
        return scheduled_at

    def clean_duration_minutes(self):
        duration = self.cleaned_data['duration_minutes']
        if duration < 30 or duration > 1440:
            raise ValidationError('Durasi harus antara 30 menit dan 24 jam.')
        return duration

    def clean_damage_photo(self):
        photo = self.cleaned_data.get('damage_photo')
        if not photo:
            return photo
        allowed = {'.jpg', '.jpeg', '.png', '.webp'}
        extension = os.path.splitext(photo.name)[1].lower()
        if extension not in allowed:
            raise ValidationError('Foto pendukung harus JPG, JPEG, PNG, atau WebP.')
        if photo.size > 5 * 1024 * 1024:
            raise ValidationError('Ukuran foto pendukung maksimal 5 MB.')
        try:
            photo.seek(0)
            with Image.open(photo) as image:
                image.verify()
        except Exception as exc:
            raise ValidationError('Isi foto pendukung bukan gambar yang valid.') from exc
        finally:
            photo.seek(0)
        return photo

    def clean(self):
        cleaned = super().clean()
        technician = cleaned.get('technician')
        service = cleaned.get('service')
        address = cleaned.get('address')
        scheduled_at = cleaned.get('scheduled_at')
        if technician and technician.verification_status != technician.Verification.VERIFIED:
            self.add_error('technician', 'Teknisi belum terverifikasi.')
        if technician and not technician.is_available:
            self.add_error('technician', 'Teknisi tidak sedang tersedia.')
        if service and not service.is_active:
            self.add_error('service', 'Layanan tidak aktif.')
        if technician and service:
            if not technician.offered_services.filter(
                service=service,
                is_active=True,
                service__is_active=True,
            ).exists():
                self.add_error('service', 'Teknisi tidak menawarkan layanan ini.')
        if address and hasattr(self, 'user') and address.user_id != self.user.id:
            self.add_error('address', 'Alamat bukan milik Anda.')
        if technician and scheduled_at:
            duration = cleaned.get('duration_minutes') or 120
            schedule_error = validate_technician_schedule(
                technician,
                scheduled_at,
                duration,
            )
            if schedule_error:
                self.add_error('scheduled_at', schedule_error)
        return cleaned


class QuotationForm(forms.ModelForm):
    class Meta:
        model = Quotation
        fields = (
            'description', 'labor_fee', 'material_fee',
            'additional_fee', 'expires_at', 'notes',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'notes': forms.Textarea(attrs={'rows': 3}),
            'expires_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def clean(self):
        cleaned = super().clean()
        expires_at = cleaned.get('expires_at')
        if expires_at:
            if timezone.is_naive(expires_at):
                expires_at = timezone.make_aware(expires_at, timezone.get_current_timezone())
            if expires_at <= timezone.now():
                self.add_error('expires_at', 'Masa berlaku harus di masa depan.')
            cleaned['expires_at'] = expires_at
        for name in ('labor_fee', 'material_fee', 'additional_fee'):
            value = cleaned.get(name)
            if value is not None and value < 0:
                self.add_error(name, 'Biaya tidak boleh negatif.')
        return cleaned


class QuotationItemForm(forms.ModelForm):
    class Meta:
        model = QuotationItem
        fields = ('name', 'description', 'quantity', 'unit_price')


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ('rating', 'comment')
        widgets = {'comment': forms.Textarea(attrs={'rows': 3})}

    def clean_rating(self):
        rating = self.cleaned_data['rating']
        if rating not in range(1, 6):
            raise ValidationError('Rating harus bernilai 1 sampai 5.')
        return rating


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ('method', 'proof')

    def clean_proof(self):
        proof = self.cleaned_data.get('proof')
        if not proof:
            raise ValidationError('Bukti pembayaran wajib diunggah.')
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
        extension = os.path.splitext(proof.name)[1].lower()
        if extension not in allowed_extensions:
            raise ValidationError('Bukti harus berformat JPG, JPEG, PNG, atau WebP.')
        if proof.size > 5 * 1024 * 1024:
            raise ValidationError('Ukuran bukti maksimal 5 MB.')
        try:
            proof.seek(0)
            with Image.open(proof) as image:
                image.verify()
        except Exception as exc:
            raise ValidationError('Isi bukti pembayaran bukan gambar yang valid.') from exc
        finally:
            proof.seek(0)
        return proof


class JobUpdateForm(forms.ModelForm):
    stage = forms.ChoiceField(
        choices=(
            (JobUpdate.Stage.STARTED, 'Dimulai'),
            (JobUpdate.Stage.INSPECTION, 'Pemeriksaan'),
            (JobUpdate.Stage.PROGRESS, 'Progres'),
        ),
    )
    class Meta:
        model = JobUpdate
        fields = ('stage', 'description', 'photo')
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        if not photo:
            return photo
        allowed = {'.jpg', '.jpeg', '.png', '.webp'}
        extension = os.path.splitext(photo.name)[1].lower()
        if extension not in allowed:
            raise ValidationError('Foto dokumentasi harus JPG, JPEG, PNG, atau WebP.')
        if photo.size > 5 * 1024 * 1024:
            raise ValidationError('Ukuran foto dokumentasi maksimal 5 MB.')
        try:
            photo.seek(0)
            with Image.open(photo) as image:
                image.verify()
        except Exception as exc:
            raise ValidationError('Isi foto dokumentasi tidak valid.') from exc
        finally:
            photo.seek(0)
        return photo


class PaymentVerificationForm(forms.Form):
    action = forms.ChoiceField(choices=(('verify', 'Verifikasi'), ('reject', 'Tolak')))
    note = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))


class ComplaintForm(forms.ModelForm):
    is_warranty_claim = forms.BooleanField(
        required=False,
        label='Ajukan sebagai klaim garansi layanan',
    )

    class Meta:
        model = Complaint
        fields = ('subject', 'description', 'is_warranty_claim')


class ComplaintEvidenceForm(forms.Form):
    evidence = forms.ImageField(required=False)

    def clean_evidence(self):
        evidence = self.cleaned_data.get('evidence')
        if not evidence:
            return evidence
        allowed = {'.jpg', '.jpeg', '.png', '.webp'}
        extension = os.path.splitext(evidence.name)[1].lower()
        if extension not in allowed:
            raise ValidationError('Bukti keluhan harus JPG, JPEG, PNG, atau WebP.')
        if evidence.size > 5 * 1024 * 1024:
            raise ValidationError('Ukuran bukti keluhan maksimal 5 MB.')
        try:
            evidence.seek(0)
            with Image.open(evidence) as image:
                image.verify()
        except Exception as exc:
            raise ValidationError('Isi bukti keluhan bukan gambar yang valid.') from exc
        finally:
            evidence.seek(0)
        return evidence


class TechnicianComplaintResponseForm(forms.Form):
    response = forms.CharField(
        label='Tanggapan teknisi',
        widget=forms.Textarea(attrs={'rows': 4}),
    )


class ComplaintDecisionForm(forms.Form):
    status = forms.ChoiceField(choices=(
        ('UNDER_REVIEW', 'Sedang Ditinjau'),
        ('RESOLVED', 'Selesaikan'),
        ('REJECTED', 'Tolak'),
        ('CLOSED', 'Tutup'),
    ))
    decision = forms.CharField(
        label='Keputusan atau catatan',
        widget=forms.Textarea(attrs={'rows': 4}),
    )


class TechnicianServiceForm(forms.ModelForm):
    service = forms.ModelChoiceField(
        queryset=Service.objects.filter(is_active=True).select_related('category'),
        label='Layanan',
    )

    class Meta:
        model = TechnicianService
        fields = (
            'service', 'pricing_type', 'custom_price', 'price_min', 'price_max',
            'scope_summary', 'description', 'estimated_duration_minutes',
            'additional_fee_note', 'requires_inspection', 'warranty_days',
            'warranty_terms', 'is_active',
        )
        labels = {
            'pricing_type': 'Model Harga',
            'custom_price': 'Harga / Harga Mulai (Rp)',
            'price_min': 'Estimasi Minimum (Rp)',
            'price_max': 'Estimasi Maksimum (Rp)',
            'scope_summary': 'Cakupan Pekerjaan Termasuk',
            'description': 'Deskripsi Layanan',
            'estimated_duration_minutes': 'Estimasi Durasi (menit)',
            'additional_fee_note': 'Catatan Biaya Tambahan (opsional)',
            'requires_inspection': 'Perlu Pemeriksaan Lapangan',
            'warranty_days': 'Masa Garansi (hari, 0 = tanpa garansi)',
            'warranty_terms': 'Ketentuan Garansi (opsional)',
            'is_active': 'Aktifkan layanan ini',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'warranty_terms': forms.Textarea(attrs={'rows': 2}),
        }

    def clean_estimated_duration_minutes(self):
        duration = self.cleaned_data.get('estimated_duration_minutes') or 0
        if duration < 30 or duration > 1440:
            raise ValidationError('Estimasi durasi harus antara 30 hingga 1440 menit.')
        return duration

    def clean(self):
        cleaned = super().clean()
        pricing_type = cleaned.get('pricing_type')
        custom_price = cleaned.get('custom_price') or Decimal('0')
        price_min = cleaned.get('price_min') or Decimal('0')
        price_max = cleaned.get('price_max') or Decimal('0')

        for name, val in (('custom_price', custom_price), ('price_min', price_min), ('price_max', price_max)):
            if val < 0:
                self.add_error(name, 'Harga tidak boleh bernilai negatif.')

        if pricing_type == TechnicianService.PricingType.FIXED:
            if custom_price <= 0:
                self.add_error('custom_price', 'Harga tetap harus lebih besar dari Rp 0.')
            cleaned['requires_inspection'] = False
            cleaned['price_min'] = Decimal('0')
            cleaned['price_max'] = Decimal('0')
        elif pricing_type == TechnicianService.PricingType.STARTING:
            if custom_price <= 0:
                self.add_error('custom_price', 'Harga mulai dari harus lebih besar dari Rp 0.')
            cleaned['price_min'] = custom_price
            cleaned['price_max'] = Decimal('0')
        elif pricing_type == TechnicianService.PricingType.RANGE:
            if price_min <= 0 or price_max <= 0:
                self.add_error('price_min', 'Rentang harga minimum dan maksimum harus lebih besar dari Rp 0.')
            elif price_min > price_max:
                self.add_error('price_min', 'Harga minimum tidak boleh lebih besar dari harga maksimum.')
            cleaned['custom_price'] = price_min
        elif pricing_type == TechnicianService.PricingType.INSPECTION:
            cleaned['requires_inspection'] = True
            cleaned['custom_price'] = Decimal('0')
            cleaned['price_min'] = Decimal('0')
            cleaned['price_max'] = Decimal('0')

        return cleaned


class TechnicianWorkingHoursForm(forms.ModelForm):
    class Meta:
        model = TechnicianWorkingHours
        fields = ('weekday', 'is_working', 'start_time', 'end_time', 'break_start', 'break_end')
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
            'break_start': forms.TimeInput(attrs={'type': 'time'}),
            'break_end': forms.TimeInput(attrs={'type': 'time'}),
        }


class TechnicianUnavailableDateForm(forms.ModelForm):
    class Meta:
        model = TechnicianUnavailableDate
        fields = ('date', 'reason_type', 'note')
        labels = {
            'date': 'Tanggal',
            'reason_type': 'Jenis Keterangan',
            'note': 'Catatan (opsional)',
        }
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }
