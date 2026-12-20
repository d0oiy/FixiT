# FixIt - Home Service Platform

FixIt adalah platform Django untuk menghubungkan pelanggan dengan teknisi layanan rumah.

## Teknologi
- Python 3.12
- Django 5.1
- MySQL 8.4 (Laragon)
- mysqlclient
- Pillow
- python-dotenv

## Persyaratan
- Python 3.12+
- Laragon/MySQL aktif
- Database MySQL bernama `fixit_db`

## Instalasi lokal

```powershell
cd C:\laragon\www\FixIt
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Sesuaikan nilai MySQL pada `.env`.

## Migrasi dan pengguna administrator

```powershell
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

Untuk memastikan konfigurasi:

```powershell
python manage.py check
```

## Menjalankan server

```powershell
python manage.py runserver 127.0.0.1:8000
```

Buka `http://127.0.0.1:8000/` dan Django Admin pada `http://127.0.0.1:8000/admin/`.

## UI Foundation
Halaman publik menggunakan Django Template inheritance, Bootstrap 5, Bootstrap Icons, CSS custom FixIt, dan JavaScript Vanilla.
Struktur UI tersedia pada:
- `templates/base/`
- `templates/components/`
- `templates/public/`
- `static/css/`
- `static/js/`

## Authentication
- Pelanggan dan teknisi menggunakan registrasi terpisah.
- Redirect login disesuaikan dengan role.
- Dashboard memiliki penjagaan role langsung pada URL.

## Service and Technician
- Kategori dan layanan dikelola melalui Django Admin.
- Pencarian teknisi hanya menampilkan profil VERIFIED yang tersedia.
- Hasil pencarian mendukung filter kategori, layanan, kota, dan nama.
- Profil teknisi dapat mengelola layanan dan portofolio miliknya.
- Verifikasi dan dokumen teknisi memiliki endpoint terbatas berdasarkan role kepemilikan.

## Booking and Quotation
- Booking customer menggunakan UUID publik dan riwayat status.
- Status berubah melalui service function terpusat dengan pemeriksaan role dan kepemilikan.
- Teknisi dapat menerima, menolak, menjadwalkan ulang, dan mengirim quotation.
- Customer dapat menyetujui, meminta revisi, atau menolak quotation dalam masa berlaku.

## Job and Payment
- Pekerjaan dipantau melalui update tahapan dan dokumentasi privat.
- Pembayaran manual menggunakan bukti transfer privat.
- Admin memverifikasi atau menolak bukti pembayaran.
- Komisi snapshot menggunakan 15% dari total quotation dan biaya layanan customer Rp5.000.

## Review, Keluhan, dan Admin
- Customer dapat membuat satu review setelah pekerjaan dikonfirmasi.
- Admin dapat menyembunyikan atau menampilkan review.
- Customer dan teknisi dapat berpartisipasi dalam keluhan yang terkait booking.
- Admin menetapkan keputusan keluhan melalui dashboard.

## Struktur Proyek
- `accounts/`: custom user, profil, role, verifikasi teknisi.
- `marketplace/`: kategori, layanan, booking, quotation, pekerjaan, payment, review, dan keluhan.
- `templates/base/`: layout, navbar, dan footer reusable.
- `templates/components/`: komponen UI reusable.
- `templates/public/`: halaman publik.
- `static/css/` dan `static/js/`: aset frontend FixIt.

## Menjalankan Test

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test accounts marketplace
```

## Konfigurasi `.env`
Salin `.env.example` menjadi `.env`, lalu isi `DJANGO_SECRET_KEY`, kredensial MySQL, dan host yang diizinkan. Jangan commit `.env` atau secret ke repository.

## Keamanan File
Dokumen teknisi, bukti pembayaran, foto booking, foto pekerjaan, dan portofolio disimpan di `private_media/` dan hanya dapat diakses melalui endpoint berotorisasi. Direktori `media/` tidak boleh digunakan untuk file sensitif.
