from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import (
    Address, CustomerProfile, TechnicianDocument,
    TechnicianProfile, TechnicianVerificationLog, User,
)


@admin.register(User)
class FixItUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('FixIt', {'fields': ('role', 'phone', 'avatar')}),)
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('username', 'email', 'password1', 'password2', 'role', 'phone')}),
    )
    list_display = ('username', 'email', 'role', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'last_name')


admin.site.register(CustomerProfile)
class TechnicianVerificationLogInline(admin.TabularInline):
    model = TechnicianVerificationLog
    extra = 0
    readonly_fields = ('status', 'changed_by', 'note', 'created_at')
    can_delete = False


@admin.register(TechnicianProfile)
class TechnicianProfileAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'city', 'verification_status', 'is_available', 'rating_average')
    list_filter = ('verification_status', 'is_available', 'city')
    search_fields = ('display_name', 'user__email', 'city', 'service_area')
    readonly_fields = ('rating_average', 'jobs_completed')
    inlines = (TechnicianVerificationLogInline,)

    actions = ('approve_verification', 'reject_verification')

    @admin.action(description='Setujui verifikasi teknisi terpilih')
    def approve_verification(self, request, queryset):
        with transaction.atomic():
            for profile in queryset.select_related('user'):
                profile.verification_status = profile.Verification.VERIFIED
                profile.rejection_note = ''
                profile.is_available = True
                profile.save(update_fields=['verification_status', 'rejection_note', 'is_available'])
                TechnicianVerificationLog.objects.create(
                    technician=profile,
                    status=profile.Verification.VERIFIED,
                    changed_by=request.user,
                    note='Disetujui melalui Django Admin.',
                )

    @admin.action(description='Tolak verifikasi teknisi terpilih')
    def reject_verification(self, request, queryset):
        with transaction.atomic():
            for profile in queryset.select_related('user'):
                profile.verification_status = profile.Verification.REJECTED
                profile.is_available = False
                profile.save(update_fields=['verification_status', 'is_available'])
                TechnicianVerificationLog.objects.create(
                    technician=profile,
                    status=profile.Verification.REJECTED,
                    changed_by=request.user,
                    note='Ditolak melalui Django Admin.',
                )

class TechnicianDocumentForm(forms.ModelForm):
    class Meta:
        model = TechnicianDocument
        fields = '__all__'

    def clean_file(self):
        document = self.cleaned_data.get('file')
        if document and document.size > 10 * 1024 * 1024:
            raise ValidationError('Ukuran dokumen maksimal 10 MB.')
        if document:
            name = document.name.lower()
            content = document.read(16)
            document.seek(0)
            if name.endswith('.pdf') and not content.startswith(b'%PDF-'):
                raise ValidationError('Isi berkas bukan PDF yang valid.')
            if name.endswith(('.jpg', '.jpeg', '.png')):
                try:
                    from PIL import Image
                    document.seek(0)
                    with Image.open(document) as image:
                        image.verify()
                except Exception as exc:
                    raise ValidationError('Isi dokumen gambar tidak valid.') from exc
                finally:
                    document.seek(0)
        return document


@admin.register(TechnicianDocument)
class TechnicianDocumentAdmin(admin.ModelAdmin):
    form = TechnicianDocumentForm
    list_display = ('title', 'technician', 'is_verified', 'uploaded_at')
    list_filter = ('is_verified',)
admin.site.register(Address)
