from django.contrib import admin
from django.db import transaction

from accounts.models import TechnicianVerificationLog

from .models import (
    AssetMaintenance, AuditLog, Booking, BookingStatusLog, Category, Commission,
    Complaint, Conversation, Favorite, HomeAsset, Message, Notification, Payment,
    Quotation, QuotationItem, Review, Service, TechnicianAvailability, TechnicianPortfolio,
    TechnicianPayout, TechnicianService, Voucher, Warranty,
    JobUpdate, PaymentAccount, PaymentVerificationLog,
    ReviewModerationLog, ComplaintStatusLog, ComplaintEvidence,
)


class QuotationItemInline(admin.TabularInline):
    model = QuotationItem
    extra = 1


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'status', 'labor_fee', 'created_at')
    list_filter = ('status',)
    inlines = [QuotationItemInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'starting_price', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(TechnicianPortfolio)
class TechnicianPortfolioAdmin(admin.ModelAdmin):
    list_display = ('title', 'technician', 'completed_at', 'created_at')
    list_filter = ('completed_at',)
    search_fields = ('title', 'description', 'technician__display_name')


admin.site.register(TechnicianService)
admin.site.register(TechnicianAvailability)
admin.site.register(Favorite)
admin.site.register(Booking)
admin.site.register(BookingStatusLog)
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'transaction_code', 'customer', 'amount', 'status',
        'submitted_at', 'verified_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = (
        'transaction_code', 'customer__username',
        'booking__public_code',
    )
    readonly_fields = (
        'transaction_code', 'quotation_amount', 'service_fee_amount',
        'commission_rate', 'commission_amount', 'technician_net_amount',
        'verified_at', 'verified_by',
    )


@admin.register(PaymentAccount)
class PaymentAccountAdmin(admin.ModelAdmin):
    list_display = ('bank_name', 'account_number', 'account_name', 'is_active')
    list_filter = ('is_active',)


@admin.register(JobUpdate)
class JobUpdateAdmin(admin.ModelAdmin):
    list_display = ('booking', 'technician', 'stage', 'created_at')
    list_filter = ('stage', 'created_at')
    search_fields = ('booking__public_code', 'description')


@admin.register(PaymentVerificationLog)
class PaymentVerificationLogAdmin(admin.ModelAdmin):
    list_display = ('payment', 'action', 'actor', 'created_at')
    list_filter = ('action', 'created_at')
admin.site.register(Commission)
admin.site.register(TechnicianPayout)
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('booking', 'customer', 'technician', 'rating', 'is_hidden', 'created_at')
    list_filter = ('is_hidden', 'rating', 'created_at')
    search_fields = ('comment', 'customer__username', 'technician__display_name')


@admin.register(ReviewModerationLog)
class ReviewModerationLogAdmin(admin.ModelAdmin):
    list_display = ('review', 'actor', 'action', 'created_at')
    list_filter = ('action', 'created_at')
admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(Notification)
@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('subject', 'booking', 'customer', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('subject', 'description', 'customer__username')


@admin.register(ComplaintStatusLog)
class ComplaintStatusLogAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'status', 'actor', 'created_at')
    list_filter = ('status', 'created_at')


@admin.register(ComplaintEvidence)
class ComplaintEvidenceAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'uploaded_by', 'created_at')
admin.site.register(Warranty)
admin.site.register(HomeAsset)
admin.site.register(AssetMaintenance)
admin.site.register(Voucher)
admin.site.register(AuditLog)
