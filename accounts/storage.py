from django.conf import settings
from django.core.files.storage import FileSystemStorage


def private_document_storage():
    return FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT,
        base_url=None,
    )


def private_payment_storage():
    return FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT / 'payments',
        base_url=None,
    )


def private_job_storage():
    return FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT / 'job_updates',
        base_url=None,
    )


def private_booking_storage():
    return FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT / 'bookings',
        base_url=None,
    )


def private_portfolio_storage():
    return FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT / 'portfolios',
        base_url=None,
    )


def private_complaint_storage():
    return FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT / 'complaints',
        base_url=None,
    )
