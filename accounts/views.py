from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Sum
from django.http import FileResponse, Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from functools import wraps

from marketplace.models import Booking
from .forms import (
    AddressForm, CustomerRegistrationForm, LoginForm,
    TechnicianProfileForm, TechnicianRegistrationForm,
)
from .models import Address, CustomerProfile, TechnicianDocument, TechnicianProfile
from .validators import normalize_indonesian_phone


def role_required(role):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(request, *args, **kwargs):
            if role == 'ADMIN':
                allowed = request.user.is_admin()
            else:
                allowed = request.user.role == role
            if not allowed:
                return HttpResponseForbidden('Anda tidak memiliki izin untuk membuka halaman ini.')
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'accounts/register_choice.html')


def register_customer(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = CustomerRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.save()
            CustomerProfile.objects.create(user=user)
        login(request, user)
        messages.success(request, 'Registrasi pelanggan berhasil.')
        return redirect('customer_dashboard')
    return render(request, 'accounts/register_customer.html', {'form': form})


def register_technician(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = TechnicianRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.save()
            profile = TechnicianProfile.objects.create(
                user=user,
                display_name=form.cleaned_data['display_name'],
                bio=form.cleaned_data['bio'],
                city=form.cleaned_data['city'],
                service_area=form.cleaned_data['city'],
                verification_status=TechnicianProfile.Verification.PENDING,
                is_available=False,
            )
            Address.objects.create(
                user=user,
                label='Alamat Utama',
                recipient_name=user.get_full_name() or user.username,
                phone=user.phone,
                address_line=form.cleaned_data['address_line'],
                city=form.cleaned_data['city'],
                postal_code=form.cleaned_data['postal_code'],
                is_primary=True,
            )
            from marketplace.models import TechnicianService
            TechnicianService.objects.bulk_create([
                TechnicianService(
                    technician=profile,
                    service=service,
                    custom_price=service.starting_price,
                )
                for service in form.cleaned_data['services']
            ])
        login(request, user)
        messages.success(request, 'Registrasi teknisi berhasil. Akun menunggu verifikasi administrator.')
        return redirect('technician_dashboard')
    return render(request, 'accounts/register_technician.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        if form.get_user().is_admin():
            return redirect('admin_dashboard')
        if form.get_user().is_technician():
            return redirect('technician_dashboard')
        return redirect('customer_dashboard')
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    if request.method not in ('GET', 'POST'):
        return HttpResponseForbidden('Metode logout tidak valid.')
    logout(request)
    return redirect('home')


@login_required
def dashboard(request):
    user = request.user
    if user.is_admin():
        return redirect('admin_dashboard')
    if user.is_technician():
        return redirect('technician_dashboard')
    return redirect('customer_dashboard')


@role_required('CUSTOMER')
def customer_dashboard(request):
    user = request.user
    from marketplace.models import Favorite, Payment, Quotation
    from marketplace.utils.whatsapp import attach_booking_whatsapp_flags
    all_bookings = Booking.objects.filter(customer=user).select_related(
        'technician', 'technician__user', 'service', 'address',
    ).order_by('-created_at')
    active_bookings = attach_booking_whatsapp_flags(
        all_bookings.exclude(
            status__in=['COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT', 'REVIEWED', 'CANCELLED', 'REJECTED', 'REFUNDED']
        )[:5],
        user,
    )
    recent_bookings = attach_booking_whatsapp_flags(all_bookings[:10], user)
    upcoming_bookings = all_bookings.filter(
        scheduled_at__gte=timezone.now(),
    ).exclude(status__in=['CANCELLED', 'REJECTED', 'REFUNDED']).order_by('scheduled_at')[:5]
    pending_quotations = Quotation.objects.filter(
        booking__customer=user,
        status='SUBMITTED',
    ).select_related('booking', 'booking__service', 'technician')[:5]
    recent_payments = Payment.objects.filter(customer=user).select_related('booking')[:5]
    favorites = Favorite.objects.filter(customer=user).select_related('technician', 'technician__user')[:6]
    rebook_candidates = all_bookings.filter(
        status__in=['COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT', 'REVIEWED'],
    )[:4]
    unread_notifications = user.notifications.filter(is_read=False).order_by('-created_at')
    completed_count = all_bookings.filter(
        status__in=['COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT', 'REVIEWED']
    ).count()
    return render(request, 'dashboards/customer.html', {
        'bookings': recent_bookings,
        'total_booking_count': all_bookings.count(),
        'completed_booking_count': completed_count,
        'active_bookings': active_bookings,
        'upcoming_bookings': upcoming_bookings,
        'pending_quotations': pending_quotations,
        'recent_payments': recent_payments,
        'favorites': favorites,
        'favorite_count': user.favorites.count(),
        'rebook_candidates': rebook_candidates,
        'notifications': unread_notifications[:5],
        'unread_notification_count': unread_notifications.count(),
    })


@role_required('TECHNICIAN')
def technician_dashboard(request):
    profile = getattr(request.user, 'technician_profile', None)
    incoming = Booking.objects.filter(technician=profile, status='REQUESTED').select_related('customer', 'service') if profile else Booking.objects.none()
    active = Booking.objects.filter(technician=profile).exclude(
        status__in=[
            'COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT',
            'REVIEWED', 'CANCELLED', 'REJECTED', 'REFUNDED',
        ]
    ).select_related('customer', 'service').order_by('scheduled_at') if profile else Booking.objects.none()
    today = timezone.localdate()
    today_schedule = Booking.objects.filter(
        technician=profile,
        scheduled_at__date=today,
    ).exclude(status__in=['CANCELLED', 'REJECTED', 'REFUNDED']).select_related('customer', 'service').order_by('scheduled_at') if profile else Booking.objects.none()
    from marketplace.models import Commission, Review, TechnicianService, TechnicianWorkingHours
    from marketplace.utils.whatsapp import attach_booking_whatsapp_flags
    active_list = attach_booking_whatsapp_flags(active, request.user) if profile else []
    today_list = attach_booking_whatsapp_flags(today_schedule, request.user) if profile else []
    earnings = Commission.objects.filter(
        booking__technician=profile,
        booking__payment__status='VERIFIED',
    ).aggregate(total=Sum('net_earnings'))['total'] if profile else None
    offered_services = TechnicianService.objects.filter(
        technician=profile,
        service__is_active=True,
    ).select_related('service') if profile else []
    recent_reviews = Review.objects.filter(technician=profile, is_hidden=False).select_related('customer').order_by('-created_at')[:4] if profile else []
    working_hours = TechnicianWorkingHours.objects.filter(technician=profile) if profile else []
    unread_notifications = request.user.notifications.filter(is_read=False).order_by('-created_at')
    completed_count = Booking.objects.filter(
        technician=profile,
        status__in=['COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT', 'REVIEWED'],
    ).count() if profile else 0
    return render(request, 'dashboards/technician.html', {
        'profile': profile,
        'incoming': incoming,
        'active': active_list,
        'today_schedule': today_list,
        'completed_count': completed_count,
        'earnings': earnings,
        'offered_services': offered_services,
        'recent_reviews': recent_reviews,
        'working_hours': working_hours,
        'notifications': unread_notifications[:5],
        'unread_notification_count': unread_notifications.count(),
    })


@role_required('ADMIN')
def admin_dashboard(request):
    from django.contrib.auth import get_user_model
    from django.db.models import Count, Sum
    from marketplace.models import (
        Booking, Complaint, Payment, Review, TechnicianService,
        TechnicianProfile as TechProfile,
    )
    booking_statuses = Booking.objects.values('status').annotate(count=Count('id')).order_by('status')
    payment_totals = Payment.objects.filter(status='VERIFIED').aggregate(
        total=Sum('amount'),
        commission=Sum('commission_amount'),
    )
    review_count = Review.objects.count()
    complaint_count = Complaint.objects.exclude(status__in=['RESOLVED', 'REJECTED', 'CLOSED']).count()
    recent_bookings = Booking.objects.select_related('customer', 'technician', 'technician__user', 'service').order_by('-created_at')[:8]
    from marketplace.utils.whatsapp import attach_booking_whatsapp_flags
    recent_bookings = attach_booking_whatsapp_flags(recent_bookings, request.user)
    recent_reviews = Review.objects.select_related('customer', 'technician').order_by('-created_at')[:5]
    recent_complaints = Complaint.objects.select_related('customer', 'booking').order_by('-created_at')[:5]
    pending_booking_count = Booking.objects.filter(status__in=['REQUESTED', 'WAITING_TECHNICIAN']).count()
    active_job_count = Booking.objects.filter(
        status__in=['ACCEPTED', 'TECHNICIAN_ON_THE_WAY', 'ARRIVED', 'INSPECTION', 'QUOTATION_SUBMITTED', 'CUSTOMER_APPROVED', 'IN_PROGRESS']
    ).count()
    service_pricing_links = TechnicianService.objects.select_related(
        'technician', 'service', 'service__category',
    ).order_by('-id')[:8]
    return render(request, 'dashboards/admin.html', {
        'customer_count': get_user_model().objects.filter(role='CUSTOMER').count(),
        'technician_count': get_user_model().objects.filter(role='TECHNICIAN').count(),
        'verified_technician_count': TechProfile.objects.filter(verification_status='VERIFIED').count(),
        'booking_count': Booking.objects.count(),
        'pending_booking_count': pending_booking_count,
        'active_job_count': active_job_count,
        'booking_statuses': booking_statuses,
        'recent_bookings': recent_bookings,
        'payment_count': Payment.objects.filter(status='VERIFIED').count(),
        'pending_payment_count': Payment.objects.filter(status='PROOF_SUBMITTED').count(),
        'payment_total': payment_totals['total'] or 0,
        'commission_total': payment_totals['commission'] or 0,
        'review_count': review_count,
        'complaint_count': complaint_count,
        'recent_reviews': recent_reviews,
        'recent_complaints': recent_complaints,
        'pending_technicians': TechProfile.objects.filter(verification_status='PENDING'),
        'service_pricing_links': service_pricing_links,
    })


@role_required('TECHNICIAN')
def technician_profile_settings(request):
    profile = request.user.technician_profile
    form = TechnicianProfileForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        raw_phone = request.POST.get('phone', request.user.phone).strip()
        raw_wa = request.POST.get('whatsapp_number', raw_phone).strip()
        try:
            normalized_phone = normalize_indonesian_phone(raw_phone) if raw_phone else ''
            normalized_wa = normalize_indonesian_phone(raw_wa) if raw_wa else normalized_phone
        except ValidationError as exc:
            messages.error(request, exc.message)
            return redirect('technician_profile_settings')
        with transaction.atomic():
            profile = form.save(commit=False)
            profile.save()
            request.user.phone = normalized_phone
            request.user.whatsapp_number = normalized_wa
            request.user.whatsapp_consent = request.POST.get('whatsapp_consent') == 'on'
            if 'avatar' in request.FILES:
                request.user.avatar = request.FILES['avatar']
            request.user.save(update_fields=['phone', 'whatsapp_number', 'whatsapp_consent', 'avatar'])
        messages.success(request, 'Profil teknisi berhasil diperbarui.')
        return redirect('technician_profile_settings')
    from marketplace.models import TechnicianService
    return render(request, 'accounts/technician_profile.html', {
        'form': form,
        'profile': profile,
        'offered_services': TechnicianService.objects.filter(
            technician=profile,
            is_active=True,
            service__is_active=True,
        ).select_related('service'),
        'portfolios': profile.portfolios.all(),
    })


@role_required('TECHNICIAN')
def technician_services(request):
    profile = request.user.technician_profile
    from marketplace.models import Service, TechnicianService
    if request.method == 'POST':
        selected_ids = set(request.POST.getlist('services'))
        active_services = Service.objects.filter(is_active=True, pk__in=selected_ids)
        TechnicianService.objects.filter(technician=profile).delete()
        TechnicianService.objects.bulk_create([
            TechnicianService(
                technician=profile,
                service=service,
                custom_price=service.starting_price,
            )
            for service in active_services
        ])
        messages.success(request, 'Layanan yang ditawarkan berhasil diperbarui.')
        return redirect('technician_services')
    selected_ids = set(
        TechnicianService.objects.filter(
            technician=profile,
            is_active=True,
            service__is_active=True,
        ).values_list('service_id', flat=True)
    )
    return render(request, 'accounts/technician_services.html', {
        'services': Service.objects.filter(is_active=True).select_related('category'),
        'selected_ids': selected_ids,
        'profile': profile,
    })


@role_required('ADMIN')
def technician_verification(request):
    from django.core.paginator import Paginator
    status = request.GET.get('status', 'PENDING')
    profiles = TechnicianProfile.objects.filter(
        verification_status=status,
    ).select_related('user').prefetch_related('documents').order_by('-created_at')
    profiles = Paginator(profiles, 12).get_page(request.GET.get('page'))
    return render(request, 'accounts/technician_verification.html', {
        'profiles': profiles,
        'status': status,
    })


@role_required('ADMIN')
def technician_verification_action(request, profile_id):
    if request.method != 'POST':
        raise HttpResponseForbidden('Metode permintaan tidak valid.')
    profile = TechnicianProfile.objects.select_related('user').get(pk=profile_id)
    target_status = request.POST.get('status')
    note = request.POST.get('note', '').strip()
    if target_status not in (
        TechnicianProfile.Verification.VERIFIED,
        TechnicianProfile.Verification.REJECTED,
    ):
        raise HttpResponseForbidden('Status verifikasi tidak valid.')
    with transaction.atomic():
        profile.verification_status = target_status
        profile.rejection_note = note if target_status == TechnicianProfile.Verification.REJECTED else ''
        profile.is_available = target_status == TechnicianProfile.Verification.VERIFIED
        profile.save(update_fields=['verification_status', 'rejection_note', 'is_available'])
        from .models import TechnicianVerificationLog
        TechnicianVerificationLog.objects.create(
            technician=profile,
            status=target_status,
            changed_by=request.user,
            note=note,
        )
    messages.success(request, 'Status verifikasi teknisi diperbarui.')
    return redirect('technician_verification')


@login_required
def technician_document(request, document_id):
    document = get_object_or_404(TechnicianDocument, pk=document_id)
    allowed = request.user.is_admin() or (
        hasattr(request.user, 'technician_profile')
        and document.technician_id == request.user.technician_profile.id
    )
    if not allowed:
        raise Http404
    return FileResponse(document.file.open('rb'), as_attachment=True, filename=document.file.name.rsplit('/', 1)[-1])


@login_required
def address_create(request):
    form = AddressForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        address = form.save(commit=False)
        address.user = request.user
        address.save()
        if address.is_primary:
            request.user.addresses.exclude(pk=address.pk).update(is_primary=False)
        messages.success(request, 'Alamat berhasil ditambahkan.')
        return redirect('create_booking')
    return render(request, 'accounts/address_form.html', {'form': form})
