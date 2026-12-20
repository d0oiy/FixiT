from urllib.parse import quote

from django.core.exceptions import ValidationError
from django.utils import timezone

from accounts.validators import normalize_indonesian_phone


def _resolve_target_phone(target_user):
    raw_phone = getattr(target_user, 'whatsapp_number', '') or getattr(target_user, 'phone', '')
    try:
        return normalize_indonesian_phone(raw_phone)
    except ValidationError:
        return ''


def build_booking_whatsapp_message(booking, actor_role):
    """Generate contextual prefilled WhatsApp message from actual booking data."""
    scheduled_txt = timezone.localtime(booking.scheduled_at).strftime('%d-%m-%Y %H:%M')
    if actor_role == 'CUSTOMER':
        return (
            f'Halo, saya ingin menghubungi Anda terkait pesanan layanan FixIt '
            f'({booking.service.name}) dengan kode booking {booking.short_code} '
            f'pada jadwal {scheduled_txt}.'
        )
    if actor_role == 'TECHNICIAN':
        return (
            f'Halo, saya teknisi yang menangani pesanan FixIt Anda '
            f'({booking.service.name}) dengan kode booking {booking.short_code} '
            f'pada jadwal {scheduled_txt}.'
        )
    return (
        f'Halo, saya menghubungi Anda terkait pesanan FixIt '
        f'({booking.service.name}) dengan kode booking {booking.short_code}.'
    )


def get_booking_whatsapp_context(user, booking, target_role=None):
    """Return server-side WhatsApp authorization, target user, normalized phone, and message."""
    if not user or not getattr(user, 'is_authenticated', False):
        return {'allowed': False, 'reason': 'Autentikasi diperlukan.', 'missing_phone': False}

    is_admin = user.is_admin()
    is_customer = user.is_customer() and booking.customer_id == user.id
    is_tech = (
        user.is_technician()
        and hasattr(user, 'technician_profile')
        and booking.technician_id == user.technician_profile.id
    )

    if not (is_admin or is_customer or is_tech):
        return {'allowed': False, 'reason': 'Bukan pihak yang berwenang pada booking ini.', 'missing_phone': False}

    if is_admin:
        resolved_target = target_role if target_role in ('customer', 'technician') else 'customer'
        actor_role = 'ADMIN'
        target_user = booking.customer if resolved_target == 'customer' else booking.technician.user
        label = 'Chat dengan Customer' if resolved_target == 'customer' else 'Chat dengan Teknisi'
    else:
        if not booking.whatsapp_eligible():
            return {
                'allowed': False,
                'reason': 'Kontak WhatsApp hanya tersedia untuk pesanan yang sudah diterima dan aktif.',
                'missing_phone': False,
            }
        if is_customer:
            actor_role = 'CUSTOMER'
            target_user = booking.technician.user
            label = 'Hubungi Teknisi via WhatsApp'
        else:
            actor_role = 'TECHNICIAN'
            target_user = booking.customer
            label = 'Hubungi Customer via WhatsApp'

        if not getattr(target_user, 'whatsapp_consent', False):
            return {
                'allowed': False,
                'reason': 'Pihak tujuan belum mengaktifkan persetujuan berbagi kontak WhatsApp.',
                'missing_phone': False,
            }

    normalized = _resolve_target_phone(target_user)
    if not normalized:
        return {
            'allowed': False,
            'reason': 'Nomor WhatsApp belum tersedia.',
            'missing_phone': True,
        }

    message = build_booking_whatsapp_message(booking, actor_role)
    url = f'https://wa.me/{normalized}?text={quote(message)}'
    return {
        'allowed': True,
        'is_customer': is_customer,
        'is_tech': is_tech,
        'is_admin': is_admin,
        'actor_role': actor_role,
        'target_user': target_user,
        'normalized_phone': normalized,
        'message': message,
        'url': url,
        'label': label,
        'reason': '',
        'missing_phone': False,
    }


def generate_booking_whatsapp_url(user, booking, target_role=None):
    """Validate authorization and return official wa.me click-to-chat URL or empty string."""
    ctx = get_booking_whatsapp_context(user, booking, target_role=target_role)
    return ctx['url'] if ctx['allowed'] else ''


def attach_booking_whatsapp_flags(bookings, user):
    """Annotate a list/queryset of bookings with server-validated WhatsApp availability flags."""
    result = list(bookings)
    for b in result:
        if user.is_admin():
            cust_ctx = get_booking_whatsapp_context(user, b, target_role='customer')
            tech_ctx = get_booking_whatsapp_context(user, b, target_role='technician')
            b.wa_customer_allowed = cust_ctx['allowed']
            b.wa_tech_allowed = tech_ctx['allowed']
            b.wa_allowed = cust_ctx['allowed'] or tech_ctx['allowed']
        else:
            ctx = get_booking_whatsapp_context(user, b)
            b.wa_allowed = ctx['allowed']
            b.wa_missing_phone = ctx.get('missing_phone', False)
            b.wa_label = ctx.get('label', '')
    return result
