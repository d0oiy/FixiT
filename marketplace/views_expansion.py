from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import TechnicianProfile
from marketplace.utils.whatsapp import generate_booking_whatsapp_url, get_booking_whatsapp_context
from .forms import (
    TechnicianServiceForm,
    TechnicianUnavailableDateForm,
    TechnicianWorkingHoursForm,
)
from .models import (
    Booking,
    BookingStatusLog,
    Favorite,
    Notification,
    Service,
    TechnicianService,
    TechnicianUnavailableDate,
    TechnicianWorkingHours,
)
from .services import notify, validate_technician_schedule


def _require_technician(request):
    if not request.user.is_technician() or not hasattr(request.user, 'technician_profile'):
        raise Http404
    return request.user.technician_profile


@login_required
def technician_pricing_list(request):
    profile = _require_technician(request)
    items = TechnicianService.objects.filter(technician=profile).select_related(
        'service', 'service__category',
    ).order_by('service__category__name', 'service__name')
    form = TechnicianServiceForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        service = form.cleaned_data['service']
        instance, _ = TechnicianService.objects.get_or_create(
            technician=profile,
            service=service,
        )
        form = TechnicianServiceForm(request.POST, instance=instance)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.technician = profile
            obj.clean()
            obj.save()
            messages.success(request, f'Harga dan cakupan layanan "{service.name}" berhasil disimpan.')
            return redirect('technician_pricing_list')
    return render(request, 'marketplace/technician_pricing.html', {
        'profile': profile,
        'items': items,
        'form': form,
    })


@login_required
def technician_pricing_edit(request, pk):
    profile = _require_technician(request)
    item = get_object_or_404(TechnicianService, pk=pk, technician=profile)
    form = TechnicianServiceForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.technician = profile
        obj.clean()
        obj.save()
        messages.success(request, f'Pengaturan harga "{obj.service.name}" diperbarui.')
        return redirect('technician_pricing_list')
    return render(request, 'marketplace/technician_pricing_edit.html', {
        'profile': profile,
        'item': item,
        'form': form,
    })


@login_required
def technician_pricing_toggle(request, pk):
    profile = _require_technician(request)
    if request.method != 'POST':
        return redirect('technician_pricing_list')
    item = get_object_or_404(TechnicianService, pk=pk, technician=profile)
    item.is_active = not item.is_active
    item.save(update_fields=['is_active'])
    messages.success(
        request,
        f'Layanan "{item.service.name}" {"diaktifkan" if item.is_active else "dinonaktifkan"}.',
    )
    return redirect('technician_pricing_list')


@login_required
def technician_availability_settings(request):
    profile = _require_technician(request)
    hours_form = TechnicianWorkingHoursForm(prefix='hours')
    date_form = TechnicianUnavailableDateForm(prefix='date')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'save_hours':
            weekday = request.POST.get('hours-weekday')
            existing = TechnicianWorkingHours.objects.filter(
                technician=profile,
                weekday=weekday,
            ).first() if weekday is not None else None
            hours_form = TechnicianWorkingHoursForm(request.POST, instance=existing, prefix='hours')
            if hours_form.is_valid():
                obj = hours_form.save(commit=False)
                obj.technician = profile
                obj.save()
                messages.success(request, 'Jam kerja berhasil disimpan.')
                return redirect('technician_availability_settings')
        elif action == 'save_daily_limit':
            try:
                max_daily = int(request.POST.get('max_daily_bookings', profile.max_daily_bookings))
                if max_daily < 1 or max_daily > 30:
                    raise ValueError
            except (TypeError, ValueError):
                messages.error(request, 'Batas pesanan harian harus antara 1 hingga 30.')
                return redirect('technician_availability_settings')
            profile.max_daily_bookings = max_daily
            profile.is_available = request.POST.get('is_available') == 'on'
            profile.save(update_fields=['max_daily_bookings', 'is_available'])
            messages.success(request, 'Status ketersediaan dan batas harian diperbarui.')
            return redirect('technician_availability_settings')
        elif action == 'add_unavailable_date':
            date_form = TechnicianUnavailableDateForm(request.POST, prefix='date')
            if date_form.is_valid():
                target_date = date_form.cleaned_data['date']
                TechnicianUnavailableDate.objects.update_or_create(
                    technician=profile,
                    date=target_date,
                    defaults={
                        'reason_type': date_form.cleaned_data['reason_type'],
                        'note': date_form.cleaned_data['note'],
                    },
                )
                messages.success(request, 'Tanggal tidak tersedia ditambahkan ke kalender.')
                return redirect('technician_availability_settings')

    working_hours = TechnicianWorkingHours.objects.filter(technician=profile).order_by('weekday')
    unavailable_dates = TechnicianUnavailableDate.objects.filter(
        technician=profile,
        date__gte=timezone.localdate(),
    ).order_by('date')
    return render(request, 'marketplace/technician_availability.html', {
        'profile': profile,
        'working_hours': working_hours,
        'unavailable_dates': unavailable_dates,
        'hours_form': hours_form,
        'date_form': date_form,
    })


@login_required
def technician_unavailable_date_delete(request, pk):
    profile = _require_technician(request)
    if request.method != 'POST':
        return redirect('technician_availability_settings')
    item = get_object_or_404(TechnicianUnavailableDate, pk=pk, technician=profile)
    item.delete()
    messages.success(request, 'Tanggal tidak tersedia dihapus.')
    return redirect('technician_availability_settings')


@login_required
def booking_whatsapp_redirect(request, public_code):
    booking = get_object_or_404(
        Booking.objects.select_related('customer', 'technician', 'technician__user', 'service'),
        public_code=public_code,
    )
    target_role = request.GET.get('target')
    ctx = get_booking_whatsapp_context(request.user, booking, target_role=target_role)
    if not ctx['allowed']:
        is_participant = (
            request.user.is_admin()
            or (request.user.is_customer() and booking.customer_id == request.user.id)
            or (
                request.user.is_technician()
                and hasattr(request.user, 'technician_profile')
                and booking.technician_id == request.user.technician_profile.id
            )
        )
        if not is_participant:
            raise Http404
        messages.error(request, ctx['reason'])
        return redirect('booking_detail', public_code=public_code)

    return redirect(ctx['url'])


@login_required
def reschedule_propose(request, public_code):
    booking = get_object_or_404(
        Booking.objects.select_related('customer', 'technician', 'technician__user', 'service'),
        public_code=public_code,
    )
    if request.method != 'POST':
        return redirect('booking_detail', public_code=public_code)
    is_customer = request.user.is_customer() and booking.customer_id == request.user.id
    is_tech = (
        request.user.is_technician()
        and hasattr(request.user, 'technician_profile')
        and booking.technician_id == request.user.technician_profile.id
    )
    if not (is_customer or is_tech):
        raise Http404
    if booking.status not in (Booking.Status.REQUESTED, Booking.Status.ACCEPTED, Booking.Status.RESCHEDULED):
        messages.error(request, 'Jadwal tidak dapat diajukan perubahan pada status saat ini.')
        return redirect('booking_detail', public_code=public_code)

    raw_schedule = request.POST.get('scheduled_at', '').strip()
    note = request.POST.get('note', '').strip()
    try:
        new_schedule = datetime.fromisoformat(raw_schedule)
        if timezone.is_naive(new_schedule):
            new_schedule = timezone.make_aware(new_schedule, timezone.get_current_timezone())
    except (TypeError, ValueError):
        messages.error(request, 'Format jadwal baru tidak valid.')
        return redirect('booking_detail', public_code=public_code)

    if new_schedule <= timezone.now() + timedelta(minutes=30):
        messages.error(request, 'Usulan jadwal baru harus minimal 30 menit dari waktu sekarang.')
        return redirect('booking_detail', public_code=public_code)

    schedule_error = validate_technician_schedule(
        booking.technician,
        new_schedule,
        booking.duration_minutes,
        exclude_booking_id=booking.pk,
    )
    if schedule_error:
        messages.error(request, schedule_error)
        return redirect('booking_detail', public_code=public_code)

    with transaction.atomic():
        booking = Booking.objects.select_for_update().get(pk=booking.pk)
        booking.proposed_scheduled_at = new_schedule
        booking.reschedule_requested_by = request.user
        booking.reschedule_note = note
        booking.reschedule_status = 'PENDING'
        booking.save(update_fields=[
            'proposed_scheduled_at', 'reschedule_requested_by', 'reschedule_note', 'reschedule_status', 'updated_at',
        ])
        BookingStatusLog.objects.create(
            booking=booking,
            status=booking.status,
            changed_by=request.user,
            note=f'Mengusulkan jadwal baru: {timezone.localtime(new_schedule).strftime("%d-%m-%Y %H:%M")}' + (f' ({note})' if note else ''),
        )

    other_user = booking.technician.user if is_customer else booking.customer
    notify(
        other_user,
        'Usulan perubahan jadwal',
        f'Ada usulan jadwal baru untuk {booking.short_code}: {timezone.localtime(new_schedule).strftime("%d-%m-%Y %H:%M")}.',
        f'/bookings/{booking.public_code}/',
    )
    messages.success(request, 'Usulan perubahan jadwal dikirim untuk dikonfirmasi pihak lain.')
    return redirect('booking_detail', public_code=public_code)


@login_required
def reschedule_respond(request, public_code):
    booking = get_object_or_404(
        Booking.objects.select_related('customer', 'technician', 'technician__user', 'reschedule_requested_by'),
        public_code=public_code,
    )
    if request.method != 'POST':
        return redirect('booking_detail', public_code=public_code)
    is_customer = request.user.is_customer() and booking.customer_id == request.user.id
    is_tech = (
        request.user.is_technician()
        and hasattr(request.user, 'technician_profile')
        and booking.technician_id == request.user.technician_profile.id
    )
    if not (is_customer or is_tech):
        raise Http404
    if booking.reschedule_status != 'PENDING' or not booking.proposed_scheduled_at:
        messages.error(request, 'Tidak ada usulan perubahan jadwal yang menunggu konfirmasi.')
        return redirect('booking_detail', public_code=public_code)
    if booking.reschedule_requested_by_id == request.user.id:
        messages.error(request, 'Menunggu konfirmasi dari pihak lainnya.')
        return redirect('booking_detail', public_code=public_code)

    decision = request.POST.get('decision')
    proposer = booking.reschedule_requested_by
    if decision == 'accept':
        with transaction.atomic():
            booking = Booking.objects.select_for_update().select_related('technician').get(pk=booking.pk)
            schedule_error = validate_technician_schedule(
                booking.technician,
                booking.proposed_scheduled_at,
                booking.duration_minutes,
                exclude_booking_id=booking.pk,
                lock_bookings=True,
            )
            if schedule_error:
                messages.error(request, schedule_error)
                return redirect('booking_detail', public_code=public_code)
            booking.scheduled_at = booking.proposed_scheduled_at
            booking.proposed_scheduled_at = None
            booking.reschedule_status = 'ACCEPTED'
            if booking.status == Booking.Status.ACCEPTED:
                booking.status = Booking.Status.RESCHEDULED
            booking.save(update_fields=[
                'scheduled_at', 'proposed_scheduled_at', 'reschedule_status', 'status', 'updated_at',
            ])
            BookingStatusLog.objects.create(
                booking=booking,
                status=booking.status,
                changed_by=request.user,
                note=f'Usulan jadwal disetujui menjadi {timezone.localtime(booking.scheduled_at).strftime("%d-%m-%Y %H:%M")}.',
            )
        if proposer:
            notify(
                proposer,
                'Perubahan jadwal disetujui',
                f'Jadwal baru {booking.short_code} telah disetujui.',
                f'/bookings/{booking.public_code}/',
            )
        messages.success(request, 'Jadwal baru disetujui dan diperbarui.')
    elif decision == 'reject':
        with transaction.atomic():
            booking = Booking.objects.select_for_update().get(pk=booking.pk)
            booking.proposed_scheduled_at = None
            booking.reschedule_status = 'REJECTED'
            booking.save(update_fields=['proposed_scheduled_at', 'reschedule_status', 'updated_at'])
            BookingStatusLog.objects.create(
                booking=booking,
                status=booking.status,
                changed_by=request.user,
                note='Usulan perubahan jadwal ditolak.',
            )
        if proposer:
            notify(
                proposer,
                'Perubahan jadwal ditolak',
                f'Usulan perubahan jadwal untuk {booking.short_code} ditolak.',
                f'/bookings/{booking.public_code}/',
            )
        messages.info(request, 'Usulan perubahan jadwal ditolak.')
    else:
        messages.error(request, 'Keputusan tidak valid.')
    return redirect('booking_detail', public_code=public_code)


@login_required
def rebook_booking(request, public_code):
    if not request.user.is_customer():
        raise Http404
    previous = get_object_or_404(
        Booking.objects.select_related('technician', 'service', 'address'),
        public_code=public_code,
        customer=request.user,
    )
    from django.urls import reverse
    url = reverse('create_booking_for_technician', args=[previous.technician_id])
    return redirect(f'{url}?service={previous.service_id}&address={previous.address_id}&rebook={previous.public_code}')


@login_required
def favorite_list(request):
    if not request.user.is_customer():
        return redirect('dashboard')
    favorites = Favorite.objects.filter(customer=request.user).select_related(
        'technician', 'technician__user',
    ).prefetch_related('technician__offered_services__service')
    return render(request, 'marketplace/favorite_list.html', {'favorites': favorites})


def technician_compare(request):
    raw_ids = [item.strip() for item in request.GET.get('ids', '').split(',') if item.strip().isdigit()]
    service_id = request.GET.get('service')
    available_techs = TechnicianProfile.objects.filter(
        verification_status=TechnicianProfile.Verification.VERIFIED,
    ).select_related('user').annotate(review_count=Count('reviews', filter=Q(reviews__is_hidden=False)))

    if raw_ids:
        compared = list(available_techs.filter(pk__in=raw_ids[:4]))
    elif service_id:
        compared = list(available_techs.filter(offered_services__service_id=service_id, offered_services__is_active=True).distinct()[:4])
    else:
        compared = list(available_techs.filter(is_available=True).order_by('-rating_average')[:3])

    selected_service = Service.objects.filter(pk=service_id, is_active=True).first() if service_id else None
    rows = []
    for tech in compared:
        ts_qs = tech.offered_services.filter(is_active=True, service__is_active=True).select_related('service')
        if selected_service:
            ts = ts_qs.filter(service=selected_service).first()
        else:
            ts = ts_qs.first()
        rows.append({
            'technician': tech,
            'tech_service': ts,
        })

    return render(request, 'public/technician_compare.html', {
        'rows': rows,
        'services': Service.objects.filter(is_active=True).select_related('category'),
        'selected_service': selected_service,
        'all_technicians': available_techs.order_by('display_name')[:30],
    })


@login_required
def notification_list(request):
    notifications = request.user.notifications.order_by('-created_at')
    return render(request, 'marketplace/notification_list.html', {
        'notifications': notifications[:50],
    })


@login_required
def notification_mark_read(request, pk=None):
    if request.method != 'POST':
        return redirect('notification_list')
    if pk is None:
        request.user.notifications.filter(is_read=False).update(is_read=True)
        messages.success(request, 'Semua notifikasi ditandai sudah dibaca.')
        return redirect('notification_list')
    note = get_object_or_404(Notification, pk=pk, user=request.user)
    note.is_read = True
    note.save(update_fields=['is_read'])
    if note.link:
        return redirect(note.link)
    return redirect('notification_list')
