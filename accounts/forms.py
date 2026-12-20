from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from marketplace.models import Service
from .models import Address, TechnicianProfile, User
from .validators import normalize_indonesian_phone


class CustomerRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, label='Nama depan')
    last_name = forms.CharField(max_length=150, label='Nama belakang')
    email = forms.EmailField(label='Email')
    phone = forms.CharField(max_length=20, label='Nomor telepon / WhatsApp')
    whatsapp_consent = forms.BooleanField(
        required=False,
        initial=True,
        label='Saya menyetujui nomor kontak dibagikan kepada teknisi setelah pesanan diterima.',
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Email ini sudah digunakan.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.CUSTOMER
        user.email = self.cleaned_data['email']
        user.phone = self.cleaned_data['phone']
        if 'whatsapp_consent' in self.data:
            user.whatsapp_consent = bool(self.cleaned_data.get('whatsapp_consent'))
        else:
            user.whatsapp_consent = True
        try:
            user.whatsapp_number = normalize_indonesian_phone(self.cleaned_data['phone'])
        except forms.ValidationError:
            user.whatsapp_number = ''
        if commit:
            user.save()
        return user


class TechnicianRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, label='Nama depan')
    last_name = forms.CharField(max_length=150, label='Nama belakang')
    email = forms.EmailField(label='Email')
    phone = forms.CharField(max_length=20, label='Nomor telepon / WhatsApp')
    whatsapp_consent = forms.BooleanField(
        required=False,
        initial=True,
        label='Saya menyetujui nomor WhatsApp dibagikan kepada pelanggan setelah pesanan diterima.',
    )
    display_name = forms.CharField(max_length=120, label='Nama profesional')
    address_line = forms.CharField(label='Alamat', widget=forms.Textarea(attrs={'rows': 3}))
    city = forms.CharField(max_length=100, label='Kota')
    postal_code = forms.CharField(max_length=10, required=False, label='Kode pos')
    services = forms.ModelMultipleChoiceField(
        queryset=Service.objects.filter(is_active=True),
        widget=forms.CheckboxSelectMultiple,
        label='Layanan yang ditawarkan',
    )
    bio = forms.CharField(required=False, label='Deskripsi keahlian', widget=forms.Textarea(attrs={'rows': 3}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            'username', 'first_name', 'last_name', 'email', 'phone',
            'display_name', 'address_line', 'city', 'postal_code', 'services', 'bio',
        )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Email ini sudah digunakan.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.TECHNICIAN
        user.email = self.cleaned_data['email']
        user.phone = self.cleaned_data['phone']
        if 'whatsapp_consent' in self.data:
            user.whatsapp_consent = bool(self.cleaned_data.get('whatsapp_consent'))
        else:
            user.whatsapp_consent = True
        try:
            user.whatsapp_number = normalize_indonesian_phone(self.cleaned_data['phone'])
        except forms.ValidationError:
            user.whatsapp_number = ''
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'autofocus': True}))


class TechnicianProfileForm(forms.ModelForm):
    class Meta:
        model = TechnicianProfile
        fields = (
            'display_name', 'bio', 'experience_years', 'city',
            'service_area', 'base_price', 'max_daily_bookings', 'is_available',
        )


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ('label', 'recipient_name', 'phone', 'address_line', 'city', 'postal_code', 'is_primary')
