"""
URL configuration for fixit project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.contrib import admin
from django.urls import path
from django.views.static import serve
from django.http import Http404

from accounts.views import (
    address_create, admin_dashboard, customer_dashboard, dashboard,
    login_view, logout_view, register, register_customer, register_technician,
    technician_dashboard, technician_profile_settings, technician_services,
    technician_verification, technician_verification_action, technician_document,
)
from marketplace.views import (
    about, add_review, booking_detail, booking_list, categories, change_booking_status,
    complaint_create, create_booking, home, payment_create, quotation_create,
    quotation_decision, reschedule_booking, service_detail, technician_detail, technician_listing,
    toggle_favorite, technician_portfolio_create, technician_portfolio_delete, service_listing,
    job_list, job_detail, job_update, job_complete, job_confirm, job_document,
    payment_detail, payment_history, admin_payment_list, payment_verify, payment_proof,
    booking_document, technician_portfolio_document,
    review_list, review_moderate, complaint_list, complaint_detail,
    complaint_technician_response, complaint_decision, complaint_evidence,
)
from marketplace.views_expansion import (
    booking_whatsapp_redirect,
    favorite_list,
    notification_list,
    notification_mark_read,
    rebook_booking,
    reschedule_propose,
    reschedule_respond,
    technician_availability_settings,
    technician_compare,
    technician_pricing_edit,
    technician_pricing_list,
    technician_pricing_toggle,
    technician_unavailable_date_delete,
)

urlpatterns = [
    path('dashboard/admin/technicians/verification/', technician_verification, name='technician_verification'),
    path('dashboard/admin/technicians/verification/<int:profile_id>/', technician_verification_action, name='technician_verification_action'),
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('about/', about, name='about'),
    path('categories/', categories, name='categories'),
    path('services/', service_listing, name='service_listing'),
    path('services/<slug:slug>/', service_detail, name='service_detail'),
    path('technicians/', technician_listing, name='technician_listing'),
    path('technicians/compare/', technician_compare, name='technician_compare'),
    path('technicians/<int:pk>/', technician_detail, name='technician_detail'),
    path('technicians/<int:technician_id>/favorite/', toggle_favorite, name='toggle_favorite'),
    path('favorites/', favorite_list, name='favorite_list'),
    path('notifications/', notification_list, name='notification_list'),
    path('notifications/read-all/', notification_mark_read, name='notification_mark_all_read'),
    path('notifications/<int:pk>/read/', notification_mark_read, name='notification_mark_read'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('register/', register, name='register'),
    path('register/customer/', register_customer, name='register_customer'),
    path('register/technician/', register_technician, name='register_technician'),
    path('dashboard/', dashboard, name='dashboard'),
    path('dashboard/customer/', customer_dashboard, name='customer_dashboard'),
    path('dashboard/technician/', technician_dashboard, name='technician_dashboard'),
    path('dashboard/admin/', admin_dashboard, name='admin_dashboard'),
    path('profile/technician/', technician_profile_settings, name='technician_profile_settings'),
    path('profile/technician/services/', technician_services, name='technician_services'),
    path('profile/technician/pricing/', technician_pricing_list, name='technician_pricing_list'),
    path('profile/technician/pricing/<int:pk>/edit/', technician_pricing_edit, name='technician_pricing_edit'),
    path('profile/technician/pricing/<int:pk>/toggle/', technician_pricing_toggle, name='technician_pricing_toggle'),
    path('profile/technician/availability/', technician_availability_settings, name='technician_availability_settings'),
    path('profile/technician/availability/unavailable/<int:pk>/delete/', technician_unavailable_date_delete, name='technician_unavailable_date_delete'),
    path('technician-documents/<int:document_id>/', technician_document, name='technician_document'),
    path('profile/technician/portfolio/add/', technician_portfolio_create, name='technician_portfolio_create'),
    path('profile/technician/portfolio/<int:portfolio_id>/delete/', technician_portfolio_delete, name='technician_portfolio_delete'),
    path('addresses/create/', address_create, name='address_create'),
    path('bookings/', booking_list, name='booking_list'),
    path('bookings/create/', create_booking, name='create_booking'),
    path('technicians/<int:technician_id>/book/', create_booking, name='create_booking_for_technician'),
    path('bookings/<uuid:public_code>/', booking_detail, name='booking_detail'),
    path('bookings/<uuid:public_code>/whatsapp/', booking_whatsapp_redirect, name='booking_whatsapp_redirect'),
    path('bookings/<uuid:public_code>/rebook/', rebook_booking, name='rebook_booking'),
    path('bookings/<uuid:public_code>/status/', change_booking_status, name='change_booking_status'),
    path('bookings/<uuid:public_code>/reschedule/', reschedule_booking, name='reschedule_booking'),
    path('bookings/<uuid:public_code>/reschedule/propose/', reschedule_propose, name='reschedule_propose'),
    path('bookings/<uuid:public_code>/reschedule/respond/', reschedule_respond, name='reschedule_respond'),
    path('bookings/<uuid:public_code>/quotation/', quotation_create, name='quotation_create'),
    path('bookings/<uuid:public_code>/quotation/<int:quotation_id>/decision/', quotation_decision, name='quotation_decision'),
    path('bookings/<uuid:public_code>/payment/', payment_create, name='payment_create'),
    path('bookings/<uuid:public_code>/review/', add_review, name='add_review'),
    path('bookings/<uuid:public_code>/complaint/', complaint_create, name='complaint_create'),
    path('jobs/', job_list, name='job_list'),
    path('jobs/<uuid:public_code>/', job_detail, name='job_detail'),
    path('jobs/<uuid:public_code>/update/', job_update, name='job_update'),
    path('jobs/<uuid:public_code>/complete/', job_complete, name='job_complete'),
    path('jobs/<uuid:public_code>/confirm/', job_confirm, name='job_confirm'),
    path('jobs/<uuid:public_code>/updates/<int:update_id>/photo/', job_document, name='job_document'),
    path('bookings/<uuid:public_code>/photo/', booking_document, name='booking_document'),
    path('portfolio/<int:portfolio_id>/photo/', technician_portfolio_document, name='technician_portfolio_document'),
    path('payments/', payment_history, name='payment_history'),
    path('payments/<int:pk>/', payment_detail, name='payment_detail'),
    path('payments/<int:pk>/proof/', payment_proof, name='payment_proof'),
    path('payments/<int:pk>/verify/', payment_verify, name='payment_verify'),
    path('admin-payments/', admin_payment_list, name='admin_payment_list'),
    path('reviews/', review_list, name='review_list'),
    path('reviews/<int:pk>/moderate/', review_moderate, name='review_moderate'),
    path('complaints/', complaint_list, name='complaint_list'),
    path('complaints/<int:pk>/', complaint_detail, name='complaint_detail'),
    path('complaints/<int:pk>/response/', complaint_technician_response, name='complaint_technician_response'),
    path('complaints/<int:pk>/decision/', complaint_decision, name='complaint_decision'),
    path('complaints/evidence/<int:evidence_id>/', complaint_evidence, name='complaint_evidence'),
]

if settings.DEBUG:
    def media_serve(request, path):
        denied_prefixes = (
            'technician_documents/',
            'payment_proofs/',
            'booking_photos/',
            'technician_portfolio/',
            'job_updates/',
            'payments/',
            'portfolios/',
            'bookings/',
        )
        if path.startswith(denied_prefixes):
            raise Http404
        return serve(request, path, document_root=settings.MEDIA_ROOT)

    urlpatterns += [
        path('media/<path:path>', media_serve),
    ]
