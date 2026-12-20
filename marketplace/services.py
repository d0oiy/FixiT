from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import (
    Booking,
    BookingStatusLog,
    Notification,
    Quotation,
    TechnicianService,
    TechnicianUnavailableDate,
    TechnicianWorkingHours,
    Warranty,
)


TRANSITIONS = {
    'RESCHEDULED': {
        'previous': (
            Booking.Status.REQUESTED,
            Booking.Status.ACCEPTED,
            Booking.Status.RESCHEDULED,
        ),
        'role': 'TECHNICIAN',
    },
    'ACCEPTED': {
        'previous': (Booking.Status.REQUESTED, Booking.Status.WAITING_TECHNICIAN),
        'role': 'TECHNICIAN',
    },
    'REJECTED': {
        'previous': (Booking.Status.REQUESTED, Booking.Status.WAITING_TECHNICIAN),
        'role': 'TECHNICIAN',
    },
    'CANCELLED': {
        'previous': (
            Booking.Status.REQUESTED,
            Booking.Status.ACCEPTED,
            Booking.Status.RESCHEDULED,
        ),
        'role': 'CUSTOMER',
    },
    'TECHNICIAN_ON_THE_WAY': {
        'previous': (Booking.Status.ACCEPTED, Booking.Status.RESCHEDULED),
        'role': 'TECHNICIAN',
    },
    'ARRIVED': {
        'previous': (Booking.Status.TECHNICIAN_ON_THE_WAY,),
        'role': 'TECHNICIAN',
    },
    'INSPECTION': {
        'previous': (Booking.Status.ARRIVED,),
        'role': 'TECHNICIAN',
    },
    'QUOTATION_SUBMITTED': {
        'previous': (Booking.Status.INSPECTION,),
        'role': 'TECHNICIAN',
    },
    'CUSTOMER_APPROVED': {
        'previous': (Booking.Status.QUOTATION_SUBMITTED,),
        'role': 'CUSTOMER',
    },
    'IN_PROGRESS': {
        'previous': (Booking.Status.CUSTOMER_APPROVED, Booking.Status.ARRIVED),
        'role': 'TECHNICIAN',
    },
    'COMPLETED': {
        'previous': (Booking.Status.IN_PROGRESS,),
        'role': 'TECHNICIAN',
    },
    'CUSTOMER_CONFIRMED': {
        'previous': (Booking.Status.COMPLETED,),
        'role': 'CUSTOMER',
    },
}


def notify(user, title, message, link=''):
    Notification.objects.create(
        user=user,
        title=title,
        message=message,
        link=link,
    )


CENT = Decimal('0.01')
DEFAULT_SERVICE_FEE = Decimal('5000.00')
DEFAULT_COMMISSION_RATE = Decimal('15.00')


def calculate_payment_snapshot(quotation, service_fee=None, commission_rate=None):
    quotation_amount = (
        quotation.labor_fee
        + quotation.material_fee
        + quotation.additional_fee
        + sum((item.subtotal for item in quotation.items.all()), Decimal('0'))
    ).quantize(CENT, rounding=ROUND_HALF_UP)
    service_fee = (service_fee if service_fee is not None else DEFAULT_SERVICE_FEE).quantize(
        CENT,
        rounding=ROUND_HALF_UP,
    )
    commission_rate = (
        commission_rate if commission_rate is not None else DEFAULT_COMMISSION_RATE
    ).quantize(CENT, rounding=ROUND_HALF_UP)
    commission_amount = (
        quotation_amount * commission_rate / Decimal('100')
    ).quantize(CENT, rounding=ROUND_HALF_UP)
    technician_net_amount = (
        quotation_amount - commission_amount
    ).quantize(CENT, rounding=ROUND_HALF_UP)
    return {
        'quotation_amount': quotation_amount,
        'service_fee_amount': service_fee,
        'customer_amount': (
            quotation_amount + service_fee
        ).quantize(CENT, rounding=ROUND_HALF_UP),
        'commission_rate': commission_rate,
        'commission_amount': commission_amount,
        'technician_net_amount': technician_net_amount,
    }


def apply_service_snapshot(booking, tech_service):
    """Preserve selected TechnicianService pricing & warranty terms on the booking."""
    if tech_service is None:
        booking.pricing_type_snapshot = TechnicianService.PricingType.INSPECTION
        booking.price_snapshot = Decimal('0')
        booking.price_min_snapshot = Decimal('0')
        booking.price_max_snapshot = Decimal('0')
        booking.scope_snapshot = ''
        booking.additional_fee_snapshot = ''
        booking.estimated_duration_snapshot = booking.duration_minutes or 120
        booking.warranty_days_snapshot = 0
        booking.warranty_terms_snapshot = ''
        return booking

    booking.pricing_type_snapshot = tech_service.pricing_type
    booking.price_snapshot = tech_service.custom_price or Decimal('0')
    booking.price_min_snapshot = tech_service.price_min or Decimal('0')
    booking.price_max_snapshot = tech_service.price_max or Decimal('0')
    booking.scope_snapshot = tech_service.scope_summary or ''
    booking.additional_fee_snapshot = tech_service.additional_fee_note or ''
    booking.estimated_duration_snapshot = tech_service.estimated_duration_minutes or 120
    booking.warranty_days_snapshot = tech_service.warranty_days or 0
    booking.warranty_terms_snapshot = tech_service.warranty_terms or ''
    return booking


def validate_technician_schedule(
    technician,
    scheduled_at,
    duration_minutes,
    exclude_booking_id=None,
    lock_bookings=False,
):
    """Server-side validation of working hours, breaks, unavailable dates, daily cap, and overlaps."""
    if technician.verification_status != 'VERIFIED' or not technician.is_available:
        return 'Teknisi tidak sedang tersedia atau belum terverifikasi.'

    local_start = timezone.localtime(scheduled_at)
    local_end = local_start + timedelta(minutes=duration_minutes)
    booking_date = local_start.date()

    # 1. Unavailable dates / holidays / leave
    if TechnicianUnavailableDate.objects.filter(technician=technician, date=booking_date).exists():
        return 'Teknisi tidak tersedia pada tanggal yang dipilih (hari libur / cuti).'

    # 2. Working hours & break period (enforced when technician configured that weekday)
    working_rule = TechnicianWorkingHours.objects.filter(
        technician=technician,
        weekday=local_start.weekday(),
    ).first()
    if working_rule:
        if not working_rule.is_working:
            return 'Teknisi tidak beroperasi pada hari tersebut.'
        if local_end.date() != booking_date:
            return 'Durasi pekerjaan melewati batas jam kerja harian teknisi.'
        start_t = local_start.time()
        end_t = local_end.time()
        if start_t < working_rule.start_time or end_t > working_rule.end_time:
            return (
                f'Jadwal berada di luar jam kerja teknisi '
                f'({working_rule.start_time.strftime("%H:%M")} - {working_rule.end_time.strftime("%H:%M")}).'
            )
        if working_rule.break_start and working_rule.break_end:
            if start_t < working_rule.break_end and end_t > working_rule.break_start:
                return (
                    f'Jadwal berbenturan dengan jam istirahat teknisi '
                    f'({working_rule.break_start.strftime("%H:%M")} - {working_rule.break_end.strftime("%H:%M")}).'
                )

    # 3. Daily booking limit
    day_qs = Booking.objects.filter(
        technician=technician,
        scheduled_at__date=booking_date,
    ).exclude(status__in=['CANCELLED', 'REJECTED', 'REFUNDED'])
    if exclude_booking_id:
        day_qs = day_qs.exclude(pk=exclude_booking_id)
    if technician.max_daily_bookings and day_qs.count() >= technician.max_daily_bookings:
        return 'Kuota pesanan harian teknisi pada tanggal tersebut sudah penuh.'

    # 4. Overlapping bookings
    new_end = scheduled_at + timedelta(minutes=duration_minutes)
    conflicts = Booking.objects.filter(
        technician=technician,
        scheduled_at__lt=new_end,
    ).exclude(status__in=['CANCELLED', 'REJECTED', 'REFUNDED'])
    if exclude_booking_id:
        conflicts = conflicts.exclude(pk=exclude_booking_id)
    if lock_bookings:
        conflicts = conflicts.select_for_update()

    has_conflict = any(
        existing.scheduled_at + timedelta(minutes=existing.duration_minutes) > scheduled_at
        for existing in conflicts
    )
    if has_conflict:
        return 'Teknisi memiliki jadwal benturan pada waktu tersebut.'

    return None


def _ensure_warranty_for_booking(booking):
    if booking.warranty_days_snapshot > 0 and not hasattr(booking, 'warranty'):
        now = timezone.now()
        Warranty.objects.create(
            booking=booking,
            days=booking.warranty_days_snapshot,
            starts_at=now,
            expires_at=now + timedelta(days=booking.warranty_days_snapshot),
            terms=booking.warranty_terms_snapshot,
        )


@transaction.atomic
def transition_booking(booking, user, target_status, note=''):
    booking = Booking.objects.select_for_update().select_related(
        'technician', 'technician__user', 'customer', 'service',
    ).get(pk=booking.pk)
    rule = TRANSITIONS.get(target_status)
    if not rule:
        raise ValueError('Status tidak didukung.')
    if booking.status not in rule['previous']:
        raise ValueError('Transisi status tidak valid.')

    if rule['role'] == 'TECHNICIAN':
        if not user.is_technician() or not hasattr(user, 'technician_profile'):
            raise PermissionError('Aksi hanya untuk teknisi.')
        if booking.technician_id != user.technician_profile.id:
            raise PermissionError('Teknisi bukan pemilik booking.')
    elif rule['role'] == 'CUSTOMER':
        if booking.customer_id != user.id:
            raise PermissionError('Hanya pelanggan pemilik booking.')

    if target_status == 'IN_PROGRESS':
        if booking.status == Booking.Status.ARRIVED and booking.pricing_type_snapshot != TechnicianService.PricingType.FIXED:
            raise ValueError('Pekerjaan non-harga-tetap memerlukan pemeriksaan dan persetujuan quotation terlebih dahulu.')
        approved = booking.quotations.filter(
            status='APPROVED',
        ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())).exists()
        if not approved:
            raise ValueError('Quotation yang masih berlaku dan disetujui diperlukan.')
    if target_status == 'QUOTATION_SUBMITTED':
        if not booking.quotations.filter(status='SUBMITTED').exists():
            raise ValueError('Quotation yang dikirim diperlukan.')
    if target_status == 'CUSTOMER_APPROVED':
        approved = booking.quotations.filter(
            status='APPROVED',
        ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())).exists()
        if not approved:
            raise ValueError('Quotation yang disetujui diperlukan.')

    if target_status == 'ACCEPTED':
        if booking.technician.verification_status != 'VERIFIED' or not booking.technician.is_available:
            raise ValueError('Teknisi belum aktif atau terverifikasi.')
        if (
            booking.pricing_type_snapshot == TechnicianService.PricingType.FIXED
            and booking.price_snapshot > 0
            and not booking.quotations.exists()
        ):
            Quotation.objects.create(
                booking=booking,
                version=1,
                description=booking.scope_snapshot or f'Harga tetap untuk {booking.service.name}',
                technician=booking.technician,
                status=Quotation.Status.APPROVED,
                labor_fee=booking.price_snapshot,
                material_fee=Decimal('0'),
                additional_fee=Decimal('0'),
                expires_at=timezone.now() + timedelta(days=30),
                notes='Harga tetap terkunci dari katalog layanan saat pemesanan.',
                submitted_at=timezone.now(),
            )

    update_fields = ['status', 'updated_at']
    if target_status == 'CANCELLED':
        booking.cancelled_by = user
        booking.cancellation_reason = note
        booking.cancelled_at = timezone.now()
        update_fields.extend(['cancelled_by', 'cancellation_reason', 'cancelled_at'])

    booking.status = target_status
    booking.save(update_fields=update_fields)
    BookingStatusLog.objects.create(
        booking=booking,
        status=target_status,
        changed_by=user,
        note=note,
    )

    if target_status in ('COMPLETED', 'CUSTOMER_CONFIRMED'):
        _ensure_warranty_for_booking(booking)

    if target_status == 'ACCEPTED':
        notify(
            booking.customer,
            'Booking diterima',
            f'Permintaan {booking.service.name} telah diterima teknisi.',
            f'/bookings/{booking.public_code}/',
        )
    elif target_status == 'REJECTED':
        notify(
            booking.customer,
            'Booking ditolak',
            note or f'Permintaan {booking.service.name} ditolak teknisi.',
            f'/bookings/{booking.public_code}/',
        )
    elif target_status == 'CANCELLED':
        notify(
            booking.technician.user,
            'Booking dibatalkan',
            f'Booking {booking.short_code} dibatalkan pelanggan.' + (f' Alasan: {note}' if note else ''),
            f'/bookings/{booking.public_code}/',
        )
    elif target_status == 'IN_PROGRESS':
        notify(
            booking.customer,
            'Pekerjaan dimulai',
            f'Teknisi telah memulai pengerjaan {booking.service.name}.',
            f'/jobs/{booking.public_code}/',
        )
    elif target_status == 'COMPLETED':
        notify(
            booking.customer,
            'Pekerjaan selesai',
            f'Pekerjaan {booking.service.name} telah diselesaikan. Silakan konfirmasi hasil pekerjaan.',
            f'/bookings/{booking.public_code}/',
        )
    elif target_status == 'CUSTOMER_CONFIRMED':
        notify(
            booking.technician.user,
            'Pekerjaan dikonfirmasi pelanggan',
            f'Pelanggan mengonfirmasi penyelesaian {booking.service.name} ({booking.short_code}).',
            f'/bookings/{booking.public_code}/',
        )
        notify(
            booking.customer,
            'Pengingat ulasan',
            f'Bagikan ulasan Anda untuk layanan {booking.service.name} bersama {booking.technician.display_name}.',
            f'/bookings/{booking.public_code}/review/',
        )
    elif target_status == 'RESCHEDULED':
        notify(
            booking.customer,
            'Jadwal booking berubah',
            f'Jadwal booking diperbarui menjadi {timezone.localtime(booking.scheduled_at).strftime("%d-%m-%Y %H:%M")}.',
            f'/bookings/{booking.public_code}/',
        )
    return booking
