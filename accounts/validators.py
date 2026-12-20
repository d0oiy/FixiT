import re
from urllib.parse import quote
from django.core.exceptions import ValidationError


def normalize_indonesian_phone(raw_value):
    """Normalize Indonesian phone/WhatsApp number to 628... format or raise ValidationError."""
    if not raw_value:
        return ''
    cleaned = re.sub(r'[\s\-\(\)\.]+', '', str(raw_value).strip())
    if cleaned.startswith('+'):
        cleaned = cleaned[1:]
    if not cleaned.isdigit():
        raise ValidationError('Nomor telepon/WhatsApp hanya boleh berisi angka.')
    if cleaned.startswith('0'):
        cleaned = '62' + cleaned[1:]
    elif cleaned.startswith('8'):
        cleaned = '62' + cleaned
    if not cleaned.startswith('62'):
        raise ValidationError('Gunakan format nomor Indonesia yang valid (contoh: 081234567890 atau 6281234567890).')
    if len(cleaned) < 10 or len(cleaned) > 15:
        raise ValidationError('Panjang nomor telepon/WhatsApp harus antara 10 hingga 15 digit.')
    return cleaned


def build_whatsapp_url(raw_phone, message_text):
    """Build official WhatsApp click-to-chat URL with normalized 62... number."""
    normalized = normalize_indonesian_phone(raw_phone)
    if not normalized:
        return ''
    return f'https://wa.me/{normalized}?text={quote(message_text)}'
