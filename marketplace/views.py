from django.shortcuts import render

# Create your views here.
from decimal import Decimal
from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import FileResponse, Http404
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Max, Q, Sum
from django.forms import inlineformset_factory
from django.utils import timezone
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import Address, TechnicianProfile
from .forms import (
    BookingForm, ComplaintForm, PaymentForm, QuotationForm,
    ReviewForm, TechnicianPortfolioForm, QuotationItemForm,
    JobUpdateForm, PaymentVerificationForm,
    ComplaintEvidenceForm, TechnicianComplaintResponseForm, ComplaintDecisionForm,
)
from .services import calculate_payment_snapshot, transition_booking
from .models import QuotationItem
from .models import (
    Booking, BookingStatusLog, Category, Commission, Complaint, Favorite,
    Notification, Payment, Quotation, Review, Service, TechnicianPortfolio,
    JobUpdate, PaymentAccount, PaymentVerificationLog,
    ReviewModerationLog, ComplaintStatusLog, ComplaintEvidence,
)


def home(request):
    categories = Category.objects.filter(is_active=True)[:8]
    technicians = TechnicianProfile.objects.filter(
        verification_status=TechnicianProfile.Verification.VERIFIED,
        is_available=True,
    )[:6]
    reviews = Review.objects.filter(is_hidden=False).select_related('customer', 'technician').order_by('-created_at')[:3]
    return render(request, 'public/home.html', {
        'categories': categories,
        'technicians': technicians,
        'reviews': reviews,
    })


@login_required
def job_list(request):
    if request.user.is_technician():
        bookings = Booking.objects.filter(
            technician=request.user.technician_profile,
            status__in=[
                'CUSTOMER_APPROVED', 'IN_PROGRESS', 'COMPLETED',
                'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT',
            ],
        ).select_related('customer', 'service').order_by('-updated_at')
    elif request.user.is_customer():
        bookings = Booking.objects.filter(
            customer=request.user,
            status__in=[
                'CUSTOMER_APPROVED', 'IN_PROGRESS', 'COMPLETED',
                'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT',
            ],
        ).select_related('technician', 'service').order_by('-updated_at')
    elif request.user.is_admin():
        bookings = Booking.objects.filter(
            status__in=[
                'CUSTOMER_APPROVED', 'IN_PROGRESS', 'COMPLETED',
                'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT',
            ],
        ).select_related('customer', 'technician', 'service').order_by('-updated_at')
    else:
        bookings = Booking.objects.none()
    return render(request, 'marketplace/job_list.html', {'bookings': Paginator(bookings, 12).get_page(request.GET.get('page'))})


@login_required
def job_detail(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    allowed = (
        (request.user.is_customer() and booking.customer_id == request.user.id)
        or (
            request.user.is_technician()
            and hasattr(request.user, 'technician_profile')
            and booking.technician_id == request.user.technician_profile.id
        )
        or request.user.is_admin()
    )
    if not allowed:
        raise Http404
    updates = booking.job_updates.select_related('technician').all()
    from .utils.whatsapp import get_booking_whatsapp_context
    if request.user.is_admin():
        wa_cust_ctx = get_booking_whatsapp_context(request.user, booking, target_role='customer')
        wa_tech_ctx = get_booking_whatsapp_context(request.user, booking, target_role='technician')
        wa_ctx = {'allowed': wa_cust_ctx['allowed'] or wa_tech_ctx['allowed'], 'label': ''}
    else:
        wa_cust_ctx = {'allowed': False}
        wa_tech_ctx = {'allowed': False}
        wa_ctx = get_booking_whatsapp_context(request.user, booking)
    return render(request, 'marketplace/job_detail.html', {
        'booking': booking,
        'updates': updates,
        'can_whatsapp': wa_ctx['allowed'],
        'whatsapp_target_label': wa_ctx.get('label', ''),
        'whatsapp_missing_phone': wa_ctx.get('missing_phone', False),
        'wa_admin_customer_ok': wa_cust_ctx['allowed'],
        'wa_admin_tech_ok': wa_tech_ctx['allowed'],
    })


@login_required
def job_update(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if not request.user.is_technician() or not hasattr(request.user, 'technician_profile') or booking.technician_id != request.user.technician_profile.id:
        raise Http404
    if booking.status not in ('CUSTOMER_APPROVED', 'IN_PROGRESS'):
        messages.error(request, 'Pekerjaan belum dapat diperbarui pada status saat ini.')
        return redirect('job_detail', public_code=public_code)
    form = JobUpdateForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                booking = Booking.objects.select_for_update().select_related('customer', 'technician', 'service').get(pk=booking.pk)
                update = form.save(commit=False)
                update.booking = booking
                update.technician = booking.technician
                if update.stage == 'STARTED':
                    if booking.status != Booking.Status.CUSTOMER_APPROVED:
                        raise ValueError('Pekerjaan hanya dapat dimulai setelah quotation disetujui.')
                    update.save()
                    transition_booking(booking, request.user, 'IN_PROGRESS', update.description)
                    Notification.objects.create(
                        user=booking.customer,
                        title='Pekerjaan dimulai',
                        message=f'Pekerjaan {booking.service.name} telah dimulai.',
                        link=f'/jobs/{booking.public_code}/',
                    )
                else:
                    if booking.status != Booking.Status.IN_PROGRESS:
                        raise ValueError('Pembaruan progres hanya dapat ditambahkan setelah pekerjaan dimulai.')
                    update.save()
                    Notification.objects.create(
                        user=booking.customer,
                        title='Progres pekerjaan diperbarui',
                        message=update.description,
                        link=f'/jobs/{booking.public_code}/',
                    )
        except (ValueError, PermissionError) as exc:
            messages.error(request, str(exc))
            return redirect('job_detail', public_code=public_code)
        messages.success(request, 'Update pekerjaan tersimpan.')
        return redirect('job_detail', public_code=public_code)
    return render(request, 'marketplace/job_update_form.html', {'form': form, 'booking': booking})


@login_required
def job_complete(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if request.method != 'POST':
        return redirect('job_detail', public_code=public_code)
    if not request.user.is_technician() or not hasattr(request.user, 'technician_profile') or booking.technician_id != request.user.technician_profile.id:
        raise Http404
    try:
        transition_booking(booking, request.user, 'COMPLETED', request.POST.get('note', '').strip())
        Notification.objects.create(
            user=booking.customer,
            title='Pekerjaan ditandai selesai',
            message=f'Teknisi telah menyelesaikan {booking.service.name}.',
            link=f'/jobs/{booking.public_code}/',
        )
        JobUpdate.objects.create(
            booking=booking,
            technician=booking.technician,
            stage='COMPLETED',
            description=request.POST.get('note', '').strip() or 'Pekerjaan ditandai selesai oleh teknisi.',
        )
    except (ValueError, PermissionError) as exc:
        messages.error(request, str(exc))
        return redirect('job_detail', public_code=public_code)
    messages.success(request, 'Pekerjaan ditandai selesai.')
    return redirect('job_detail', public_code=public_code)


@login_required
def job_confirm(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if request.method != 'POST':
        return redirect('job_detail', public_code=public_code)
    if booking.customer_id != request.user.id:
        raise Http404
    try:
        transition_booking(booking, request.user, 'CUSTOMER_CONFIRMED', request.POST.get('note', '').strip())
        Notification.objects.create(
            user=booking.technician.user,
            title='Pekerjaan dikonfirmasi customer',
            message=f'Customer mengonfirmasi penyelesaian booking {booking.public_code}.',
            link=f'/jobs/{booking.public_code}/',
        )
        JobUpdate.objects.create(
            booking=booking,
            technician=booking.technician,
            stage='CUSTOMER_CONFIRMED',
            description=request.POST.get('note', '').strip() or 'Pekerjaan dikonfirmasi pelanggan.',
        )
    except (ValueError, PermissionError) as exc:
        messages.error(request, str(exc))
        return redirect('job_detail', public_code=public_code)
    messages.success(request, 'Pekerjaan dikonfirmasi selesai.')
    return redirect('job_detail', public_code=public_code)


@login_required
def job_document(request, public_code, update_id):
    booking = get_object_or_404(Booking, public_code=public_code)
    update = get_object_or_404(JobUpdate, pk=update_id, booking=booking)
    if not update.photo:
        raise Http404
    allowed = (
        request.user.is_admin()
        or (request.user.is_customer() and booking.customer_id == request.user.id)
        or (
            request.user.is_technician()
            and hasattr(request.user, 'technician_profile')
            and booking.technician_id == request.user.technician_profile.id
        )
    )
    if not allowed:
        raise Http404
    return FileResponse(update.photo.open('rb'), as_attachment=True)


@login_required
def payment_detail(request, pk):
    payment = get_object_or_404(Payment.objects.select_related('booking', 'customer', 'verified_by'), pk=pk)
    allowed = (
        request.user.is_admin()
        or payment.customer_id == request.user.id
        or (
            request.user.is_technician()
            and hasattr(request.user, 'technician_profile')
            and payment.booking.technician_id == request.user.technician_profile.id
        )
    )
    if not allowed:
        raise Http404
    return render(request, 'marketplace/payment_detail.html', {'payment': payment})


@login_required
def payment_history(request):
    if request.user.is_admin():
        payments = Payment.objects.all()
    elif request.user.is_customer():
        payments = Payment.objects.filter(customer=request.user)
    elif request.user.is_technician():
        payments = Payment.objects.filter(booking__technician=request.user.technician_profile)
    else:
        payments = Payment.objects.none()
    status = request.GET.get('status')
    if status:
        payments = payments.filter(status=status)
    start = request.GET.get('start')
    end = request.GET.get('end')
    if start:
        payments = payments.filter(created_at__date__gte=start)
    if end:
        payments = payments.filter(created_at__date__lte=end)
    payments = payments.select_related(
        'booking', 'customer', 'booking__technician',
        'verified_by',
    ).order_by('-created_at')
    page = Paginator(payments, 12).get_page(request.GET.get('page'))
    totals = payments.aggregate(
        total_amount=Sum('amount'),
        total_commission=Sum('commission_amount'),
        total_technician_net=Sum('technician_net_amount'),
    )
    return render(request, 'marketplace/payment_history.html', {
        'payments': page,
        'page_obj': page,
        'totals': totals,
    })


@login_required
def admin_payment_list(request):
    if not request.user.is_admin():
        raise Http404
    return redirect('payment_history')


@login_required
def payment_verify(request, pk):
    payment = get_object_or_404(Payment.objects.select_related('booking', 'customer'), pk=pk)
    if not request.user.is_admin():
        raise Http404
    form = PaymentVerificationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            payment = Payment.objects.select_for_update().select_related('booking', 'customer').get(pk=pk)
            if payment.status in ('VERIFIED', 'REFUNDED'):
                messages.info(request, 'Pembayaran sudah diproses secara final.')
                return redirect('payment_detail', pk=payment.pk)
            action = form.cleaned_data['action']
            note = form.cleaned_data['note'].strip()
            if action == 'verify':
                payment.status = 'VERIFIED'
                payment.verified_at = timezone.now()
                payment.verified_by = request.user
                payment.paid_at = timezone.now()
                payment.rejection_note = ''
                log_action = 'VERIFIED'
            else:
                if not note:
                    form.add_error('note', 'Alasan penolakan wajib diisi.')
                    return render(request, 'marketplace/payment_verify.html', {'payment': payment, 'form': form})
                payment.status = 'REJECTED'
                payment.verified_at = timezone.now()
                payment.verified_by = request.user
                payment.rejection_note = note
                log_action = 'REJECTED'
            payment.save(update_fields=[
                'status', 'verified_at', 'verified_by', 'paid_at', 'rejection_note',
            ])
            PaymentVerificationLog.objects.create(
                payment=payment,
                action=log_action,
                actor=request.user,
                note=note,
            )
            if action == 'verify':
                Commission.objects.update_or_create(
                    booking=payment.booking,
                    defaults={
                        'rate': payment.commission_rate,
                        'amount': payment.commission_amount,
                        'net_earnings': payment.technician_net_amount,
                    },
                )
            Notification.objects.create(
                user=payment.customer,
                title='Pembayaran terverifikasi' if action == 'verify' else 'Pembayaran ditolak',
                message=(
                    f'Transaksi {payment.transaction_code} telah terverifikasi.'
                    if action == 'verify'
                    else f'Transaksi {payment.transaction_code} ditolak: {note}'
                ),
                link=f'/payments/{payment.pk}/',
            )
            if action == 'verify':
                Notification.objects.create(
                    user=payment.booking.technician.user,
                    title='Pembayaran pelanggan terverifikasi',
                    message=f'Pembayaran untuk booking {payment.booking.public_code} telah terverifikasi.',
                    link=f'/payments/{payment.pk}/',
                )
        messages.success(request, 'Status pembayaran diperbarui.')
        return redirect('payment_detail', pk=payment.pk)
    return render(request, 'marketplace/payment_verify.html', {'payment': payment, 'form': form})


@login_required
def payment_proof(request, pk):
    payment = get_object_or_404(Payment.objects.select_related('booking', 'customer'), pk=pk)
    if not payment.proof:
        raise Http404
    allowed = (
        request.user.is_admin()
        or payment.customer_id == request.user.id
        or (
            request.user.is_technician()
            and hasattr(request.user, 'technician_profile')
            and payment.booking.technician_id == request.user.technician_profile.id
        )
    )
    if not allowed:
        raise Http404
    return FileResponse(payment.proof.open('rb'), as_attachment=True)


@login_required
def booking_document(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if not booking.damage_photo:
        raise Http404
    allowed = (
        request.user.is_admin()
        or (request.user.is_customer() and booking.customer_id == request.user.id)
        or (
            request.user.is_technician()
            and hasattr(request.user, 'technician_profile')
            and booking.technician_id == request.user.technician_profile.id
        )
    )
    if not allowed:
        raise Http404
    return FileResponse(booking.damage_photo.open('rb'), as_attachment=True)


@login_required
def technician_portfolio_document(request, portfolio_id):
    portfolio = get_object_or_404(TechnicianPortfolio.objects.select_related('technician'), pk=portfolio_id)
    if not portfolio.photo:
        raise Http404
    allowed = (
        request.user.is_admin()
        or (
            request.user.is_customer()
            and portfolio.technician.verification_status == 'VERIFIED'
        )
        or (
            request.user.is_technician()
            and hasattr(request.user, 'technician_profile')
            and portfolio.technician_id == request.user.technician_profile.id
        )
    )
    if not allowed:
        raise Http404
    return FileResponse(portfolio.photo.open('rb'), as_attachment=True)


def about(request):
    return render(request, 'public/about.html')


def categories(request):
    return render(request, 'public/categories.html', {'categories': Category.objects.filter(is_active=True)})


def service_listing(request):
    category_id = request.GET.get('category')
    services = Service.objects.filter(is_active=True).select_related('category').order_by('category__name', 'name')
    if category_id:
        services = services.filter(category_id=category_id)
    return render(request, 'public/services.html', {
        'services': Paginator(services, 12).get_page(request.GET.get('page')),
        'categories': Category.objects.filter(is_active=True),
    })


def service_detail(request, slug):
    service = get_object_or_404(Service, slug=slug, is_active=True)
    from .models import TechnicianService
    technician_links = TechnicianService.objects.filter(
        service=service,
        is_active=True,
        technician__verification_status='VERIFIED',
    ).select_related('technician', 'technician__user').order_by('-technician__rating_average', 'custom_price')
    technicians = [link.technician for link in technician_links]
    return render(request, 'public/service_detail.html', {
        'service': service,
        'technicians': technicians,
        'technician_links': technician_links,
    })


def technician_listing(request):
    queryset = TechnicianProfile.objects.filter(
        verification_status='VERIFIED',
        is_available=True,
    ).select_related('user').prefetch_related(
        'offered_services__service__category',
    ).order_by('-rating_average', 'pk')
    category = request.GET.get('category')
    service = request.GET.get('service')
    city = request.GET.get('city')
    search = request.GET.get('q')
    rating = request.GET.get('rating')
    if category:
        queryset = queryset.filter(offered_services__service__category_id=category).distinct()
    if service:
        queryset = queryset.filter(offered_services__service_id=service).distinct()
    if city:
        queryset = queryset.filter(city__icontains=city)
    if search:
        queryset = queryset.filter(
            Q(display_name__icontains=search)
            | Q(offered_services__service__name__icontains=search)
        ).distinct()
    if rating:
        queryset = queryset.filter(rating_average__gte=rating)
    sort = request.GET.get('sort', 'rating')
    if sort == 'experience':
        queryset = queryset.order_by('-experience_years', '-rating_average', 'pk')
    else:
        queryset = queryset.order_by('-rating_average', 'pk')
    paginator = Paginator(queryset, 9)
    page = paginator.get_page(request.GET.get('page'))
    return render(request, 'public/technicians.html', {
        'technicians': page,
        'page_obj': page,
        'categories': Category.objects.filter(is_active=True),
        'services': Service.objects.filter(is_active=True).select_related('category'),
    })


def technician_detail(request, pk):
    technician = get_object_or_404(TechnicianProfile, pk=pk, verification_status='VERIFIED')
    is_favorite = request.user.is_authenticated and Favorite.objects.filter(customer=request.user, technician=technician).exists()
    from .models import TechnicianWorkingHours, TechnicianUnavailableDate
    reviews_qs = technician.reviews.filter(is_hidden=False).select_related('customer').order_by('-created_at')
    return render(request, 'public/technician_detail.html', {
        'technician': technician,
        'is_favorite': is_favorite,
        'services': technician.offered_services.filter(is_active=True, service__is_active=True).select_related('service', 'service__category'),
        'portfolios': technician.portfolios.all(),
        'reviews': reviews_qs[:10],
        'review_count': reviews_qs.count(),
        'working_hours': TechnicianWorkingHours.objects.filter(technician=technician).order_by('weekday'),
        'unavailable_dates': TechnicianUnavailableDate.objects.filter(technician=technician, date__gte=timezone.localdate()).order_by('date')[:10],
    })


@login_required
def technician_portfolio_create(request):
    if not request.user.is_technician():
        raise Http404
    profile = getattr(request.user, 'technician_profile', None)
    if profile is None:
        raise Http404
    form = TechnicianPortfolioForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        portfolio = form.save(commit=False)
        portfolio.technician = profile
        portfolio.save()
        messages.success(request, 'Portofolio berhasil ditambahkan.')
        return redirect('technician_profile_settings')
    return render(request, 'marketplace/portfolio_form.html', {'form': form})


@login_required
def technician_portfolio_delete(request, portfolio_id):
    if not request.user.is_technician():
        raise Http404
    portfolio = get_object_or_404(
        TechnicianPortfolio,
        pk=portfolio_id,
        technician=request.user.technician_profile,
    )
    if request.method == 'POST':
        portfolio.delete()
        messages.success(request, 'Portofolio berhasil dihapus.')
        return redirect('technician_profile_settings')
    raise Http404


@login_required
def create_booking(request, technician_id=None):
    if not request.user.is_customer():
        messages.error(request, 'Hanya pelanggan dapat membuat pesanan.')
        return redirect('dashboard')
    technician = get_object_or_404(TechnicianProfile, pk=technician_id, verification_status='VERIFIED') if technician_id else None
    form = BookingForm(request.POST or None, request.FILES or None, user=request.user)
    if technician:
        form.initial['technician'] = technician
    if request.GET.get('service'):
        form.initial['service'] = request.GET.get('service')
    if request.GET.get('address'):
        form.initial['address'] = request.GET.get('address')

    from .models import TechnicianService
    from .services import apply_service_snapshot, notify, validate_technician_schedule
    selected_tech_services = (
        TechnicianService.objects.filter(
            technician=technician,
            is_active=True,
            service__is_active=True,
        ).select_related('service')
        if technician else TechnicianService.objects.none()
    )

    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            locked_technician = TechnicianProfile.objects.select_for_update().select_related('user').get(
                pk=form.cleaned_data['technician'].pk,
            )
            scheduled_at = form.cleaned_data['scheduled_at']
            duration = form.cleaned_data['duration_minutes']
            schedule_error = validate_technician_schedule(
                locked_technician,
                scheduled_at,
                duration,
                lock_bookings=True,
            )
            if schedule_error:
                messages.error(request, schedule_error)
                return redirect('create_booking')

            booking = form.save(commit=False)
            booking.customer = request.user
            booking.technician = locked_technician
            booking.status = Booking.Status.REQUESTED
            tech_service = TechnicianService.objects.filter(
                technician=locked_technician,
                service=booking.service,
                is_active=True,
            ).first()
            apply_service_snapshot(booking, tech_service)
            booking.save()
            BookingStatusLog.objects.create(
                booking=booking,
                status=booking.status,
                changed_by=request.user,
                note='Permintaan layanan dibuat.',
            )
            notify(
                locked_technician.user,
                'Permintaan layanan baru',
                f'Anda menerima permintaan untuk {booking.service.name} ({booking.short_code}).',
                f'/bookings/{booking.public_code}/',
            )
            notify(
                request.user,
                'Booking dikirim',
                f'Permintaan {booking.service.name} ({booking.short_code}) menunggu konfirmasi teknisi.',
                f'/bookings/{booking.public_code}/',
            )
        messages.success(request, 'Permintaan layanan berhasil dikirim.')
        return redirect('booking_detail', public_code=booking.public_code)
    return render(request, 'marketplace/booking_form.html', {
        'form': form,
        'technician': technician,
        'selected_tech_services': selected_tech_services,
        'rebook_code': request.GET.get('rebook', ''),
    })


def _build_booking_timeline(booking):
    logs = list(booking.status_logs.order_by('created_at'))
    logged_statuses = {log.status for log in logs}
    has_approved_quote = booking.quotations.filter(status='APPROVED').exists()
    has_verified_payment = hasattr(booking, 'payment') and booking.payment.status == 'VERIFIED'

    stages = [
        {
            'label': 'Booking dikirim',
            'done': True,
            'detail': booking.created_at.strftime('%d %b %Y, %H:%M'),
        },
        {
            'label': 'Diterima teknisi',
            'done': 'ACCEPTED' in logged_statuses or booking.status in (
                'ACCEPTED', 'RESCHEDULED', 'TECHNICIAN_ON_THE_WAY', 'ARRIVED',
                'INSPECTION', 'QUOTATION_SUBMITTED', 'CUSTOMER_APPROVED',
                'IN_PROGRESS', 'COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT', 'REVIEWED',
            ),
            'detail': 'Menunggu konfirmasi teknisi' if booking.status == 'REQUESTED' else '',
        },
        {
            'label': 'Harga disetujui',
            'done': has_approved_quote or booking.status in ('CUSTOMER_APPROVED', 'IN_PROGRESS', 'COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT', 'REVIEWED'),
            'detail': booking.price_snapshot_summary(),
        },
        {
            'label': 'Pekerjaan dimulai',
            'done': 'IN_PROGRESS' in logged_statuses or booking.status in ('IN_PROGRESS', 'COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT', 'REVIEWED'),
            'detail': '',
        },
        {
            'label': 'Pekerjaan selesai',
            'done': 'COMPLETED' in logged_statuses or booking.status in ('COMPLETED', 'CUSTOMER_CONFIRMED', 'PAYMENT_SETTLEMENT', 'REVIEWED'),
            'detail': '',
        },
        {
            'label': 'Pembayaran terverifikasi',
            'done': has_verified_payment,
            'detail': booking.payment.get_status_display() if hasattr(booking, 'payment') else 'Belum dibayar',
        },
        {
            'label': 'Konfirmasi pelanggan',
            'done': 'CUSTOMER_CONFIRMED' in logged_statuses or booking.status in ('CUSTOMER_CONFIRMED', 'REVIEWED'),
            'detail': '',
        },
    ]
    return stages


@login_required
def booking_detail(request, public_code):
    booking = get_object_or_404(
        Booking.objects.select_related(
            'customer', 'technician', 'technician__user', 'service', 'address', 'cancelled_by', 'reschedule_requested_by',
        ),
        public_code=public_code,
    )
    is_customer = booking.customer_id == request.user.id
    is_tech = hasattr(request.user, 'technician_profile') and booking.technician_id == request.user.technician_profile.id
    allowed = request.user.is_admin() or is_customer or is_tech
    if not allowed:
        raise Http404

    from .utils.whatsapp import get_booking_whatsapp_context
    if request.user.is_admin():
        wa_cust_ctx = get_booking_whatsapp_context(request.user, booking, target_role='customer')
        wa_tech_ctx = get_booking_whatsapp_context(request.user, booking, target_role='technician')
        can_whatsapp = wa_cust_ctx['allowed'] or wa_tech_ctx['allowed']
        whatsapp_target_label = ''
        whatsapp_unavailable_reason = ''
        whatsapp_missing_phone = False
        whatsapp_preview_message = wa_cust_ctx.get('message') or wa_tech_ctx.get('message', '')
    else:
        wa_cust_ctx = {'allowed': False, 'missing_phone': False}
        wa_tech_ctx = {'allowed': False, 'missing_phone': False}
        wa_ctx = get_booking_whatsapp_context(request.user, booking)
        can_whatsapp = wa_ctx['allowed']
        whatsapp_target_label = wa_ctx.get('label', '')
        whatsapp_unavailable_reason = '' if can_whatsapp else wa_ctx.get('reason', '')
        whatsapp_missing_phone = wa_ctx.get('missing_phone', False)
        whatsapp_preview_message = wa_ctx.get('message', '')

    warranty = getattr(booking, 'warranty', None)
    warranty_active = bool(warranty and timezone.now() <= warranty.expires_at)
    reschedule_can_respond = (
        booking.reschedule_status == 'PENDING'
        and booking.proposed_scheduled_at is not None
        and booking.reschedule_requested_by_id != request.user.id
        and (is_customer or is_tech)
    )
    return render(request, 'marketplace/booking_detail.html', {
        'booking': booking,
        'can_whatsapp': can_whatsapp,
        'whatsapp_target_label': whatsapp_target_label,
        'whatsapp_unavailable_reason': whatsapp_unavailable_reason,
        'whatsapp_missing_phone': whatsapp_missing_phone,
        'whatsapp_preview_message': whatsapp_preview_message,
        'wa_admin_customer_ok': wa_cust_ctx['allowed'],
        'wa_admin_customer_missing': wa_cust_ctx.get('missing_phone', False),
        'wa_admin_tech_ok': wa_tech_ctx['allowed'],
        'wa_admin_tech_missing': wa_tech_ctx.get('missing_phone', False),
        'is_booking_customer': is_customer,
        'is_booking_technician': is_tech,
        'timeline_stages': _build_booking_timeline(booking),
        'warranty': warranty,
        'warranty_active': warranty_active,
        'reschedule_can_respond': reschedule_can_respond,
    })


@login_required
def booking_list(request):
    if request.user.is_admin():
        bookings = Booking.objects.select_related('customer', 'technician', 'technician__user', 'service').all()
    elif request.user.is_technician():
        bookings = Booking.objects.select_related('customer', 'technician', 'technician__user', 'service').filter(technician=request.user.technician_profile)
    else:
        bookings = Booking.objects.select_related('customer', 'technician', 'technician__user', 'service').filter(customer=request.user)

    status_filter = request.GET.get('status', '').strip()
    search_query = request.GET.get('q', '').strip()
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    if search_query:
        bookings = bookings.filter(
            Q(public_code__icontains=search_query)
            | Q(service__name__icontains=search_query)
            | Q(customer__username__icontains=search_query)
            | Q(technician__display_name__icontains=search_query)
        )

    page_obj = Paginator(bookings, 12).get_page(request.GET.get('page'))
    from .utils.whatsapp import attach_booking_whatsapp_flags
    annotated = attach_booking_whatsapp_flags(page_obj.object_list, request.user)
    return render(request, 'marketplace/booking_list.html', {
        'bookings': annotated,
        'page_obj': page_obj,
        'status_choices': Booking.Status.choices,
    })


@login_required
def reschedule_booking(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if request.method != 'POST':
        return redirect('booking_detail', public_code=public_code)
    if not request.user.is_technician() or not hasattr(request.user, 'technician_profile') or booking.technician_id != request.user.technician_profile.id:
        raise Http404
    raw_schedule = request.POST.get('scheduled_at', '').strip()
    if not raw_schedule:
        messages.error(request, 'Tanggal dan waktu baru wajib diisi.')
        return redirect('booking_detail', public_code=public_code)
    try:
        new_schedule = datetime.fromisoformat(raw_schedule)
        if timezone.is_naive(new_schedule):
            new_schedule = timezone.make_aware(new_schedule, timezone.get_current_timezone())
    except (TypeError, ValueError):
        messages.error(request, 'Format jadwal tidak valid.')
        return redirect('booking_detail', public_code=public_code)
    if new_schedule <= timezone.now() + timedelta(minutes=30):
        messages.error(request, 'Jadwal baru harus minimal 30 menit dari sekarang.')
        return redirect('booking_detail', public_code=public_code)
    conflict_start = new_schedule
    conflict_end = new_schedule + timedelta(minutes=booking.duration_minutes)
    conflicts = Booking.objects.select_for_update().filter(
        technician=booking.technician,
        scheduled_at__lt=conflict_end,
    ).exclude(pk=booking.pk).exclude(status__in=['CANCELLED', 'REJECTED', 'REFUNDED'])
    has_conflict = any(
        existing.scheduled_at + timedelta(minutes=existing.duration_minutes) > conflict_start
        for existing in conflicts
    )
    if has_conflict:
        messages.error(request, 'Jadwal benturan dengan booking lain.')
        return redirect('booking_detail', public_code=public_code)
    with transaction.atomic():
        booking = Booking.objects.select_for_update().select_related('technician').get(pk=booking.pk)
        conflicts = Booking.objects.select_for_update().filter(
            technician=booking.technician,
            scheduled_at__lt=conflict_end,
        ).exclude(pk=booking.pk).exclude(status__in=['CANCELLED', 'REJECTED', 'REFUNDED'])
        has_conflict = any(
            existing.scheduled_at + timedelta(minutes=existing.duration_minutes) > conflict_start
            for existing in conflicts
        )
        if has_conflict:
            messages.error(request, 'Jadwal benturan dengan booking lain.')
            return redirect('booking_detail', public_code=public_code)
        booking.scheduled_at = new_schedule
        booking.save(update_fields=['scheduled_at', 'updated_at'])
        transition_booking(
            booking,
            request.user,
            'RESCHEDULED',
            f'Jadwal diubah menjadi {timezone.localtime(new_schedule).strftime("%d-%m-%Y %H:%M")}.',
        )
    messages.success(request, 'Jadwal booking diperbarui.')
    return redirect('booking_detail', public_code=public_code)


TRANSITIONS = {
    'ACCEPTED': (Booking.Status.REQUESTED, Booking.Status.WAITING_TECHNICIAN),
    'REJECTED': (Booking.Status.REQUESTED, Booking.Status.WAITING_TECHNICIAN),
    'TECHNICIAN_ON_THE_WAY': (Booking.Status.ACCEPTED,),
    'ARRIVED': (Booking.Status.TECHNICIAN_ON_THE_WAY,),
    'INSPECTION': (Booking.Status.ARRIVED,),
    'QUOTATION_SUBMITTED': (Booking.Status.INSPECTION,),
    'IN_PROGRESS': (Booking.Status.CUSTOMER_APPROVED,),
    'COMPLETED': (Booking.Status.IN_PROGRESS,),
    'CUSTOMER_CONFIRMED': (Booking.Status.COMPLETED,),
    'PAYMENT_SETTLEMENT': (Booking.Status.CUSTOMER_CONFIRMED,),
}


@login_required
def change_booking_status(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if request.method != 'POST':
        return redirect('booking_detail', public_code=public_code)
    target = request.POST.get('status')
    note = request.POST.get('note', '').strip()
    try:
        transition_booking(booking, request.user, target, note)
    except (ValueError, PermissionError) as exc:
        messages.error(request, str(exc))
        return redirect('booking_detail', public_code=public_code)
    messages.success(request, 'Status pesanan diperbarui.')
    return redirect('booking_detail', public_code=public_code)


@login_required
def quotation_create(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if not request.user.is_technician() or booking.technician_id != request.user.technician_profile.id:
        messages.error(request, 'Anda tidak memiliki izin mengirim quotation untuk pesanan ini.')
        return redirect('booking_detail', public_code=public_code)
    if booking.status != Booking.Status.INSPECTION:
        messages.error(request, 'Quotation hanya dapat dikirim pada tahap pemeriksaan.')
        return redirect('booking_detail', public_code=public_code)
    if booking.quotations.filter(status__in=['DRAFT', 'SUBMITTED']).exists():
        messages.error(request, 'Masih ada quotation aktif yang perlu diputuskan.')
        return redirect('booking_detail', public_code=public_code)
    ItemFormSet = inlineformset_factory(
        Quotation,
        QuotationItem,
        form=QuotationItemForm,
        extra=1,
        can_delete=False,
        min_num=0,
        validate_min=False,
    )
    form = QuotationForm(request.POST or None)
    formset = ItemFormSet(request.POST or None, prefix='items')
    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            booking = Booking.objects.select_for_update().select_related('technician').get(pk=booking.pk)
            if booking.status != Booking.Status.INSPECTION:
                messages.error(request, 'Quotation hanya dapat dikirim pada tahap pemeriksaan.')
                return redirect('booking_detail', public_code=public_code)
            if booking.quotations.filter(status__in=['DRAFT', 'SUBMITTED']).exists():
                messages.error(request, 'Masih ada quotation aktif yang perlu diputuskan.')
                return redirect('booking_detail', public_code=public_code)
            quotation = form.save(commit=False)
            quotation.booking = booking
            quotation.technician = booking.technician
            latest_version = booking.quotations.aggregate(latest=Max('version'))['latest'] or 0
            quotation.version = latest_version + 1
            quotation.status = 'SUBMITTED'
            quotation.submitted_at = timezone.now()
            quotation.save()
            formset.instance = quotation
            formset.save()
            transition_booking(
                booking,
                request.user,
                'QUOTATION_SUBMITTED',
                'Quotation terkirim.',
            )
            notify = Notification.objects.create
            notify(
                user=booking.customer,
                title='Quotation diterima',
                message=f'Teknisi mengirim quotation senilai Rp {quotation.total:,.0f}.',
                link=f'/bookings/{booking.public_code}/',
            )
        messages.success(request, 'Quotation berhasil dikirim.')
        return redirect('booking_detail', public_code=public_code)
    return render(request, 'marketplace/quotation_form.html', {
        'form': form,
        'formset': formset,
        'booking': booking,
    })


@login_required
def quotation_decision(request, public_code, quotation_id):
    decision = request.POST.get('decision')
    revision_note = request.POST.get('revision_note', '').strip()
    with transaction.atomic():
        booking = Booking.objects.select_for_update().select_related('technician').get(public_code=public_code)
        quotation = Quotation.objects.select_for_update().select_related('technician').get(
            pk=quotation_id,
            booking=booking,
        )
        if booking.customer_id != request.user.id:
            messages.error(request, 'Hanya pelanggan pemesan yang dapat memutuskan quotation.')
            return redirect('booking_detail', public_code=public_code)
        if quotation.status != 'SUBMITTED':
            messages.error(request, 'Quotation tidak lagi dapat diproses.')
            return redirect('booking_detail', public_code=public_code)
        if booking.status != Booking.Status.QUOTATION_SUBMITTED:
            messages.error(request, 'Status booking tidak memungkinkan keputusan quotation.')
            return redirect('booking_detail', public_code=public_code)
        latest_version = booking.quotations.aggregate(latest=Max('version'))['latest']
        if quotation.version != latest_version:
            messages.error(request, 'Hanya versi quotation terbaru yang dapat diputuskan.')
            return redirect('booking_detail', public_code=public_code)
        if quotation.expires_at and quotation.expires_at <= timezone.now():
            messages.error(request, 'Masa berlaku quotation telah berakhir.')
            return redirect('booking_detail', public_code=public_code)
        if decision == 'approve':
            quotation.status = 'APPROVED'
            quotation.save(update_fields=['status'])
            transition_booking(
                booking,
                request.user,
                'CUSTOMER_APPROVED',
                'Quotation disetujui pelanggan.',
            )
            Notification.objects.create(
                user=quotation.technician.user,
                title='Quotation disetujui',
                message=f'Pelanggan menyetujui quotation untuk booking {booking.public_code}.',
                link=f'/bookings/{booking.public_code}/',
            )
        elif decision == 'revision':
            if not revision_note:
                messages.error(request, 'Catatan revisi wajib diisi.')
                return redirect('booking_detail', public_code=public_code)
            quotation.status = 'REVISION_REQUESTED'
            quotation.revision_note = revision_note
            quotation.save(update_fields=['status', 'revision_note'])
            booking.status = Booking.Status.INSPECTION
            booking.save(update_fields=['status', 'updated_at'])
            BookingStatusLog.objects.create(
                booking=booking,
                status=Booking.Status.INSPECTION,
                changed_by=request.user,
                note='Revisi quotation diminta.',
            )
            Notification.objects.create(
                user=quotation.technician.user,
                title='Revisi quotation diminta',
                message=revision_note,
                link=f'/bookings/{booking.public_code}/',
            )
        elif decision == 'reject':
            quotation.status = 'REJECTED'
            quotation.revision_note = revision_note
            quotation.save(update_fields=['status', 'revision_note'])
            Notification.objects.create(
                user=quotation.technician.user,
                title='Quotation ditolak',
                message=revision_note or 'Pelanggan menolak quotation.',
                link=f'/bookings/{booking.public_code}/',
            )
        else:
            messages.error(request, 'Keputusan tidak valid.')
            return redirect('booking_detail', public_code=public_code)
    messages.success(request, 'Keputusan quotation berhasil disimpan.')
    return redirect('booking_detail', public_code=public_code)


@login_required
def payment_create(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if booking.customer_id != request.user.id:
        messages.error(request, 'Hanya pelanggan pemesan yang dapat membayar.')
        return redirect('booking_detail', public_code=public_code)
    if hasattr(booking, 'payment') and booking.payment.status in ('PROOF_SUBMITTED', 'VERIFIED'):
        messages.info(request, 'Bukti pembayaran sudah diproses.')
        return redirect('booking_detail', public_code=public_code)
    approved = booking.quotations.filter(status='APPROVED').order_by('-version').first()
    if not approved:
        messages.error(request, 'Quotation harus disetujui terlebih dahulu.')
        return redirect('booking_detail', public_code=public_code)
    form = PaymentForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            booking_locked = Booking.objects.select_for_update().select_related('customer', 'technician').get(pk=booking.pk)
            payment, created = Payment.objects.select_for_update().get_or_create(
                booking=booking_locked,
                defaults={
                    'customer': booking_locked.customer,
                    'transaction_code': f'PAY-{__import__("uuid").uuid4().hex[:16].upper()}',
                    'amount': Decimal('0.00'),
                },
            )
            if payment.status in ('PROOF_SUBMITTED', 'VERIFIED'):
                messages.info(request, 'Bukti pembayaran sudah diproses.')
                return redirect('booking_detail', public_code=public_code)

            snapshot = calculate_payment_snapshot(approved)
            quotation_amount = snapshot['quotation_amount']
            service_fee = snapshot['service_fee_amount']
            commission_rate = snapshot['commission_rate']
            commission_amount = snapshot['commission_amount']
            technician_net = snapshot['technician_net_amount']
            payment.customer = booking_locked.customer
            payment.amount = quotation_amount + service_fee
            payment.quotation_amount = quotation_amount
            payment.service_fee_amount = service_fee
            payment.commission_rate = commission_rate
            payment.commission_amount = commission_amount
            payment.technician_net_amount = technician_net
            payment.method = form.cleaned_data['method']
            payment.proof = form.cleaned_data['proof']
            payment.status = 'PROOF_SUBMITTED'
            payment.submitted_at = timezone.now()
            payment.rejection_note = ''
            payment.save()
            PaymentVerificationLog.objects.create(
                payment=payment,
                action='SUBMITTED',
                actor=request.user,
                note='Bukti pembayaran dikirim pelanggan.',
            )
            Notification.objects.create(
                user=booking_locked.customer,
                title='Bukti pembayaran dikirim',
                message=f'Bukti untuk transaksi {payment.transaction_code} menunggu verifikasi admin.',
                link=f'/payments/{payment.pk}/',
            )
            for admin_user in get_user_model().objects.filter(role='ADMIN', is_active=True):
                Notification.objects.create(
                    user=admin_user,
                    title='Bukti pembayaran perlu diverifikasi',
                    message=f'Transaksi {payment.transaction_code} menunggu verifikasi.',
                    link=f'/payments/{payment.pk}/',
                )
        messages.success(request, 'Bukti pembayaran dikirim untuk verifikasi.')
        return redirect('booking_detail', public_code=public_code)
    account = PaymentAccount.objects.filter(is_active=True).first()
    quotation_amount = approved.total
    return render(request, 'marketplace/payment_form.html', {
        'form': form,
        'booking': booking,
        'quotation_amount': quotation_amount,
        'service_fee': Decimal('5000.00'),
        'amount': quotation_amount + Decimal('5000.00'),
        'account': account,
    })


@login_required
def add_review(request, public_code):
    with transaction.atomic():
        booking = Booking.objects.select_for_update().select_related('technician', 'customer').get(public_code=public_code)
        if booking.customer_id != request.user.id:
            raise Http404
        if booking.status != Booking.Status.CUSTOMER_CONFIRMED:
            messages.error(request, 'Ulasan hanya dapat diberikan setelah pekerjaan dikonfirmasi.')
            return redirect('booking_detail', public_code=public_code)
        if hasattr(booking, 'review'):
            messages.info(request, 'Pesanan ini sudah memiliki ulasan.')
            return redirect('booking_detail', public_code=public_code)
        form = ReviewForm(request.POST or None)
        if request.method == 'POST' and form.is_valid():
            review = form.save(commit=False)
            review.booking = booking
            review.customer = request.user
            review.technician = booking.technician
            review.save()
            booking.status = Booking.Status.REVIEWED
            booking.save(update_fields=['status', 'updated_at'])
            average = Review.objects.filter(
                technician=booking.technician,
                is_hidden=False,
            ).aggregate(value=Avg('rating'))['value']
            if average is not None:
                booking.technician.rating_average = Decimal(str(average)).quantize(Decimal('0.01'))
                booking.technician.save(update_fields=['rating_average'])
            Notification.objects.create(
                user=booking.technician.user,
                title='Ulasan baru diterima',
                message=f'Pelanggan memberikan rating {review.rating}/5 untuk {booking.service.name}.',
                link=f'/technicians/{booking.technician.pk}/',
            )
            messages.success(request, 'Terima kasih, ulasan Anda telah tersimpan.')
            return redirect('booking_detail', public_code=public_code)
    return render(request, 'marketplace/review_form.html', {'form': form, 'booking': booking})


@login_required
def review_list(request):
    if request.user.is_admin():
        reviews = Review.objects.all()
    elif request.user.is_technician():
        reviews = Review.objects.filter(technician=request.user.technician_profile)
    elif request.user.is_customer():
        reviews = Review.objects.filter(customer=request.user)
    else:
        reviews = Review.objects.none()
    if request.GET.get('hidden') == '1':
        reviews = reviews.filter(is_hidden=True)
    elif request.GET.get('hidden') == '0':
        reviews = reviews.filter(is_hidden=False)
    search = request.GET.get('q')
    if search:
        reviews = reviews.filter(
            Q(comment__icontains=search)
            | Q(customer__username__icontains=search)
            | Q(technician__display_name__icontains=search)
        )
    reviews = reviews.select_related(
        'booking', 'customer', 'technician', 'moderated_by',
    ).order_by('-created_at')
    page = Paginator(reviews, 12).get_page(request.GET.get('page'))
    return render(request, 'marketplace/review_list.html', {
        'reviews': page,
        'page_obj': page,
    })


@login_required
def review_moderate(request, pk):
    review = get_object_or_404(Review.objects.select_related('technician'), pk=pk)
    if not request.user.is_admin():
        raise Http404
    action = request.POST.get('action')
    note = request.POST.get('note', '').strip()
    if request.method != 'POST' or action not in ('hide', 'show'):
        return redirect('review_list')
    with transaction.atomic():
        review = Review.objects.select_for_update().select_related('technician').get(pk=pk)
        review.is_hidden = action == 'hide'
        review.moderation_note = note
        review.moderated_by = request.user
        review.moderated_at = timezone.now()
        review.save(update_fields=[
            'is_hidden', 'moderation_note', 'moderated_by', 'moderated_at',
        ])
        ReviewModerationLog.objects.create(
            review=review,
            actor=request.user,
            action='HIDDEN' if action == 'hide' else 'VISIBLE',
            note=note,
        )
        average = Review.objects.filter(
            technician=review.technician,
            is_hidden=False,
        ).aggregate(value=Avg('rating'))['value']
        review.technician.rating_average = (
            Decimal(str(average)).quantize(Decimal('0.01'))
            if average is not None
            else Decimal('0.00')
        )
        review.technician.save(update_fields=['rating_average'])
    messages.success(request, 'Moderasi review diperbarui.')
    return redirect('review_list')


@login_required
def toggle_favorite(request, technician_id):
    if not request.user.is_customer():
        return redirect('dashboard')
    technician = get_object_or_404(TechnicianProfile, pk=technician_id)
    favorite = Favorite.objects.filter(customer=request.user, technician=technician)
    if favorite.exists():
        favorite.delete()
        messages.info(request, 'Teknisi dihapus dari favorit.')
    else:
        Favorite.objects.create(customer=request.user, technician=technician)
        messages.success(request, 'Teknisi ditambahkan ke favorit.')
    return redirect('technician_detail', pk=technician_id)


@login_required
def complaint_create(request, public_code):
    booking = get_object_or_404(Booking, public_code=public_code)
    if booking.customer_id != request.user.id:
        raise Http404
    warranty = getattr(booking, 'warranty', None)
    warranty_active = bool(warranty and timezone.now() <= warranty.expires_at)
    form = ComplaintForm(request.POST or None)
    evidence_form = ComplaintEvidenceForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid() and evidence_form.is_valid():
        is_warranty_claim = form.cleaned_data.get('is_warranty_claim', False)
        if is_warranty_claim and not warranty_active:
            form.add_error('is_warranty_claim', 'Garansi layanan tidak tersedia atau masa garansi sudah berakhir.')
            return render(request, 'marketplace/complaint_form.html', {
                'form': form,
                'evidence_form': evidence_form,
                'booking': booking,
                'warranty': warranty,
                'warranty_active': warranty_active,
            })
        with transaction.atomic():
            booking = Booking.objects.select_for_update().select_related('technician', 'technician__user').get(pk=booking.pk)
            complaint = form.save(commit=False)
            complaint.booking = booking
            complaint.customer = request.user
            complaint.status = 'OPEN'
            complaint.is_warranty_claim = is_warranty_claim
            if is_warranty_claim and warranty:
                complaint.warranty = warranty
            complaint.save()
            ComplaintStatusLog.objects.create(
                complaint=complaint,
                status='OPEN',
                actor=request.user,
                note='Klaim garansi diajukan pelanggan.' if is_warranty_claim else 'Keluhan diajukan pelanggan.',
            )
            evidence = evidence_form.cleaned_data.get('evidence')
            if evidence:
                ComplaintEvidence.objects.create(
                    complaint=complaint,
                    uploaded_by=request.user,
                    file=evidence,
                )
            Notification.objects.create(
                user=booking.technician.user,
                title='Keluhan baru diterima',
                message=f'Pelanggan mengajukan keluhan untuk {booking.short_code}: {complaint.subject}',
                link=f'/complaints/{complaint.pk}/',
            )
            for admin_user in get_user_model().objects.filter(role='ADMIN', is_active=True):
                Notification.objects.create(
                    user=admin_user,
                    title='Pengaduan baru perlu ditinjau',
                    message=f'Keluhan "{complaint.subject}" pada booking {booking.short_code}.',
                    link=f'/complaints/{complaint.pk}/',
                )
        messages.success(request, 'Pengaduan berhasil dikirim.')
        return redirect('booking_detail', public_code=public_code)
    return render(request, 'marketplace/complaint_form.html', {
        'form': form,
        'evidence_form': evidence_form,
        'booking': booking,
        'warranty': warranty,
        'warranty_active': warranty_active,
    })


@login_required
def complaint_list(request):
    if request.user.is_admin():
        complaints = Complaint.objects.all()
    elif request.user.is_technician():
        complaints = Complaint.objects.filter(
            booking__technician=request.user.technician_profile,
        )
    elif request.user.is_customer():
        complaints = Complaint.objects.filter(customer=request.user)
    else:
        complaints = Complaint.objects.none()
    status = request.GET.get('status')
    if status:
        complaints = complaints.filter(status=status)
    search = request.GET.get('q')
    if search:
        complaints = complaints.filter(
            Q(subject__icontains=search)
            | Q(description__icontains=search)
        )
    complaints = complaints.select_related(
        'booking', 'customer', 'booking__technician',
    ).order_by('-created_at')
    page = Paginator(complaints, 12).get_page(request.GET.get('page'))
    return render(request, 'marketplace/complaint_list.html', {
        'complaints': page,
        'page_obj': page,
    })


@login_required
def complaint_detail(request, pk):
    complaint = get_object_or_404(
        Complaint.objects.select_related('booking', 'customer', 'booking__technician'),
        pk=pk,
    )
    allowed = (
        request.user.is_admin()
        or complaint.customer_id == request.user.id
        or (
            request.user.is_technician()
            and hasattr(request.user, 'technician_profile')
            and complaint.booking.technician_id == request.user.technician_profile.id
        )
    )
    if not allowed:
        raise Http404
    return render(request, 'marketplace/complaint_detail.html', {'complaint': complaint})


@login_required
def complaint_technician_response(request, pk):
    complaint = get_object_or_404(Complaint.objects.select_related('booking'), pk=pk)
    if not request.user.is_technician() or not hasattr(request.user, 'technician_profile') or complaint.booking.technician_id != request.user.technician_profile.id:
        raise Http404
    if complaint.status in ('RESOLVED', 'REJECTED', 'CLOSED'):
        messages.info(request, 'Keluhan sudah ditutup.')
        return redirect('complaint_detail', pk=pk)
    form = TechnicianComplaintResponseForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            complaint = Complaint.objects.select_for_update().get(pk=pk)
            complaint.technician_response = form.cleaned_data['response']
            complaint.status = 'UNDER_REVIEW'
            complaint.save(update_fields=['technician_response', 'status'])
            ComplaintStatusLog.objects.create(
                complaint=complaint,
                status='UNDER_REVIEW',
                actor=request.user,
                note=complaint.technician_response,
            )
        Notification.objects.create(
            user=complaint.customer,
            title='Teknisi menanggapi keluhan',
            message=complaint.technician_response,
            link=f'/complaints/{complaint.pk}/',
        )
        messages.success(request, 'Tanggapan teknisi tersimpan.')
        return redirect('complaint_detail', pk=pk)
    return render(request, 'marketplace/complaint_response.html', {'complaint': complaint, 'form': form})


@login_required
def complaint_decision(request, pk):
    complaint = get_object_or_404(Complaint.objects.select_related('booking'), pk=pk)
    if not request.user.is_admin():
        raise Http404
    if complaint.status in ('RESOLVED', 'REJECTED', 'CLOSED'):
        messages.info(request, 'Keputusan akhir sudah ditetapkan.')
        return redirect('complaint_detail', pk=pk)
    form = ComplaintDecisionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            complaint = Complaint.objects.select_for_update().get(pk=pk)
            status = form.cleaned_data['status']
            decision = form.cleaned_data['decision'].strip()
            if status not in ('UNDER_REVIEW', 'RESOLVED', 'REJECTED', 'CLOSED'):
                raise Http404
            complaint.status = status
            complaint.admin_decision = decision
            complaint.decided_by = request.user
            complaint.resolved_at = timezone.now() if status in ('RESOLVED', 'REJECTED', 'CLOSED') else None
            if status in ('RESOLVED', 'REJECTED', 'CLOSED'):
                complaint.resolution = decision
            complaint.save(update_fields=[
                'status', 'admin_decision', 'decided_by',
                'resolved_at', 'resolution',
            ])
            ComplaintStatusLog.objects.create(
                complaint=complaint,
                status=status,
                actor=request.user,
                note=decision,
            )
        Notification.objects.create(
            user=complaint.customer,
            title='Keluhan diperbarui',
            message=f'Status keluhan: {complaint.get_status_display()}',
            link=f'/complaints/{complaint.pk}/',
        )
        if hasattr(complaint.booking, 'technician'):
            Notification.objects.create(
                user=complaint.booking.technician.user,
                title='Keluhan diperbarui',
                message=f'Status keluhan: {complaint.get_status_display()}',
                link=f'/complaints/{complaint.pk}/',
            )
        messages.success(request, 'Keputusan keluhan tersimpan.')
        return redirect('complaint_detail', pk=pk)
    return render(request, 'marketplace/complaint_decision.html', {'complaint': complaint, 'form': form})


@login_required
def complaint_evidence(request, evidence_id):
    evidence = get_object_or_404(
        ComplaintEvidence.objects.select_related('complaint', 'complaint__booking'),
        pk=evidence_id,
    )
    complaint = evidence.complaint
    allowed = (
        request.user.is_admin()
        or complaint.customer_id == request.user.id
        or (
            request.user.is_technician()
            and hasattr(request.user, 'technician_profile')
            and complaint.booking.technician_id == request.user.technician_profile.id
        )
    )
    if not allowed:
        raise Http404
    return FileResponse(evidence.file.open('rb'), as_attachment=True)
