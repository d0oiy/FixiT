# DOKUMENTASI AUDIT & EVALUASI SISTEM: FIXIT — HOME SERVICE PLATFORM

---

## 1. COVER & IDENTITAS PROYEK

| Atribut | Informasi |
|---|---|
| **Nama Aplikasi** | **FixIt — Home Service Platform** |
| **Jenis Sistem** | Aplikasi Web Marketplace Jasa Layanan Rumah (*Modular Monolith*) |
| **Lokasi Proyek** | `C:\laragon\www\FixIt` |
| **Stack Utama** | Python 3.12, Django 5.1.15, MySQL 8.4 (`mysqlclient==2.3.2`), Bootstrap 5, Bootstrap Icons, Vanilla JS |
| **Aplikasi Django** | `accounts` dan `marketplace` |
| **Peran Pengguna** | `CUSTOMER`, `TECHNICIAN`, `ADMIN` (serta `Guest` / Pengunjung Publik) |
| **Status Audit** | **Read-Only System Audit & Documentation** (tanpa perubahan kode sumber, skema, maupun database) |
| **Tanggal Audit** | 20 Desember 2026 |

---

## 2. RINGKASAN EKSEKUTIF

**FixIt** adalah platform marketplace jasa layanan rumah berbasis web yang menghubungkan pelanggan (*Customer*) dengan teknisi terverifikasi (*Technician*) untuk kebutuhan perbaikan, instalasi, dan pemeliharaan rumah (seperti Listrik, AC, Komputer & IT, Plumbing, Perbaikan Rumah, dan Peralatan Rumah Tangga), dengan pengawasan operasional serta verifikasi keuangan terpusat oleh administrator (*Admin*).

Berdasarkan audit langsung terhadap kode sumber (`accounts/`, `marketplace/`, `fixit/`, `templates/`, `static/`), seluruh alur bisnis inti telah diimplementasikan secara *end-to-end*, meliputi:
1. Autentikasi berbasis *Custom User Model* (`accounts.User`) dengan kontrol akses berbasis peran (*Role-Based Access Control* / RBAC) pada level dekorator view dan kepemilikan objek.
2. Manajemen katalog kategori, layanan, tarif teknisi dengan 4 mode harga (*Fixed*, *Starting*, *Price Range*, *Inspection Required*) beserta *snapshot* harga pada saat *booking*.
3. Manajemen jadwal kerja, tanggal tidak tersedia, kuota harian teknisi, validasi bentrok jadwal berbasis transaksi atomik (`@transaction.atomic` + `select_for_update()`), serta usulan perubahan jadwal dua arah (*mutual reschedule*).
4. Siklus hidup *Booking* dengan 18 status, *Quotation* berversi dengan persetujuan pelanggan, pelacakan progres pekerjaan (*Job Updates*), pembayaran transfer manual dengan verifikasi admin, pencatatan komisi 15% dan biaya layanan Rp5.000, garansi layanan (*Warranty*), ulasan dengan moderasi admin, serta penanganan pengaduan (*Complaint*).
5. Integrasi komunikasi *Click-to-Chat* WhatsApp berbasis otorisasi *booking* untuk *Customer*, *Technician*, dan *Admin* tanpa API berbayar.
6. Penyimpanan media privat terpisah di `private_media/` yang hanya dapat diakses melalui endpoint view terotorisasi, serta pencegahan akses URL langsung di `/media/`.

**Status Kualitas Terverifikasi (20 Desember 2026):**
- `python manage.py check` -> **0 issues**.
- `python manage.py makemigrations --check --dry-run` -> **No changes detected**.
- `pip check` -> **No broken requirements found**.
- `python manage.py test accounts marketplace` -> **103 tests passed in 150.847s (OK)**.

---

## 3. LATAR BELAKANG, MASALAH, DAN SOLUSI

### Permasalahan yang Diselesaikan
1. **Ketidakpastian Kualitas & Keamanan Teknisi:** Pelanggan sering kesulitan memastikan keahlian dan keabsahan teknisi.
2. **Transparansi Harga & Kesepakatan:** Pekerjaan lapangan kerap menimbulkan perselisihan harga jika tidak ada estimasi awal atau penawaran (*quotation*) tertulis sebelum pekerjaan dimulai.
3. **Koordinasi & Pelacakan Pekerjaan:** Pemesanan informal lewat pesan singkat menyulitkan pelacakan status pekerjaan, riwayat perubahan jadwal, bukti pembayaran, dan penyelesaian sengketa/garansi.
4. **Privasi Kontak:** Membagikan nomor telepon teknisi atau pelanggan secara publik berisiko terhadap penyalahgunaan kontak sebelum transaksi terjalin.

### Solusi yang Diterapkan pada FixIt
1. **Verifikasi Teknisi Bertingkat:** Teknisi baru berstatus `PENDING` dan tidak muncul di pencarian publik sebelum diverifikasi (`VERIFIED`) oleh Admin beserta audit log verifikasinya (`TechnicianVerificationLog`).
2. **Sistem Tarif & Quotation Terstruktur:** Teknisi dapat memublikasikan tarif (`FIXED`, `STARTING`, `RANGE`, `INSPECTION`), yang di-*snapshot* ke `Booking`, lalu dilanjutkan ke `Quotation` berversi yang wajib disetujui *Customer* sebelum pekerjaan dimulai (`IN_PROGRESS`).
3. **State Machine Booking & Bukti Terdokumentasi:** Seluruh transisi status melewati `transition_booking` dengan `BookingStatusLog`, unggahan bukti foto pekerjaan (`JobUpdate`), bukti transfer (`Payment`), dan catatan komplain (`Complaint`).
4. **Kontak WhatsApp Terproteksi Booking:** Nomor WhatsApp (`whatsapp_number`) tidak pernah dipublikasikan pada halaman pencarian dan hanya dibuka melalui URL `wa.me` setelah *booking* berada pada status yang memenuhi syarat serta pengguna memiliki `whatsapp_consent`.

---

## 4. IDENTITAS DAN ARSITEKTUR SISTEM

### Teknologi & Versi Aktual (`requirements.txt` & `fixit/settings.py`)
- **Bahasa Pemrograman:** Python 3.12 (`.venv`)
- **Backend Framework:** Django `5.1.15` (pola MVT / *Modular Monolith*)
- **Database:** MySQL 8.4 (`fixit_db`, *charset* `utf8mb4`, konektor `mysqlclient==2.3.2`)
- **Pemrosesan Gambar:** `Pillow==13.0.0`
- **Manajemen Environment:** `python-dotenv==1.2.4`
- **Frontend:** Django Templates, Bootstrap 5, Bootstrap Icons, CSS Design Tokens (`tokens.css`, `fixit.css`, `landing.css`, `dashboards.css`, `admin_dashboard.css`), Vanilla JavaScript (`ui.js`, `admin_dashboard.js`)

### Struktur Direktori Proyek (`C:\laragon\www\FixIt`)
```text
FixIt/
├── .env / .env.example          # Konfigurasi environment lokal
├── manage.py                    # Entrypoint CLI Django
├── requirements.txt             # Daftar dependensi Python
├── fixit/                       # Konfigurasi proyek inti
│   ├── settings.py              # Konfigurasi DB, auth, static, media, private_media
│   ├── urls.py                  # Routing global (67 named URL patterns) + proteksi /media/
│   ├── wsgi.py / asgi.py
├── accounts/                    # App manajemen akun, profil, role, & verifikasi
│   ├── models.py                # User, CustomerProfile, TechnicianProfile, TechnicianDocument, dll.
│   ├── forms.py                 # Form registrasi, login, profil teknisi, alamat
│   ├── views.py                 # Auth, dashboard per-role, verifikasi teknisi, dokumen privat
│   ├── validators.py            # Normalisasi nomor Indonesia & builder URL WhatsApp
│   ├── storage.py               # FileSystemStorage khusus private_media
│   ├── admin.py                 # Konfigurasi Django Admin & bulk verify
│   ├── migrations/              # 0001 s.d. 0005
│   └── tests.py                 # Pengujian foundation, auth, RBAC, verifikasi
├── marketplace/                 # App domain bisnis utama
│   ├── models.py                # Category, Service, Booking, Quotation, Payment, Commission, dll.
│   ├── services.py              # State machine transition_booking, validasi jadwal, komisi, garansi
│   ├── forms.py                 # Form booking, quotation, payment, job update, complaint, pricing
│   ├── views.py                 # Views inti marketplace (publik, booking, quotation, job, payment, admin)
│   ├── views_expansion.py       # Views ekspansi (pricing, jadwal, WhatsApp, favorit, komparasi, rebook)
│   ├── utils/whatsapp.py        # Utilitas konteks & pesan dinamis WhatsApp
│   ├── management/commands/     # seed_fixit.py, seed_demo_phase8.py
│   ├── migrations/              # 0001 s.d. 0010
│   ├── tests.py                 # Pengujian domain fase 4-7
│   ├── tests_expansion.py       # Pengujian ekspansi fitur (tarif, jadwal, garansi, dll.)
│   └── tests_whatsapp.py        # Pengujian integrasi & otorisasi WhatsApp
├── static/                      # Aset statis (css/, js/, images/, img/)
├── templates/                   # 50 file template HTML (base/, components/, public/, accounts/, dashboards/, marketplace/)
├── media/                       # Media publik (avatars/, technician_documents/ legacy)
└── private_media/               # Penyimpanan file privat (bookings/, job_updates/, payments/, portfolios/, complaints/)
```

---

## 5. DIAGRAM ARSITEKTUR SISTEM

### Tujuan Diagram
Menggambarkan arsitektur aktual aplikasi FixIt sebagai *Django Modular Monolith* yang menghubungkan peramban klien, lapisan aplikasi Django (`accounts` dan `marketplace`), penyimpanan basis data MySQL, sistem berkas statis/privat, serta tautan eksternal *Click-to-Chat* WhatsApp.

### Penjelasan Komponen
- **Browser / Client:** Mengirim permintaan HTTP/HTTPS untuk halaman HTML, form POST, dan aset statis.
- **Django URL Router (`fixit/urls.py`):** Meneruskan rute ke view sesuai domain dan memblokir akses langsung ke folder sensitif di `/media/`.
- **Accounts App (`accounts/`):** Menangani autentikasi, otorisasi peran (`role_required`), profil pengguna, verifikasi teknisi, dan penyajian dokumen sertifikasi privat.
- **Marketplace App (`marketplace/`):** Menangani katalog layanan, *booking*, validasi jadwal, *quotation*, progres pekerjaan, pembayaran, komisi, garansi, ulasan, komplain, serta utilitas URL WhatsApp.
- **MySQL Database (`fixit_db`):** Menyimpan data relasional dengan dukungan *row-level locking* (`select_for_update`).
- **Private Media Storage (`private_media/`):** Menyimpan file sensitif (bukti bayar, foto kerusakan, foto progres, dokumen verifikasi, bukti komplain, portofolio) tanpa URL publik langsung.
- **WhatsApp Click-to-Chat (`https://wa.me/`):** Tautan eksternal sisi klien yang hanya dibuka ketika pengguna menekan tombol terotorisasi.

### Kode Mermaid
```mermaid
flowchart LR
    Client["Browser / Client\n(HTML, Bootstrap 5, JS)"] -->|HTTP Request / Form POST| Router["Django URL Router\n(fixit/urls.py)"]
    Router -->|Block direct /media/ sensitif| MediaGuard["media_serve Guard\n(HttpResponseForbidden)"]
    Router --> Accounts["Accounts App\n(Auth, RBAC, Profiles, Verification)"]
    Router --> Marketplace["Marketplace App\n(Booking, Quotation, Job, Payment, Review)"]
    Marketplace --> Services["Business Service Layer\n(marketplace/services.py)"]
    Marketplace --> WAUtils["WhatsApp Utility\n(marketplace/utils/whatsapp.py)"]
    Accounts --> DB[("MySQL 8.4\nfixit_db")]
    Services --> DB
    Accounts --> PrivStore[("Private Media Storage\nprivate_media/")]
    Marketplace --> PrivStore
    Router --> StaticStore[("Static Files\nstatic/")]
    Client -.->|Click-to-Chat Link| WA["WhatsApp Web / App\n(https://wa.me/)"]
```

### Penjelasan Alur
Setiap permintaan dari klien masuk melalui `fixit/urls.py`. Permintaan publik atau terautentikasi diarahkan ke `accounts` atau `marketplace`, yang menggunakan `services.py` untuk menjaga konsistensi transisi status dan perhitungan finansial di MySQL. File sensitif disimpan ke `private_media/` melalui `accounts/storage.py` dan hanya disajikan via `FileResponse` setelah validasi kepemilikan.

### Rekomendasi Penggunaan dalam Laporan
Cocok ditempatkan pada **Bab 3 / Bab 4 (Arsitektur Sistem)** untuk menjelaskan pemisahan tanggung jawab antarmodul dalam arsitektur *Modular Monolith*.

---

## 6. ANALISIS ROLE, AKTOR, DAN HAK AKSES (RBAC)

### Mekanisme RBAC Aktual
1. **Model Peran:** `accounts.models.User.Role` mendefinisikan `CUSTOMER`, `TECHNICIAN`, dan `ADMIN`.
2. **Dekorator Backend (`accounts/views.py — role_required`):** Memeriksa `request.user.is_authenticated` (mengarahkan ke `login` jika anonim) dan `request.user.role in roles` (atau `request.user.is_superuser` untuk akses admin); jika tidak memenuhi, mengembalikan `HttpResponseForbidden` (HTTP 403).
3. **Otorisasi Tingkat Objek (*Object-Level Authorization*):**
   - Pelanggan hanya dapat mengakses *booking*, *quotation*, *payment*, *review*, *complaint*, dan kontak WhatsApp dari `booking.customer_id == request.user.id`.
   - Teknisi hanya dapat mengakses data pekerjaan/booking dengan `booking.technician.user_id == request.user.id`, dan hanya teknisi `VERIFIED` yang dapat menerima *booking* atau muncul di pencarian publik.
   - Admin (`ADMIN` atau `is_superuser`) memiliki akses verifikasi teknisi, verifikasi pembayaran, moderasi ulasan, keputusan komplain, dan kontak WhatsApp kedua pihak dalam konteks *booking*.

### Matriks Role dan Hak Akses

| Role | Fitur | Hak Akses | Implementasi | Bukti Lokasi Kode |
|---|---|---|---|---|
| **Guest (Anonim)** | Beranda, Tentang, Daftar Layanan, Cari & Detail Teknisi | Read (Publik, hanya teknisi `VERIFIED`) | `Implemented` & `Tested` | `marketplace/views.py — home, about, service_list, technician_search, technician_detail` |
| **Customer** | Registrasi & Login | Create / Auth (role dikunci `CUSTOMER` di server) | `Implemented` & `Tested` | `accounts/views.py — register_customer, login_view` |
| **Customer** | Dashboard & Alamat | Read / Create alamat milik sendiri | `Implemented` & `Tested` | `accounts/views.py — customer_dashboard, address_create` |
| **Customer** | Booking, Rebook, Mutual Reschedule, Cancel | Create / Update milik sendiri (validasi jadwal & snapshot) | `Implemented` & `Tested` | `marketplace/views.py — booking_create, booking_detail`; `marketplace/views_expansion.py` |
| **Customer** | Quotation (Approve / Revisi / Reject) | Read / Action pada booking miliknya | `Implemented` & `Tested` | `marketplace/views.py — quotation_approve, quotation_revise, quotation_reject` |
| **Customer** | Pembayaran Manual & Upload Bukti | Create / Resubmit pada booking miliknya | `Implemented` & `Tested` | `marketplace/views.py — payment_create` |
| **Customer** | Konfirmasi Pekerjaan, Review, Complaint, Klaim Garansi | Create / Confirm pada booking miliknya | `Implemented` & `Tested` | `marketplace/views.py — job_confirm, review_create, complaint_create` |
| **Customer** | Favorit Teknisi & Komparasi Teknisi | Read / Toggle milik sendiri | `Implemented` & `Tested` | `marketplace/views_expansion.py — favorite_toggle, technician_compare` |
| **Customer** | WhatsApp ke Teknisi | Redirect/Link `wa.me` jika booking eligible & consent aktif | `Implemented` & `Tested` | `marketplace/utils/whatsapp.py`; `marketplace/views_expansion.py — booking_whatsapp_redirect` |
| **Technician** | Registrasi, Profil, & Upload Dokumen Verifikasi | Create / Update milik sendiri (awal `PENDING`) | `Implemented` & `Tested` | `accounts/views.py — register_technician, technician_profile_settings, technician_verification` |
| **Technician** | Pengelolaan Tarif Layanan & Jadwal Kerja/Libur | CRUD pada `TechnicianService`, `TechnicianWorkingHours`, `TechnicianUnavailableDate` milik sendiri | `Implemented` & `Tested` | `marketplace/views_expansion.py — technician_pricing_manage, technician_availability_manage` |
| **Technician** | Terima / Tolak Booking & Buat Quotation | Action pada booking miliknya (wajib `VERIFIED`) | `Implemented` & `Tested` | `marketplace/views.py — booking_accept, booking_reject, quotation_create` |
| **Technician** | Job Execution (Start, Update Progres, Complete) | Create / Update pada pekerjaan miliknya | `Implemented` & `Tested` | `marketplace/views.py — job_start, job_update_create, job_complete` |
| **Technician** | Tanggapan Komplain & WhatsApp ke Customer | Update tanggapan & kontak booking eligible | `Implemented` & `Tested` | `marketplace/views.py — complaint_respond`; `marketplace/views_expansion.py — booking_whatsapp_redirect` |
| **Admin** | Dashboard Operasional & Keuangan | Read metrik agregat aktual dari DB | `Implemented` & `Tested` | `accounts/views.py — admin_dashboard` |
| **Admin** | Verifikasi Teknisi (Approve/Reject + Catatan) | Update status verifikasi & log audit | `Implemented` & `Tested` | `accounts/views.py — technician_verification_action` |
| **Admin** | Verifikasi / Penolakan Pembayaran | Update status & catat `Commission` 15% saat verifikasi | `Implemented` & `Tested` | `marketplace/views.py — payment_verify_list, payment_verify_action` |
| **Admin** | Moderasi Ulasan & Keputusan Komplain | Hide/Show review; Resolve/Reject complaint | `Implemented` & `Tested` | `marketplace/views.py — review_moderate, complaint_decide` |
| **Admin** | WhatsApp ke Customer / Teknisi | Akses kontak kedua pihak dalam konteks booking | `Implemented` & `Tested` | `marketplace/views_expansion.py — booking_whatsapp_redirect` |

---

## 7. DIAGRAM USE CASE

### Tujuan Diagram
Memetakan seluruh kapabilitas fungsional sistem berdasarkan tiga aktor utama (*Customer*, *Technician*, *Admin*) serta pengunjung publik (*Guest*).

### Penjelasan Komponen
- **Guest:** Mengakses halaman publik (beranda, pencarian layanan/teknisi, detail teknisi terverifikasi, komparasi, registrasi).
- **Customer:** Melakukan pemesanan, menyetujui *quotation*, memantau progres, membayar secara manual, mengonfirmasi penyelesaian, memberi ulasan, mengajukan komplain, mengelola favorit, dan menghubungi teknisi via WhatsApp.
- **Technician:** Mengelola profil, dokumen verifikasi, tarif layanan, jadwal ketersediaan, menerima/menolak *booking*, membuat *quotation*, memperbarui progres pekerjaan, menanggapi komplain, dan menghubungi pelanggan via WhatsApp.
- **Admin:** Memverifikasi teknisi, memverifikasi pembayaran, memoderasi ulasan, memutuskan komplain, memantau dashboard, dan menghubungi pihak terkait via WhatsApp.

### Kode Mermaid
```mermaid
flowchart LR
    Guest(["Guest"])
    Cust(["Customer"])
    Tech(["Technician"])
    Admin(["Admin"])

    subgraph FixIt_System["FixIt Marketplace System"]
        UC1["Jelajahi Layanan & Cari Teknisi"]
        UC2["Registrasi & Login"]
        UC3["Buat Booking & Pilih Jadwal"]
        UC4["Kelola Tarif & Jadwal Kerja"]
        UC5["Terima / Tolak Booking"]
        UC6["Buat & Kirim Quotation"]
        UC7["Setujui / Minta Revisi / Tolak Quotation"]
        UC8["Pelaksanaan & Update Progres Pekerjaan"]
        UC9["Upload Bukti Pembayaran Manual"]
        UC10["Verifikasi Pembayaran & Catat Komisi"]
        UC11["Konfirmasi Selesai & Beri Ulasan"]
        UC12["Ajukan / Tangani Komplain & Garansi"]
        UC13["Verifikasi Akun Teknisi"]
        UC14["Moderasi Ulasan"]
        UC15["Komunikasi WhatsApp Click-to-Chat"]
    end

    Guest --> UC1
    Guest --> UC2
    Cust --> UC1
    Cust --> UC3
    Cust --> UC7
    Cust --> UC9
    Cust --> UC11
    Cust --> UC12
    Cust --> UC15

    Tech --> UC4
    Tech --> UC5
    Tech --> UC6
    Tech --> UC8
    Tech --> UC12
    Tech --> UC15

    Admin --> UC13
    Admin --> UC10
    Admin --> UC14
    Admin --> UC12
    Admin --> UC15
```

### Penjelasan Alur
Aktor *Guest* terbatas pada penjelajahan publik dan autentikasi. Setelah masuk, setiap aktor berinteraksi dengan fitur yang dibatasi oleh RBAC di sisi server. Titik temu utama antar-aktor berada pada transaksi *Booking*, *Quotation*, *Payment*, *Complaint*, dan komunikasi WhatsApp.

### Rekomendasi Penggunaan dalam Laporan
Ditempatkan pada **Bab 3 / Bab Analisis Kebutuhan (Use Case Sistem)** sebagai gambaran batas sistem dan cakupan fungsional tiap peran.

---

## 8. INVENTARISASI FITUR & MODUL LENGKAP

| Modul | Nama Fitur | Akses | Status Implementasi & Pengujian | Lokasi Implementasi Utama |
|---|---|---|---|---|
| **Auth & Account** | Registrasi Customer & Technician, Login, Logout | Publik / Auth | `Implemented` & `Tested` | `accounts/views.py`, `accounts/forms.py`, `accounts/models.py` |
| **Customer Mgmt** | Dashboard Customer, Alamat Tersimpan, Favorit Teknisi, Komparasi, Pesan Ulang (*Rebook*) | Customer | `Implemented` & `Tested` | `accounts/views.py — customer_dashboard`, `marketplace/views_expansion.py` |
| **Technician Mgmt** | Profil Teknisi, Portofolio Privat (maks 5MB, validasi Pillow), Layanan & 4 Mode Tarif, Jam Kerja & Hari Libur | Technician | `Implemented` & `Tested` | `accounts/views.py`, `marketplace/views.py`, `marketplace/views_expansion.py` |
| **Verification** | Unggah Dokumen Sertifikat/ID Privat & Persetujuan/Penolakan Admin + Audit Log | Technician / Admin | `Implemented` & `Tested` | `accounts/views.py — technician_verification, technician_verification_action` |
| **Booking Mgmt** | Buat Booking, Snapshot Tarif, Validasi Jam Kerja & Kuota Harian (`select_for_update`), Terima/Tolak, Mutual Reschedule, Pembatalan dengan Alasan | Customer / Technician | `Implemented` & `Tested` | `marketplace/views.py`, `marketplace/services.py`, `marketplace/views_expansion.py` |
| **Quotation Mgmt** | Pembuatan Quotation Berversi (`DRAFT`/`SUBMITTED`), Item Pekerjaan, Auto-Quotation untuk Tarif `FIXED`, Approve / Request Revision / Reject | Technician / Customer | `Implemented` & `Tested` | `marketplace/views.py`, `marketplace/services.py` |
| **Job Mgmt** | Mulai Pekerjaan (`IN_PROGRESS`), Update Tahapan & Foto Progres Privat, Selesaikan Pekerjaan, Konfirmasi Pelanggan | Technician / Customer | `Implemented` & `Tested` | `marketplace/views.py — job_start, job_detail, job_update_create, job_complete, job_confirm` |
| **Payment & Commission** | Hitung Tagihan (Quotation + Biaya Layanan Rp5.000), Upload Bukti Transfer Privat, Verifikasi/Tolak Admin, Pencatatan `Commission` 15% | Customer / Admin | `Implemented` & `Tested` | `marketplace/views.py — payment_create, payment_verify_action`, `marketplace/services.py` |
| **Warranty** | Pengaturan Masa Garansi per Layanan Teknisi (`warranty_days`), Penerbitan `Warranty` saat Pekerjaan Dikonfirmasi, Klaim Garansi via Komplain | Technician / Customer | `Implemented` & `Tested` | `marketplace/models.py — Warranty`, `marketplace/services.py — _ensure_warranty_for_booking` |
| **Review & Moderation** | Penilaian Bintang 1–5 + Komentar (1x per booking selesai), Hitung Ulang Rata-rata Rating Teknisi, Moderasi Hide/Show Admin | Customer / Admin | `Implemented` & `Tested` | `marketplace/views.py — review_create, review_moderate` |
| **Complaint Mgmt** | Pengajuan Komplain + Bukti Privat, Tanggapan Teknisi, Keputusan Admin (`ComplaintStatusLog`) | Customer / Technician / Admin | `Implemented` & `Tested` | `marketplace/views.py — complaint_create, complaint_respond, complaint_decide` |
| **Notification** | Notifikasi In-App (`Notification`) dan Penanda Dibaca (`notification_read`) | Auth (Per-user) | `Implemented` & `Tested` | `marketplace/services.py — notify`, `marketplace/views_expansion.py — notification_read` |
| **WhatsApp Click-to-Chat** | Normalisasi Nomor Indonesia (`62...`), Pesan Kontekstual per Role, Validasi Consent & Status Booking, Endpoint Redirect Terotorisasi | Customer / Technician / Admin | `Implemented` & `Tested` | `accounts/validators.py`, `marketplace/utils/whatsapp.py`, `marketplace/views_expansion.py` |
| **Model Skema Lanjutan (Belum Terekspos UI)** | `TechnicianAvailability` (digantikan `TechnicianWorkingHours`/`TechnicianUnavailableDate`), `TechnicianPayout`, `Conversation`, `Message`, `WarrantyClaim`, `HomeAsset`, `AssetMaintenance`, `Voucher`, `VoucherRedemption`, `AuditLog` | Database Schema Only | `Not Implemented` di UI/Views (terdefinisi di `models.py` untuk ekspansi mendatang) | `marketplace/models.py` |

---

## 9. ANALISIS ALUR KERJA & USER FLOW

### A. User Flow — Customer

#### Tujuan Diagram
Menggambarkan alur interaksi *Customer* dari pencarian layanan hingga konfirmasi pekerjaan selesai, ulasan, atau komplain.

#### Penjelasan Komponen
Mencakup pencarian publik, pembuatan *booking*, persetujuan *quotation* (atau otomatis untuk tarif *Fixed*), pembayaran manual, konfirmasi pekerjaan, dan tindak lanjut pasca-layanan.

#### Kode Mermaid
```mermaid
flowchart TD
    C1["Buka Beranda / Cari Teknisi"] --> C2["Lihat Profil & Tarif Teknisi Verified"]
    C2 --> C3["Buat Booking + Pilih Jadwal"]
    C3 --> C4{"Teknisi Menerima?"}
    C4 -->|Ditolak| C5["Booking REJECTED + Notifikasi"]
    C4 -->|Diterima| C6{"Tipe Tarif FIXED?"}
    C6 -->|Ya| C7["Quotation Otomatis APPROVED"]
    C6 -->|Tidak| C8["Tunggu Quotation Teknisi"]
    C8 --> C9{"Keputusan Customer"}
    C9 -->|Revisi| C8
    C9 -->|Tolak| C10["Booking CANCELLED"]
    C9 -->|Setujui| C11["Quotation APPROVED"]
    C7 --> C12["Pekerjaan Dikerjakan & Dipantau"]
    C11 --> C12
    C12 --> C13["Bayar Transfer & Upload Bukti"]
    C13 --> C14["Admin Verifikasi Pembayaran"]
    C14 --> C15["Konfirmasi Pekerjaan Selesai"]
    C15 --> C16["Beri Ulasan / Ajukan Komplain & Klaim Garansi"]
```

#### Penjelasan Alur
Pelanggan dapat langsung memantau tarif sebelum memesan. Pada tarif *Fixed*, sistem menerbitkan `Quotation` berstatus `APPROVED` saat teknisi menerima *booking*; pada mode tarif lainnya, teknisi mengirim *quotation* yang harus disetujui pelanggan sebelum pekerjaan masuk tahap `IN_PROGRESS`.

#### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Perancangan / User Flow Pelanggan**.

---

### B. User Flow — Technician

#### Tujuan Diagram
Memvisualisasikan alur kerja teknisi mulai dari registrasi, proses verifikasi admin, pengaturan tarif dan jadwal, hingga penyelesaian pekerjaan.

#### Penjelasan Komponen
Menunjukkan gerbang verifikasi (`PENDING` -> `VERIFIED`), manajemen layanan dan ketersediaan, pengelolaan *booking*, pembuatan *quotation*, serta dokumentasi pekerjaan.

#### Kode Mermaid
```mermaid
flowchart TD
    T1["Registrasi Teknisi (Status: PENDING)"] --> T2["Lengkapi Profil & Unggah Dokumen Verifikasi"]
    T2 --> T3{"Admin Verifikasi?"}
    T3 -->|Ditolak| T4["Status REJECTED + Catatan Penolakan"]
    T3 -->|Disetujui| T5["Status VERIFIED & Muncul di Pencarian"]
    T5 --> T6["Atur Layanan, 4 Mode Tarif, Jam Kerja & Hari Libur"]
    T6 --> T7["Terima Permintaan Booking Masuk"]
    T7 --> T8{"Terima atau Tolak?"}
    T8 -->|Tolak| T9["Booking REJECTED"]
    T8 -->|Terima| T10["Inspeksi / Kirim Quotation"]
    T10 --> T11["Tunggu Persetujuan Customer"]
    T11 --> T12["Mulai Pekerjaan (IN_PROGRESS) & Upload Progres"]
    T12 --> T13["Tandai Selesai (COMPLETED) & Pantau Pendapatan"]
```

#### Penjelasan Alur
Teknisi tidak dapat menerima *booking* sebelum berstatus `VERIFIED`. Setelah disetujui, teknisi mengelola layanan (`TechnicianService`) dan ketersediaannya sebelum mengeksekusi pekerjaan.

#### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Perancangan / User Flow Teknisi**.

---

### C. User Flow — Admin

#### Tujuan Diagram
Menggambarkan alur operasional administrator dalam menjaga kualitas platform, memverifikasi teknisi, memverifikasi transaksi pembayaran, dan menangani sengketa.

#### Penjelasan Komponen
Dashboard admin bertindak sebagai pusat kendali untuk 4 tugas utama: verifikasi teknisi, verifikasi bukti pembayaran, moderasi ulasan, dan keputusan komplain.

#### Kode Mermaid
```mermaid
flowchart TD
    A1["Login Admin -> Dashboard Admin"] --> A2["Pantau Metrik Operasional & Finansial"]
    A2 --> A3["Verifikasi Dokumen Teknisi (Approve / Reject)"]
    A2 --> A4["Verifikasi Bukti Pembayaran Manual"]
    A4 -->|Valid| A5["Payment VERIFIED + Catat Commission 15%"]
    A4 -->|Tidak Valid| A6["Payment REJECTED (Customer Dapat Upload Ulang)"]
    A2 --> A7["Moderasi Ulasan (Hide / Show)"]
    A2 --> A8["Keputusan Komplain Customer vs Technician"]
```

#### Penjelasan Alur
Setiap aksi admin mencatat jejak audit (`TechnicianVerificationLog`, `PaymentVerificationLog`, `ReviewModerationLog`, `ComplaintStatusLog`). Komisi hanya tercatat pada saat pembayaran diverifikasi (`VERIFIED`).

#### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Perancangan / User Flow Administrator**.

---

### D. Activity Diagram — Booking & Validasi Jadwal

#### Tujuan Diagram
Menunjukkan aktivitas pembuatan *booking* termasuk penguncian jadwal konkurensi dan penulisan *price snapshot*.

#### Penjelasan Komponen
Melibatkan `BookingForm`, `validate_technician_schedule`, `@transaction.atomic`, `select_for_update()`, `apply_service_snapshot`, dan `BookingStatusLog`.

#### Kode Mermaid
```mermaid
flowchart TD
    Start(["Mulai Buat Booking"]) --> Input["Customer Isi Layanan, Jadwal, Durasi, Alamat, Foto"]
    Input --> CheckForm{"Form & Tanggal >= +30 Menit Valid?"}
    CheckForm -->|Tidak| Err1["Tampilkan Error Validasi"]
    CheckForm -->|Ya| Lock["Mulai Transaction Atomic + Lock Jadwal Teknisi"]
    Lock --> CheckHours{"Dalam Jam Kerja & Bukan Hari Libur?"}
    CheckHours -->|Tidak| Err2["Tolak: Di Luar Jam Kerja / Tanggal Libur"]
    CheckHours -->|Ya| CheckQuota{"Kuota Harian & Tidak Bentrok Slot?"}
    CheckQuota -->|Tidak| Err3["Tolak: Jadwal Bentrok / Kuota Penuh"]
    CheckQuota -->|Ya| Save["Simpan Booking (REQUESTED) + Snapshot Tarif & Garansi"]
    Save --> Log["Buat BookingStatusLog & Notifikasi Teknisi"]
    Log --> End(["Selesai"])
```

#### Penjelasan Alur
Validasi jadwal dijalankan baik pada `BookingForm` maupun saat pembuatan/penerimaan *booking* di dalam blok transaksi atomik agar dua permintaan bersamaan tidak dapat memesan slot waktu yang sama.

#### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Analisis Proses Bisnis / Activity Diagram Booking**.

---

### E. Activity Diagram — Quotation & Persetujuan Harga

#### Tujuan Diagram
Menjelaskan siklus pembuatan, revisi, dan persetujuan *quotation* sebagai syarat mutlak sebelum pekerjaan dimulai.

#### Penjelasan Komponen
Menghubungkan peran Teknisi (pembuat *quotation* dan item biaya) dengan *Customer* (penyetuju, peminta revisi, atau penolak).

#### Kode Mermaid
```mermaid
flowchart TD
    QStart(["Booking ACCEPTED"]) --> QCheck{"Tipe Tarif FIXED?"}
    QCheck -->|Ya| QAuto["Sistem Buat Quotation Versi 1 (APPROVED) Otomatis"]
    QCheck -->|Tidak| QDraft["Teknisi Susun Item Kerja, Biaya Material, Tambahan & Masa Berlaku"]
    QDraft --> QSubmit["Kirim Quotation (SUBMITTED) -> Status QUOTED"]
    QSubmit --> QCust{"Keputusan Customer"}
    QCust -->|Minta Revisi| QRev["Status REVISION_REQUESTED -> Teknisi Buat Versi Baru"]
    QRev --> QDraft
    QCust -->|Tolak| QRej["Quotation REJECTED -> Booking CANCELLED"]
    QCust -->|Setujui| QApp["Quotation APPROVED -> Status APPROVED"]
    QAuto --> QReady(["Siap Mulai Pekerjaan (IN_PROGRESS)"])
    QApp --> QReady
```

#### Penjelasan Alur
Revisi tidak menimpa data penawaran lama, melainkan membuat versi baru (`version + 1`) sehingga penawaran versi lama tidak lagi dapat disetujui secara ilegal.

#### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Analisis Proses Bisnis / Activity Diagram Quotation**.

---

### F. Activity Diagram — Pembayaran Manual & Komisi

#### Tujuan Diagram
Menjelaskan alur perhitungan tagihan, pengunggahan bukti transfer manual, verifikasi admin, dan pencatatan komisi 15%.

#### Penjelasan Komponen
Melibatkan `calculate_payment_snapshot`, `PaymentForm` (validasi gambar Pillow + penyimpanan privat), `payment_verify_action`, dan model `Commission`.

#### Kode Mermaid
```mermaid
flowchart TD
    PStart(["Quotation APPROVED"]) --> PCalc["Hitung Snapshot: Subtotal Quotation + Service Fee Rp5.000"]
    PCalc --> PUpload["Customer Upload Bukti Transfer ke private_media/payments/"]
    PUpload --> PSub["Status Payment: PROOF_SUBMITTED"]
    PSub --> PAdmin{"Verifikasi Admin"}
    PAdmin -->|Tolak| PRej["Payment REJECTED + Catatan -> Customer Bisa Upload Ulang"]
    PRej --> PUpload
    PAdmin -->|Verifikasi| PVer["Payment VERIFIED + PaymentVerificationLog"]
    PVer --> PComm["Buat 1 Record Commission (15% x Subtotal Quotation) & Net Teknisi (85%)"]
    PComm --> PEnd(["Selesai & Tercatat di Pendapatan"])
```

#### Penjelasan Alur
Komisi dan pendapatan bersih teknisi dihitung di server dan hanya dibuat satu kali saat admin mengubah status pembayaran menjadi `VERIFIED`.

#### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Analisis Proses Bisnis / Activity Diagram Pembayaran**.

---

### G. Sequence Diagram — Siklus End-to-End Booking hingga Konfirmasi

#### Tujuan Diagram
Memperlihatkan urutan interaksi kronologis antar aktor dan lapisan sistem dalam satu siklus transaksi lengkap.

#### Penjelasan Komponen
Aktor dan objek: `Customer`, `Technician`, `Admin`, `Marketplace Views/Services`, dan `MySQL Database`.

#### Kode Mermaid
```mermaid
sequenceDiagram
    actor C as Customer
    actor T as Technician
    actor A as Admin
    participant S as Django Views & services.py
    participant DB as MySQL (fixit_db)

    C->>S: POST /bookings/create/
    S->>DB: Validasi jadwal + Simpan Booking (REQUESTED) + Snapshot
    S-->>T: Notifikasi Booking Baru
    T->>S: POST /bookings/{code}/accept/
    S->>DB: transition_booking -> ACCEPTED (+ Auto Quotation jika FIXED)
    T->>S: POST /bookings/{code}/quotation/
    S->>DB: Simpan Quotation & QuotationItem (SUBMITTED)
    C->>S: POST /quotations/{id}/approve/
    S->>DB: Quotation APPROVED & Booking APPROVED
    T->>S: POST /jobs/{code}/start/ -> update -> complete
    S->>DB: Booking IN_PROGRESS -> COMPLETED + JobUpdate
    C->>S: POST /bookings/{code}/payment/
    S->>DB: Simpan Payment (PROOF_SUBMITTED) + Bukti Privat
    A->>S: POST /admin-panel/payments/{id}/action/ (VERIFY)
    S->>DB: Payment VERIFIED + Buat Commission (15%)
    C->>S: POST /jobs/{code}/confirm/
    S->>DB: Booking CONFIRMED + Terbitkan Warranty (jika warranty_days > 0)
```

#### Penjelasan Alur
Setiap langkah transisi dijaga oleh `transition_booking` dan pemeriksaan kepemilikan pada view sebelum memodifikasi status di basis data.

#### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Perancangan Sistem (Sequence Diagram Transaksi Utama)**.

---

### H. State Diagram — Siklus Status Booking (`Booking.Status`)

#### Tujuan Diagram
Menampilkan transisi status *booking* yang diizinkan oleh peta `TRANSITIONS` pada `marketplace/services.py`.

#### Penjelasan Komponen
Merepresentasikan status inti dari `REQUESTED` hingga status akhir `CONFIRMED`, `REJECTED`, dan `CANCELLED`.

#### Kode Mermaid
```mermaid
stateDiagram-v2
    [*] --> REQUESTED
    REQUESTED --> ACCEPTED: Technician Accept
    REQUESTED --> REJECTED: Technician Reject
    REQUESTED --> CANCELLED: Customer Cancel

    ACCEPTED --> QUOTED: Technician Submit Quotation
    ACCEPTED --> APPROVED: Auto-Approve (Fixed Price)
    ACCEPTED --> CANCELLED: Customer/Tech Cancel

    QUOTED --> APPROVED: Customer Approve
    QUOTED --> REVISION_REQUESTED: Customer Request Revision
    QUOTED --> CANCELLED: Customer Reject/Cancel
    REVISION_REQUESTED --> QUOTED: Technician Resubmit

    APPROVED --> IN_PROGRESS: Technician Start Job
    APPROVED --> CANCELLED: Cancel Before Work

    IN_PROGRESS --> COMPLETED: Technician Complete Job
    COMPLETED --> CONFIRMED: Customer Confirm Completion
    CONFIRMED --> [*]
    REJECTED --> [*]
    CANCELLED --> [*]
```

#### Penjelasan Alur
Model `Booking.Status` memiliki 18 pilihan enum (termasuk `INSPECTION`, `SCHEDULED`, `WAITING_PAYMENT`, `PAID`, `PAYMENT_VERIFIED`, `ON_THE_WAY`, `DISPUTED`, `REFUNDED` untuk kelengkapan domain), sedangkan transisi aktif yang dikunci dalam `TRANSITIONS` berfokus pada alur `REQUESTED` -> `ACCEPTED` -> `QUOTED`/`REVISION_REQUESTED` -> `APPROVED` -> `IN_PROGRESS` -> `COMPLETED` -> `CONFIRMED` beserta jalur pembatalan/penolakan.

#### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Perancangan Sistem (State Machine Diagram Booking)**.

---

## 10. ANALISIS DATABASE DAN ENTITY RELATIONSHIP

### Daftar Entitas Aktual (`accounts/models.py` & `marketplace/models.py`)

| No | Entitas | Fungsi | Field Utama | Relasi |
|---|---|---|---|---|
| 1 | `User` | Akun & autentikasi multi-role | `id`, `username`, `email` (unique), `role`, `phone`, `whatsapp_number`, `whatsapp_consent` | 1:1 `CustomerProfile`, 1:1 `TechnicianProfile`, 1:N `Address` |
| 2 | `CustomerProfile` | Profil tambahan pelanggan | `user`, `default_address` | 1:1 `User` |
| 3 | `TechnicianProfile` | Profil profesional & verifikasi teknisi | `user`, `verification_status`, `base_price`, `rating_average`, `jobs_completed`, `is_available`, `max_daily_bookings` | 1:1 `User`, 1:N `TechnicianDocument`, `TechnicianService` |
| 4 | `TechnicianDocument` | Dokumen verifikasi teknisi (privat) | `technician`, `document_type`, `file` (private), `uploaded_at` | N:1 `TechnicianProfile` |
| 5 | `TechnicianVerificationLog` | Audit trail verifikasi teknisi | `technician`, `admin`, `action`, `note`, `created_at` | N:1 `TechnicianProfile`, `User` |
| 6 | `Address` | Alamat layanan pelanggan | `user`, `label`, `city`, `full_address`, `is_default` | N:1 `User` |
| 7 | `Category` | Kategori layanan rumah | `name`, `slug`, `description`, `is_active` | 1:N `Service` |
| 8 | `Service` | Katalog layanan dalam kategori | `category`, `name`, `slug`, `base_price`, `is_active` | N:1 `Category`, 1:N `TechnicianService`, `Booking` |
| 9 | `TechnicianService` | Tarif & garansi layanan per teknisi | `technician`, `service`, `pricing_type`, `custom_price`, `price_min`, `price_max`, `warranty_days`, `is_active` | N:1 `TechnicianProfile`, `Service` (unique together) |
| 10 | `TechnicianWorkingHours` | Jam operasional mingguan teknisi | `technician`, `day_of_week`, `start_time`, `end_time`, `break_start`, `break_end`, `is_active` | N:1 `TechnicianProfile` |
| 11 | `TechnicianUnavailableDate` | Tanggal libur/cuti teknisi | `technician`, `date`, `reason` | N:1 `TechnicianProfile` |
| 12 | `Favorite` | Daftar teknisi favorit pelanggan | `customer`, `technician`, `created_at` | N:1 `User`, `TechnicianProfile` (unique together) |
| 13 | `TechnicianPortfolio` | Portofolio hasil kerja teknisi (privat) | `technician`, `title`, `image` (private), `description` | N:1 `TechnicianProfile` |
| 14 | `Booking` | Transaksi pemesanan utama + snapshot tarif | `public_code` (UUID), `customer`, `technician`, `service`, `status`, `scheduled_at`, `duration_minutes`, `pricing_type_snapshot`, `warranty_days_snapshot`, `reschedule_*`, `cancellation_reason` | N:1 `User`, `TechnicianProfile`, `Service`, 1:N `Quotation`, `JobUpdate`, `BookingStatusLog`, 1:1 `Payment`, `Review`, `Warranty` |
| 15 | `BookingStatusLog` | Riwayat transisi status booking | `booking`, `from_status`, `to_status`, `changed_by`, `note`, `created_at` | N:1 `Booking`, `User` |
| 16 | `JobUpdate` | Log progres pekerjaan & foto (privat) | `booking`, `stage`, `note`, `photo` (private), `created_by`, `created_at` | N:1 `Booking`, `User` |
| 17 | `Quotation` | Penawaran harga berversi | `booking`, `version`, `status`, `labor_fee`, `material_fee`, `additional_fee`, `valid_until` | N:1 `Booking`, 1:N `QuotationItem` |
| 18 | `QuotationItem` | Rincian item pekerjaan pada quotation | `quotation`, `description`, `quantity`, `unit_price`, `total_price` | N:1 `Quotation` |
| 19 | `PaymentAccount` | Rekening tujuan transfer platform | `bank_name`, `account_number`, `account_holder`, `is_active` | Independen |
| 20 | `Payment` | Transaksi pembayaran & snapshot biaya | `booking`, `method`, `status`, `amount`, `service_fee`, `total_paid`, `commission_amount`, `technician_net`, `proof_file` (private) | 1:1 `Booking`, 1:N `PaymentVerificationLog`, 1:1 `Commission` |
| 21 | `PaymentVerificationLog` | Audit log verifikasi pembayaran admin | `payment`, `admin`, `action`, `note`, `created_at` | N:1 `Payment`, `User` |
| 22 | `Commission` | Snapshot komisi platform 15% | `payment`, `booking`, `rate`, `amount`, `created_at` | 1:1 `Payment`, `Booking` |
| 23 | `Review` | Ulasan & rating pelanggan | `booking`, `customer`, `technician`, `rating`, `comment`, `is_hidden` | 1:1 `Booking`, 1:N `ReviewModerationLog` |
| 24 | `ReviewModerationLog` | Audit log moderasi ulasan | `review`, `admin`, `action`, `reason`, `created_at` | N:1 `Review`, `User` |
| 25 | `Notification` | Notifikasi in-app pengguna | `user`, `title`, `message`, `link`, `is_read`, `created_at` | N:1 `User` |
| 26 | `Complaint` | Pengaduan & klaim garansi | `booking`, `customer`, `technician`, `status`, `is_warranty_claim`, `warranty`, `technician_response`, `admin_decision` | N:1 `Booking`, `Warranty`, 1:N `ComplaintStatusLog`, `ComplaintEvidence` |
| 27 | `ComplaintStatusLog` & `ComplaintEvidence` | Riwayat & bukti privat komplain | `complaint`, `file` (private), `from_status`, `to_status`, `changed_by` | N:1 `Complaint` |
| 28 | `Warranty` | Kartu garansi aktif pasca-konfirmasi | `booking`, `duration_days`, `terms`, `starts_at`, `expires_at` | 1:1 `Booking` |

*(Catatan: `TechnicianAvailability`, `TechnicianPayout`, `Conversation`, `Message`, `WarrantyClaim`, `HomeAsset`, `AssetMaintenance`, `Voucher`, `VoucherRedemption`, dan `AuditLog` juga terdapat pada `marketplace/models.py` sebagai skema persiapan, namun belum memiliki alur view/UI aktif).*

### Entity Relationship Diagram (ERD)

#### Tujuan Diagram
Memvisualisasikan relasi antar entitas inti pada basis data MySQL `fixit_db`.

#### Penjelasan Komponen
Menghubungkan `User` dengan profil, layanan teknisi, transaksi `Booking`, `Quotation`, `Payment`, `Commission`, `Warranty`, `Review`, dan `Complaint`.

#### Kode Mermaid
```mermaid
erDiagram
    USER ||--o| CUSTOMER_PROFILE : has
    USER ||--o| TECHNICIAN_PROFILE : has
    USER ||--o{ ADDRESS : owns
    TECHNICIAN_PROFILE ||--o{ TECHNICIAN_DOCUMENT : uploads
    TECHNICIAN_PROFILE ||--o{ TECHNICIAN_SERVICE : offers
    TECHNICIAN_PROFILE ||--o{ TECHNICIAN_WORKING_HOURS : configures
    TECHNICIAN_PROFILE ||--o{ TECHNICIAN_UNAVAILABLE_DATE : sets
    CATEGORY ||--o{ SERVICE : contains
    SERVICE ||--o{ TECHNICIAN_SERVICE : priced_in
    USER ||--o{ BOOKING : creates_as_customer
    TECHNICIAN_PROFILE ||--o{ BOOKING : handles
    SERVICE ||--o{ BOOKING : requested_for
    BOOKING ||--o{ BOOKING_STATUS_LOG : logs
    BOOKING ||--o{ QUOTATION : has_versions
    QUOTATION ||--o{ QUOTATION_ITEM : details
    BOOKING ||--o{ JOB_UPDATE : tracks
    BOOKING ||--o| PAYMENT : billed_by
    PAYMENT ||--o| COMMISSION : generates
    PAYMENT ||--o{ PAYMENT_VERIFICATION_LOG : audited_by
    BOOKING ||--o| REVIEW : rated_in
    BOOKING ||--o| WARRANTY : grants
    BOOKING ||--o{ COMPLAINT : raises
    COMPLAINT ||--o{ COMPLAINT_EVIDENCE : attaches
```

#### Penjelasan Alur
Setiap `Booking` mengunci identitas pelanggan, teknisi, layanan, serta salinan (*snapshot*) tarif dan garansi pada saat dibuat. Hubungan `1:1` pada `Payment`, `Commission`, `Review`, dan `Warranty` mencegah duplikasi transaksi finansial, ulasan ganda, atau penerbitan garansi berulang pada satu pemesanan yang sama.

#### Rekomendasi Penggunaan dalam Laporan
Ditempatkan pada **Bab Perancangan Basis Data (Entity Relationship Diagram)**.

---

## 11. ANALISIS BUSINESS LOGIC & ATURAN SISTEM

### A. Aturan Booking & Jadwal (`marketplace/services.py` & `marketplace/forms.py`)
- Pemesanan minimal dijadwalkan **30 menit ke depan** (`scheduled_at >= timezone.now() + 30 menit`) dengan durasi antara **30 hingga 1440 menit**.
- Teknisi harus berstatus `VERIFIED` dan `is_available=True`.
- `validate_technician_schedule` memeriksa: (1) tidak berada pada `TechnicianUnavailableDate`, (2) sesuai `TechnicianWorkingHours` dan tidak menabrak jam istirahat (`break_start`–`break_end`), (3) tidak melebihi `max_daily_bookings` pada tanggal tersebut, dan (4) tidak tumpang tindih dengan booking aktif lainnya menggunakan `select_for_update()` di dalam `@transaction.atomic`.
- **Snapshot Tarif (`apply_service_snapshot`):** Harga, tipe tarif, cakupan kerja, durasi, serta masa garansi dari `TechnicianService` disalin ke field `*_snapshot` di `Booking` agar perubahan katalog di masa depan tidak mengubah transaksi berjalan.

### B. Aturan Quotation (`marketplace/models.py` & `marketplace/views.py`)
- Total quotation dihitung di server melalui properti `Quotation.total`:
  $$\text{Total Quotation} = \sum \text{QuotationItem.total\_price} + \text{labor\_fee} + \text{material\_fee} + \text{additional\_fee}$$
- Jika layanan bertipe `FIXED`, penerimaan booking oleh teknisi otomatis membuat `Quotation` versi 1 dengan status `APPROVED`.
- Pelanggan tidak dapat menyetujui quotation versi lama setelah revisi dibuat atau setelah melewati `valid_until`.
- Pekerjaan (`IN_PROGRESS`) hanya boleh dimulai jika terdapat quotation berstatus `APPROVED`.

### C. Aturan Pembayaran & Komisi (`marketplace/services.py`)
- Metode aktif adalah transfer bank manual dengan unggahan bukti pembayaran ke penyimpanan privat (`private_media/payments/`).
- Rumus *snapshot* pembayaran (`calculate_payment_snapshot`):
  - $\text{Biaya Layanan Pelanggan (Service Fee)} = \text{Rp5.000,00}$ (`DEFAULT_SERVICE_FEE`)
  - $\text{Total Dibayar Pelanggan} = \text{Total Quotation} + \text{Rp5.000,00}$
  - $\text{Komisi Platform (15\%)} = \text{Total Quotation} \times 0{,}15$ (`DEFAULT_COMMISSION_RATE = 15.00%`)
  - $\text{Pendapatan Bersih Teknisi} = \text{Total Quotation} - \text{Komisi Platform}$
- `Commission` **hanya dibuat satu kali** ketika Admin memverifikasi pembayaran menjadi `VERIFIED` (`get_or_create` idempoten).

### D. Aturan Garansi & Komplain (`marketplace/services.py` & `marketplace/models.py`)
- Ketika pelanggan mengonfirmasi penyelesaian pekerjaan (`CONFIRMED`) dan `warranty_days_snapshot > 0`, sistem menerbitkan record `Warranty` secara otomatis melalui `_ensure_warranty_for_booking` dengan masa berlaku dari tanggal konfirmasi hingga `+ duration_days`.
- Pelanggan dapat mengajukan komplain bertanda klaim garansi (`is_warranty_claim=True`) selama garansi masih aktif (`now <= expires_at`).

### E. Aturan Keamanan & Privasi
- **Password Hashing & Auth:** Menggunakan PBKDF2 bawaan Django dengan `AUTH_USER_MODEL = 'accounts.User'`.
- **Proteksi Media Privat:** Seluruh dokumen verifikasi, bukti pembayaran, foto kerusakan *booking*, foto progres pekerjaan, foto portofolio, dan bukti komplain disimpan di `PRIVATE_MEDIA_ROOT` (`private_media/`). Pada `fixit/urls.py`, fungsi `media_serve` memblokir akses URL `/media/` ke direktori sensitif (mengembalikan HTTP 403) dan menyajikannya hanya lewat endpoint view yang memverifikasi kepemilikan.
- **Validasi Upload:** `Pillow` (`Image.verify()`) serta batas ukuran (mis. 5MB untuk portofolio) diterapkan pada form sebelum file disimpan.
- **Proteksi CSRF & RBAC:** Seluruh aksi mutasi menggunakan `POST` dengan `{% csrf_token %}` dan dekorator `@role_required`.

---

## 12. INTEGRASI WHATSAPP CLICK-TO-CHAT

### Mekanisme Kerja (`accounts/validators.py` & `marketplace/utils/whatsapp.py`)
1. **Normalisasi Nomor (`normalize_indonesian_phone`):** Menerima input `08...`, `8...`, `+62...`, atau `62...`; menghapus spasi, tanda hubung, dan `+`; mengonversi awalan `0` atau `8` menjadi `62`; memvalidasi panjang 10–15 digit angka murni. Nomor tidak valid ditolak.
2. **Pembentukan Pesan Dinamis (`build_booking_whatsapp_message`):** Menghasilkan pesan URL-encoded berisi kode booking (`public_code` / `FX-...`), nama layanan, dan jadwal sesuai peran pengirim:
   - *Customer -> Technician*
   - *Technician -> Customer*
   - *Admin -> Customer / Technician*
3. **Aturan Tampil & Hak Akses (`get_booking_whatsapp_context` & `booking.whatsapp_eligible()`):**
   - Tidak memerlukan API WhatsApp berbayar dan tidak mengirim pesan otomatis dari server; hanya menghasilkan tautan `https://wa.me/<nomor>?text=<pesan>` yang dibuka saat tombol diklik.
   - Tombol disembunyikan (dan endpoint redirect menolak akses) jika: pengguna bukan pihak terkait pada booking, status booking belum memenuhi syarat (mis. masih `REQUESTED`, atau sudah `REJECTED` / `CANCELLED`), pihak tujuan belum menyetujui `whatsapp_consent`, atau nomor tidak valid.
   - Nomor mentah tidak pernah diekspos ke halaman publik pencarian teknisi.

---

## 13. ANALISIS USER-CENTERED DESIGN (UCD)

### Matriks Kebutuhan Pengguna

| Pengguna | Tujuan | Kebutuhan | Permasalahan | Solusi pada FixIt |
|---|---|---|---|---|
| **Customer** | Mendapatkan teknisi terpercaya dengan biaya jelas | Pencarian filter layanan/lokasi, transparansi tarif awal, pemantauan progres, garansi | Takut penipuan teknisi & biaya membengkak mendadak | Badge `VERIFIED`, 4 mode tarif + *Quotation* wajib setuju, *Job Updates*, *Warranty*, & WhatsApp terproteksi |
| **Technician** | Memperoleh order sesuai keahlian & jadwal | Pengelolaan tarif fleksibel, kontrol jam kerja & kuota, komunikasi cepat dengan pelanggan | Bentrok jadwal & catatan pembayaran/komisi tidak rapi | Pengaturan `TechnicianWorkingHours` & `UnavailableDate`, *auto-conflict check*, dashboard pendapatan terverifikasi |
| **Admin** | Menjaga kualitas layanan & akurasi finansial | Antrean verifikasi terpusat, audit trail perubahan status, kontrol komplain & ulasan | Sulit melacak bukti transfer manual & sengketa | Dashboard metrik DB aktual, panel verifikasi teknisi/pembayaran ber-log, moderasi review & keputusan komplain |

### Evaluasi Prinsip UCD & Konsistensi Desain
- **Identitas Visual & Aksesibilitas:** Sistem desain terpusat pada `tokens.css` (*Warm Editorial Minimalism*: Primary Orange `#CE7F20`, Warm Cream `#EEDFC7`, Olive Green `#607938`, Deep Brown `#533416`, Surface `#FAF8F4`), tipografi *Fraunces* + *Plus Jakarta Sans*, serta responsivitas Bootstrap 5 untuk viewport mobile hingga desktop.
- **Feedback & Penanganan Error:** Pesan *Django Messages* (toast/alert), validasi form per-field, status badge yang konsisten, serta *empty state* yang informatif saat data kosong.
- **Catatan Kejujuran Evaluasi UCD:** Konsistensi antarmuka dan alur tugas telah diaudit pada kode dan diuji melalui *browser verification* internal pada fase sebelumnya, namun **pengujian kegunaan empiris (*empirical usability testing* / kuesioner SUS kepada pengguna nyata di luar tim pengembang) belum dilakukan**.

---

## 14. DIAGRAM DEPLOYMENT

### Tujuan Diagram
Menggambarkan topologi lingkungan eksekusi aktual aplikasi FixIt pada lingkungan lokal/server berbasis Laragon.

### Penjelasan Komponen
Menunjukkan node peramban pengguna, server aplikasi Python/Django, server basis data MySQL 8.4, sistem berkas lokal (`static/`, `media/`, `private_media/`), dan layanan eksternal WhatsApp.

### Kode Mermaid
```mermaid
flowchart LR
    subgraph ClientNode["Client Device"]
        Browser["Web Browser\n(Desktop / Mobile)"]
    end

    subgraph ServerNode["Local / App Server (Windows / Laragon)"]
        Django["Django 5.1.15 Application\n(.venv Python 3.12)"]
        FS["Local File System\n(static/, media/, private_media/)"]
        MySQL[("MySQL Server 8.4\n127.0.0.1:3306 / fixit_db")]
    end

    subgraph ExternalNode["External Service"]
        WhatsApp["WhatsApp Web / App\n(https://wa.me/)"]
    end

    Browser -->|HTTP 127.0.0.1:8000| Django
    Django -->|TCP/IP mysqlclient| MySQL
    Django -->|Read/Write Files| FS
    Browser -.->|HTTPS Click-to-Chat| WhatsApp
```

### Penjelasan Alur
Pada lingkungan pengembangan saat ini, Django dijalankan melalui `.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000` yang terhubung ke MySQL Laragon pada port `3306`.

### Rekomendasi Penggunaan dalam Laporan
Gunakan pada **Bab Implementasi / Arsitektur Deployment**.

---

## 15. EVALUASI KUALITAS, PENGUJIAN, DAN METRIK AKTUAL

### Hasil Pengujian Otomatis (Dijalankan 20 Desember 2026)

| Jenis Pemeriksaan | Perintah | Hasil Aktual | Status |
|---|---|---|---|
| **Django System Check** | `.venv\Scripts\python.exe manage.py check` | `System check identified no issues (0 silenced).` | **Lulus** |
| **Migration Consistency** | `.venv\Scripts\python.exe manage.py makemigrations --check --dry-run` | `No changes detected` | **Lulus** |
| **Dependency Check** | `.venv\Scripts\pip.exe check` | `No broken requirements found.` | **Lulus** |
| **Automated Test Suite** | `.venv\Scripts\python.exe manage.py test accounts marketplace` | `Found 103 test(s). ... Ran 103 tests in 150.847s — OK` | **Lulus (103/103)** |

### Cakupan 103 Automated Tests
- `accounts/tests.py`: Pengujian *Custom User*, hashing password, registrasi, login/redirect per-role, RBAC dashboard, filter pencarian teknisi terverifikasi, verifikasi admin, dan proteksi dokumen privat.
- `marketplace/tests.py`: Pengujian hak akses *booking*, *homepage*, validasi portofolio, fase 5 (*booking*, *quotation* berversi, bentrok jadwal, penyimpanan privat), fase 6 (*job progress*, *payment*, *commission* 15% + Rp5.000, idempoten), dan fase 7 (moderasi ulasan, komplain, isolasi media privat dan blokir `/media/`).
- `marketplace/tests_expansion.py`: Pengujian 4 mode tarif, *price snapshot* imutabel, auto-quotation *Fixed*, normalisasi nomor, otorisasi WhatsApp, jam kerja & hari libur, *mutual reschedule*, pembatalan, favorit, komparasi, *rebook*, dan garansi.
- `marketplace/tests_whatsapp.py`: Pengujian menyeluruh normalisasi nomor Indonesia, *encoding* pesan, akses *Customer/Technician/Admin*, penolakan status tidak layak, dan keamanan nomor pada halaman publik.

---

## 16. KETERBATASAN SISTEM & REKOMENDASI PENGEMBANGAN

### Keterbatasan Sistem Saat Ini
1. **Pembayaran Manual:** Verifikasi bukti transfer dilakukan secara manual oleh Admin; belum terintegrasi *payment gateway* otomatis.
2. **Belum Ada Real-Time Chat Internal:** Model `Conversation` dan `Message` sudah tersedia di `marketplace/models.py`, namun komunikasi aktif saat ini menggunakan *Click-to-Chat* WhatsApp dan komentar pada status/komplain.
3. **Skema Lanjutan Belum Terekspos di UI:** Beberapa model seperti `TechnicianPayout`, `HomeAsset`, `AssetMaintenance`, `Voucher`, dan `AuditLog` baru berada pada level skema model dan belum memiliki antarmuka pengguna aktif.
4. **Pengujian Kegunaan Formal:** Belum ada survei pengguna (*SUS/UAT* eksternal) di luar pengujian otomatis dan verifikasi browser internal.
5. **Konfigurasi Produksi:** Proyek berjalan dengan server pengembangan Django (`DEBUG=True` di `.env.example`); penayangan produksi memerlukan WSGI/ASGI server (Gunicorn/Waitress/Uvicorn), HTTPS, `DEBUG=False`, dan pengaturan `ALLOWED_HOSTS`.

### Rekomendasi Pengembangan Selanjutnya
1. Mengaktifkan antarmuka *payout* teknisi (`TechnicianPayout`) untuk pencatatan pencairan dana berkala.
2. Mengintegrasikan *payment gateway* (QRIS / Virtual Account) sebagai opsi tambahan selain transfer manual.
3. Mengaktifkan modul `Voucher` dan `HomeAsset` jika dibutuhkan untuk retensi pelanggan.
4. Melakukan *User Acceptance Testing* (UAT) dengan pengguna nyata untuk mengukur kepuasan dan waktu penyelesaian tugas.

---

## 17. PANDUAN INSTALASI & KONFIGURASI LOKAL

1. **Prasyarat:** Python 3.12+, MySQL 8.4 (Laragon), database `fixit_db` telah dibuat.
2. **Siapkan Virtual Environment & Dependensi:**
   ```powershell
   cd C:\laragon\www\FixIt
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```
3. **Konfigurasi `.env`** (salin dari `.env.example`, **jangan gunakan kredensial produksi di repositori**):
   ```env
   DJANGO_SECRET_KEY=<isi-dengan-secret-key-acak>
   DJANGO_DEBUG=True
   DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
   MYSQL_DATABASE=fixit_db
   MYSQL_USER=<mysql_user>
   MYSQL_PASSWORD=<mysql_password>
   MYSQL_HOST=127.0.0.1
   MYSQL_PORT=3306
   ```
4. **Jalankan Migrasi, Seed (Opsional), & Server:**
   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py check
   python manage.py runserver 127.0.0.1:8000
   ```

---

## 18. LAMPIRAN: DAFTAR FILE KUNCI

| Kategori | Path File | Peran |
|---|---|---|
| **Konfigurasi** | `fixit/settings.py`, `fixit/urls.py`, `requirements.txt`, `.env.example` | Pengaturan proyek, routing global, dependensi, template env |
| **Accounts** | `accounts/models.py`, `accounts/forms.py`, `accounts/views.py`, `accounts/validators.py`, `accounts/storage.py`, `accounts/admin.py`, `accounts/tests.py` | Autentikasi, RBAC, profil, verifikasi teknisi, storage privat, validator nomor |
| **Marketplace Inti** | `marketplace/models.py`, `marketplace/services.py`, `marketplace/forms.py`, `marketplace/views.py`, `marketplace/views_expansion.py`, `marketplace/admin.py` | Domain bisnis lengkap, state machine, komisi, jadwal, tarif, garansi |
| **Utilitas & Test** | `marketplace/utils/whatsapp.py`, `marketplace/tests.py`, `marketplace/tests_expansion.py`, `marketplace/tests_whatsapp.py` | Pembentuk URL WhatsApp dan 103 pengujian terotomasi |
| **Frontend** | `templates/` (50 file), `static/css/` (`tokens.css`, `fixit.css`, `landing.css`, `dashboards.css`, `admin_dashboard.css`), `static/js/` (`ui.js`, `admin_dashboard.js`) | Antarmuka pengguna, sistem desain *Warm Editorial*, dan interaksi klien |
