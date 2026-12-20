# SPESIFIKASI DESAIN UI/UX & PROTOTYPE INTERAKTIF FIGMA: FIXIT — HOME SERVICE PLATFORM

> **Catatan Penting:** Dokumen ini disusun melalui metode **Reverse Design** berdasarkan implementasi aktual aplikasi **FixIt** (Django 5.1.15 + MySQL + Bootstrap 5 + CSS Design Tokens) pada `C:\laragon\www\FixIt`. Tidak ada halaman, fitur, atau komponen fiktif yang ditambahkan di luar kode sumber aktual.

---

## 0. STATUS KONEKSI FIGMA MCP

| Pemeriksaan | Hasil Aktual |
|---|---|
| **Ketersediaan Figma MCP di Sesi Ini** | **Tidak tersedia / belum terhubung** (`list_plugin_accounts` menunjukkan tidak ada plugin Figma yang terpasang dan tidak ada tool MCP Figma aktif di environment sesi ini). |
| **Kemampuan Baca / Buat / Edit File Figma** | **Belum dapat membaca, membuat, atau mengedit file Figma secara langsung** melalui MCP pada sesi ini. |
| **Rekomendasi Tindak Lanjut** | Gunakan dokumen spesifikasi ini sebagai blueprint pembuatan manual di Figma atau pasang/hubungkan plugin **Figma** di Antigravity terlebih dahulu sebelum masuk ke tahap pembuatan frame di Figma. |

---

## 1. IDENTITAS VISUAL & DESIGN SYSTEM AKTUAL (`static/css/tokens.css`)

**Arah Desain:** *Warm Editorial Minimalism Meets Functional Marketplace* (menghindari gradien berlebihan, glassmorphism, shadow tebal, dan kartu dekoratif tanpa fungsi).

### 1.1 Color Styles
| Token CSS | Nama Style Figma | Nilai HEX | Fungsi Utama |
|---|---|---|---|
| `--color-primary` | `Brand / Primary Orange` | `#CE7F20` | Primary CTA, active indicator, link interaktif penting |
| `--fx-orange-deep` | `Brand / Orange Deep (AA)` | `#A86212` | Teks/tombol kontras WCAG AA dengan teks putih (4.75:1) |
| `--fx-orange-hover` | `Brand / Orange Hover` | `#8E520E` | Hover state tombol primer |
| `--fx-orange-soft` | `Brand / Orange Soft` | `#FBF1E4` | Soft highlight & badge latar hangat |
| `--color-background` | `Surface / Warm Cream` | `#EEDFC7` | Section hangat, banner editorial, soft surface |
| `--fx-cream-soft` | `Surface / Cream Soft` | `#F7EFE2` | Latar kartu/panel sekunder lembut |
| `--color-secondary` | `Brand / Olive Green` | `#607938` | Secondary CTA, status terverifikasi, elemen layanan |
| `--fx-olive-hover` | `Brand / Olive Hover` | `#4C612B` | Hover state tombol olive |
| `--fx-olive-soft` | `Brand / Olive Soft` | `#EFF3E8` | Latar badge positif/sukses |
| `--color-dark` | `Text / Deep Brown` | `#533416` | Heading, primary text, sidebar/footer gelap |
| `--color-white` | `Surface / White` | `#FFFFFF` | Permukaan kartu, modal, input |
| `--color-surface` | `Surface / Light Neutral` | `#FAF8F4` | Background halaman utama |
| `--color-border` | `Border / Neutral` | `#E6E0D6` | Garis pemisah & border kartu/tabel |
| `--color-muted` | `Text / Muted` | `#786F64` | Subteks, caption, placeholder |

**Semantic Status Tokens:**
- **Success:** Bg `#EDF3E5` | Fg `#3A4D1F` | Bd `#C5D4AE`
- **Info:** Bg `#F5EFE6` | Fg `#533416` | Bd `#DECDB5`
- **Warning:** Bg `#FDF3DF` | Fg `#7A4B08` | Bd `#EAD29E`
- **Danger:** Bg `#FDEEEC` | Fg `#9A2F26` | Bd `#EFC6C2`
- **Neutral:** Bg `#F2EFEA` | Fg `#5B5349` | Bd `#DBD4C9`

### 1.2 Typography Styles
- **Heading / Editorial Display:** `Fraunces` (`Georgia, serif`)
- **UI & Body Text:** `Plus Jakarta Sans` (`sans-serif`)

| Style Figma | Token CSS | Ukuran Aktual |
|---|---|---|
| `Display / Hero` | `--fx-text-display` | `clamp(2.45rem, 4.6vw, 4.1rem)` (~39px–65px) |
| `Heading / H1` | `--fx-text-h1` | `clamp(1.85rem, 3.2vw, 2.75rem)` (~30px–44px) |
| `Heading / H2` | `--fx-text-h2` | `clamp(1.45rem, 2.4vw, 2.1rem)` (~23px–34px) |
| `Heading / H3` | `--fx-text-h3` | `clamp(1.125rem, 1.4vw, 1.3rem)` (~18px–21px) |
| `Body / Large` | `--fx-text-lg` | `1.0625rem` (17px) |
| `Body / Base` | `--fx-text-base` | `0.9375rem` (15px) |
| `Body / Small` | `--fx-text-sm` | `0.875rem` (14px) |
| `Caption / XS` | `--fx-text-xs` | `0.75rem` (12px) |

### 1.3 Spacing, Grid, Radius & Shadow
- **Spacing Scale:** `4px` (`space-1`), `8px` (`space-2`), `12px` (`space-3`), `16px` (`space-4`), `20px` (`space-5`), `24px` (`space-6`), `32px` (`space-8`), `40px` (`space-10`), `48px` (`space-12`), `64px` (`space-16`), `80px` (`space-20`).
- **Grid System:** Container maksimal `1240px` (`--fx-container-max`), Navbar tinggi `72px`, Sidebar workspace `256px` (`--fx-sidebar-width`). Breakpoints prototype: Desktop `1440px` / `1280px` (12-kolom), Tablet `768px` (8-kolom), Mobile `375px` (4-kolom).
- **Border Radius:** `xs: 4px`, `sm: 8px`, `md: 10px` (token) / `14px` (`--radius-md`), `lg: 14px` / `20px` (`--radius-lg`), `xl: 20px`.
- **Shadow:** `shadow-xs` (`0 1px 2px rgba(83,52,22,0.05)`), `shadow-soft` (`0 4px 18px rgba(83,52,22,0.07)`), `shadow-md` (`0 12px 28px rgba(83,52,22,0.10)`), `shadow-dropdown` (`0 16px 36px rgba(83,52,22,0.15)`).
- **Focus Ring:** `0 0 0 3px rgba(206, 127, 32, 0.34)`.

---

## 2. DAFTAR REUSABLE COMPONENTS & VARIANTS

Seluruh komponen di bawah dipetakan dari `templates/base/`, `templates/components/`, `static/css/fixit.css`, `dashboards.css`, dan `admin_dashboard.css`:

1. **Navbar (`templates/base/navbar.html`)** — Variants: `Guest`, `Customer`, `Technician`, `Admin`, `Mobile Drawer`.
2. **Footer (`templates/base/footer.html`)** — Variant: `Desktop 4-Col`, `Mobile Stacked`.
3. **Workspace Sidebar** — Variants: `Customer Sidebar` (`workspace_sidebar_customer.html`), `Technician Sidebar` (`workspace_sidebar_technician.html`), `Admin Sidebar` (`dashboards/admin.html`).
4. **Buttons** — Variants: `Primary (#CE7F20 / #A86212)`, `Secondary Olive (#607938)`, `Outline Dark`, `Ghost`, `WhatsApp Green`, `Danger`; States: `Default`, `Hover`, `Focus`, `Disabled`.
5. **Inputs & Form Controls** — Variants: `Text Input`, `Select`, `Textarea`, `Date/Time Picker`, `File Upload (Private Media)`, `Checkbox (Consent/Warranty)`, `Radio`; States: `Default`, `Focus`, `Error`, `Disabled`.
6. **Cards** — Variants: `Service Category Card` (`category_image.html`), `Technician Profile Card`, `KPI Stat Card`, `Booking Summary Card`, `Quotation Summary Card`, `Editorial Section Block`.
7. **Status Badges** — Variants: `Booking Status (18 states)`, `Verification (PENDING/VERIFIED/REJECTED)`, `Quotation Status`, `Payment Status`, `Pricing Type (Harga Tetap / Mulai dari / Estimasi Harga / Perlu Pemeriksaan)`, `Warranty Active/Expired`.
8. **Tables** — Variants: `Booking Table`, `Verification Queue Table`, `Payment Verification Table`, `Earnings/Commission Table`, `Review Moderation Table`.
9. **Alerts & Toast Notifications** — Variants: `Success`, `Info`, `Warning`, `Danger` (Django Messages).
10. **Modal / Confirmation Dialog** — Variants: `Reschedule Modal`, `Reject/Cancel Reason Modal`, `Payment Verification Modal`, `Complaint Decision Modal`.
11. **Empty States (`templates/components/empty_state.html`)** — Variant: `Search Empty`, `List Empty`, `Notification Empty`.
12. **WhatsApp Contact Block** — Variants: `Customer -> Technician`, `Technician -> Customer`, `Admin -> Party`, `Unavailable State` ("Nomor WhatsApp belum tersedia.").

---

## 3. INVENTARIS HALAMAN AKTUAL & PENGELOMPOKAN ROLE

Sumber kebenaran: `fixit/urls.py` dan direktori `templates/`.

### 3.1 Public / Guest Interface
| Page Name | Role | URL | Purpose | Existing Components | Available Actions |
|---|---|---|---|---|---|
| **Landing Page** | Guest / All | `/` | Pengenalan FixIt, pencarian layanan, kategori, cara kerja, teknisi terverifikasi, ulasan asli, FAQ, GIF intro | Navbar, Hero Search, Category Grid, GIF Intro, Technician Cards, Review Block, FAQ Accordion, Footer | Cari layanan/teknisi, klik kategori, buka profil teknisi, daftar/login |
| **About Page** | Guest / All | `/about/` | Penjelasan latar belakang & solusi FixIt + GIF pengenalan | Navbar, Editorial 2-Col + GIF, Value Blocks, Footer | Navigasi ke Layanan / Daftar Teknisi |
| **Categories Page** | Guest / All | `/categories/` | Daftar seluruh kategori layanan aktif | Navbar, Category Grid (`category_image.html`), Empty State, Footer | Pilih kategori menuju Service Listing |
| **Service Listing** | Guest / All | `/services/` | Katalog layanan dengan filter kategori | Navbar, Filter Bar, Service List/Cards, Empty State, Footer | Filter kategori, buka Service Detail |
| **Service Detail** | Guest / All | `/services/<slug>/` | Deskripsi layanan & daftar teknisi penyedia | Navbar, Service Header, Technician Pricing Cards, Footer | Lihat tarif teknisi, buka Technician Detail / Buat Booking |
| **Technician Listing** | Guest / All | `/technicians/` | Pencarian teknisi `VERIFIED` (nama, layanan, kategori, kota) | Navbar, Search & Filter Form, Technician Cards, Pagination, Empty State, Footer | Cari/filter teknisi, tambah ke komparasi, buka detail |
| **Technician Compare** | Guest / Customer | `/technicians/compare/` | Perbandingan tarif, rating, lokasi, & ketersediaan | Navbar, Comparison Table, Footer | Bandingkan beberapa teknisi, lanjut ke Booking |
| **Technician Detail** | Guest / Customer | `/technicians/<pk>/` | Profil lengkap, 4 mode tarif layanan, portofolio, ulasan | Navbar, Profile Header, Verification Badge, Pricing Table, Portfolio Grid, Reviews, Footer | Toggle Favorit, Buat Booking langsung (`create_booking_for_technician`) |
| **Login** | Guest | `/login/` | Autentikasi multi-role | Navbar, Auth Card, Input Fields, Alert | Login & redirect otomatis sesuai role |
| **Register Choice** | Guest | `/register/` | Pilihan peran pendaftaran | Navbar, Role Choice Cards | Pilih daftar sebagai Customer atau Technician |
| **Register Customer** | Guest | `/register/customer/` | Pendaftaran akun pelanggan + WhatsApp consent | Navbar, Form Registrasi + Checkbox Consent | Submit registrasi `CUSTOMER` |
| **Register Technician** | Guest | `/register/technician/` | Pendaftaran akun teknisi + WhatsApp consent | Navbar, Form Registrasi + Checkbox Consent | Submit registrasi `TECHNICIAN` (`PENDING`) |

### 3.2 Customer Interface
| Page Name | Role | URL | Purpose | Existing Components | Available Actions |
|---|---|---|---|---|---|
| **Customer Dashboard** | Customer | `/dashboard/customer/` | Ringkasan booking, aktivitas terbaru, shortcut pesan & WhatsApp | Navbar, Customer Sidebar, KPI Cards, Active Booking List, WhatsApp Button | Buat booking, buka detail booking, chat WhatsApp teknisi |
| **Address Create** | Customer | `/addresses/create/` | Tambah alamat layanan tersimpan | Navbar, Customer Sidebar, Address Form | Simpan alamat baru |
| **Favorite Technicians** | Customer | `/favorites/` | Daftar teknisi favorit pelanggan | Navbar, Customer Sidebar, Technician Cards, Empty State | Hapus favorit, buka detail, pesan langsung |
| **Create Booking** | Customer | `/bookings/create/` & `/technicians/<id>/book/` | Form pemesanan layanan, jadwal, durasi, foto kerusakan | Navbar, Booking Form, Price/Schedule Info, File Upload | Submit booking (validasi jam kerja, kuota, slot atomik) |
| **Booking List (Customer)** | Customer | `/bookings/` | Daftar seluruh riwayat booking pelanggan | Navbar, Sidebar, Filter/List Table, Status Badges | Buka Booking Detail |
| **Booking Detail (Customer)** | Customer | `/bookings/<uuid>/` | Pusat koordinasi: snapshot tarif, timeline, quotation, payment, WhatsApp, reschedule | Navbar, Status Timeline, Snapshot Card, Quotation Block, WhatsApp Block, Reschedule Form, Action Buttons | Approve/Revise/Reject quotation, Usul/Respon jadwal, Batal, Ke Payment, Ke Job Detail, Chat WhatsApp, Rebook, Komplain |
| **Payment Create** | Customer | `/bookings/<uuid>/payment/` | Unggah bukti transfer manual (Subtotal + Fee Rp5.000) | Navbar, Payment Breakdown Card, Bank Account Info, Proof Upload Form | Upload bukti bayar ke `private_media/payments/` |
| **Payment History & Detail** | Customer | `/payments/` & `/payments/<pk>/` | Riwayat & detail status verifikasi pembayaran | Navbar, Sidebar, Payment Table, Status Badge, Private Proof Link | Lihat status verifikasi / resubmit jika ditolak |
| **Job List & Job Detail (Customer)** | Customer | `/jobs/` & `/jobs/<uuid>/` | Pantau progres & dokumentasi foto pekerjaan | Navbar, Sidebar, Job Timeline, Progress Photo Gallery, WhatsApp Block | Konfirmasi pekerjaan selesai (`job_confirm`) |
| **Add Review** | Customer | `/bookings/<uuid>/review/` | Beri rating 1–5 & ulasan setelah konfirmasi | Navbar, Star Rating Form, Textarea | Submit 1 review per booking |
| **Complaint List, Detail & Create** | Customer | `/complaints/`, `/complaints/<pk>/`, `/bookings/<uuid>/complaint/` | Pengajuan pengaduan & klaim garansi beserta bukti privat | Navbar, Sidebar, Complaint Form (+ `is_warranty_claim`), Evidence Upload, Status Log | Buat komplain, unggah bukti, pantau keputusan admin |

### 3.3 Technician Interface
| Page Name | Role | URL | Purpose | Existing Components | Available Actions |
|---|---|---|---|---|---|
| **Technician Dashboard** | Technician | `/dashboard/technician/` | Ringkasan verifikasi, order masuk, pekerjaan aktif, pendapatan terverifikasi | Navbar, Tech Sidebar, Verification Banner, KPI Cards, Active Bookings + WhatsApp | Terima/tolak order, buka detail booking/job, chat WhatsApp customer |
| **Technician Profile Settings** | Technician | `/profile/technician/` | Kelola profil profesional, kota, nomor WhatsApp, & lihat status verifikasi (`PENDING`/`VERIFIED`/`REJECTED`) + catatan penolakan | Navbar, Tech Sidebar, Profile Form, Verification Status Badge, Portfolio List | Update profil, tambah/hapus portofolio (dokumen verifikasi dapat dilihat via `/technician-documents/<id>/` jika tersedia) |
| **Portfolio Create** | Technician | `/profile/technician/portfolio/add/` | Unggah foto portofolio kerja ke storage privat | Navbar, Tech Sidebar, File Upload Form | Simpan portofolio (validasi Pillow <=5MB) |
| **Technician Services** | Technician | `/profile/technician/services/` | Pilih layanan yang ditawarkan | Navbar, Tech Sidebar, Service Selection Form | Aktifkan/pilih layanan keahlian |
| **Technician Pricing List & Edit** | Technician | `/profile/technician/pricing/` & `/<pk>/edit/` | Kelola 4 mode tarif (`FIXED`, `STARTING`, `RANGE`, `INSPECTION`) & garansi | Navbar, Tech Sidebar, Pricing Table, Pricing Form | Tambah/edit tarif, toggle aktif/nonaktif |
| **Technician Availability** | Technician | `/profile/technician/availability/` | Atur jam kerja mingguan, jam istirahat, kuota harian, & tanggal libur | Navbar, Tech Sidebar, Working Hours Form, Unavailable Date Form/List | Simpan jam kerja, tambah/hapus tanggal libur |
| **Booking List & Detail (Tech)** | Technician | `/bookings/` & `/bookings/<uuid>/` | Kelola order masuk, jadwal ulang, & buat quotation | Navbar, Tech Sidebar, Booking Detail, WhatsApp Block, Action Forms | Terima/Tolak booking, Usul/Respon jadwal, Buat Quotation, Chat WhatsApp |
| **Quotation Create** | Technician | `/bookings/<uuid>/quotation/` | Susun rincian item kerja, biaya jasa/material/tambahan, & masa berlaku | Navbar, Tech Sidebar, Dynamic Quotation Item Form | Kirim quotation (`SUBMITTED`) ke customer |
| **Job List, Detail & Update (Tech)** | Technician | `/jobs/`, `/jobs/<uuid>/`, `/jobs/<uuid>/update/` | Eksekusi pekerjaan: mulai, kirim update tahap + foto privat, selesaikan | Navbar, Tech Sidebar, Job Update Form, Stage Timeline | Start job, Upload progres, Mark complete |
| **Complaint Response** | Technician | `/complaints/<pk>/response/` | Berikan tanggapan teknisi atas komplain customer | Navbar, Tech Sidebar, Response Form | Kirim tanggapan resmi |

### 3.4 Admin Interface
| Page Name | Role | URL | Purpose | Existing Components | Available Actions |
|---|---|---|---|---|---|
| **Admin Dashboard** | Admin | `/dashboard/admin/` | Pusat metrik operasional & keuangan aktual dari MySQL | Admin Sidebar, Topbar, KPI Grid, Recent Activity Tables, Quick Links | Pantau metrik, navigasi ke antrean verifikasi/komplain/ulasan |
| **Technician Verification Queue** | Admin | `/dashboard/admin/technicians/verification/` | Antrean verifikasi dokumen teknisi `PENDING` | Admin Sidebar, Verification Table, Private Doc Preview Link, Approve/Reject Modal | Setujui (`VERIFIED`) atau Tolak (`REJECTED` + catatan) |
| **Admin Payment List & Verify** | Admin | `/admin-payments/` & `/payments/<pk>/verify/` | Verifikasi bukti transfer manual & pencatatan komisi 15% | Admin Sidebar, Payment Queue Table, Proof Preview, Verify/Reject Form | Verifikasi (`VERIFIED` + auto `Commission`) atau Tolak (`REJECTED`) |
| **Booking Detail (Admin)** | Admin | `/bookings/<uuid>/` | Inspeksi booking + kontak WhatsApp ke Customer & Technician | Booking Detail Card, Dual WhatsApp Action (`?target=customer/technician`) | Pantau status & hubungi masing-masing pihak |
| **Review List & Moderate** | Admin | `/reviews/` & `/reviews/<pk>/moderate/` | Moderasi ulasan publik (`Hide` / `Show`) | Admin Sidebar, Review Table, Moderation Toggle | Sembunyikan/tampilkan ulasan + catat log |
| **Complaint List & Decision** | Admin | `/complaints/` & `/complaints/<pk>/decision/` | Penanganan sengketa & klaim garansi | Admin Sidebar, Complaint Table, Evidence Links, Decision Form | Tetapkan keputusan akhir admin (`ComplaintStatusLog`) |
| **Django Admin** | Admin | `/admin/` | Manajemen master data (`Category`, `Service`, `PaymentAccount`, `User`, dll.) | Django Admin UI | CRUD master data & bulk actions |

### 3.5 Shared Authenticated Pages
| Page Name | Role | URL | Purpose | Existing Components | Available Actions |
|---|---|---|---|---|---|
| **Notification List** | Customer / Tech / Admin | `/notifications/` | Daftar seluruh notifikasi in-app | Navbar, Notification List, Unread Badges | Tandai dibaca satuan atau semua (`notification_mark_all_read`) |

---

## 4. PRIORITAS FRAME FIGMA

- **P0 (Wajib — Core End-to-End Flows):**
  - *Public:* Landing Page (`/`), Service Listing (`/services/`), Technician Listing (`/technicians/`), Technician Detail (`/technicians/<pk>/`), Login (`/login/`).
  - *Customer:* Customer Dashboard (`/dashboard/customer/`), Create Booking (`/bookings/create/`), Booking Detail (`/bookings/<uuid>/` — mencakup state *Quotation*, *WhatsApp*, dan *Reschedule*), Payment Create (`/bookings/<uuid>/payment/`), Job Detail (`/jobs/<uuid>/`), Add Review (`/bookings/<uuid>/review/`).
  - *Technician:* Technician Dashboard (`/dashboard/technician/`), Technician Pricing (`/profile/technician/pricing/`), Booking Detail (`/bookings/<uuid>/`), Quotation Create (`/bookings/<uuid>/quotation/`), Job Detail & Update (`/jobs/<uuid>/`, `/update/`).
  - *Admin:* Admin Dashboard (`/dashboard/admin/`), Technician Verification (`/dashboard/admin/technicians/verification/`), Admin Payment Verification (`/admin-payments/`, `/payments/<pk>/verify/`), Complaint List & Decision (`/complaints/`, `/decision/`).
- **P1 (Penting — Pendukung Marketplace):** About Page, Categories Page, Service Detail, Register Choice/Customer/Technician, Favorite List, Technician Compare, Technician Availability, Notification List, Review Moderation.
- **P2 (Pelengkap):** Address Create, Portfolio Create, Payment History/Detail, Complaint Create/Response/Detail, Admin Booking Detail (Dual WhatsApp).

---

## 5. USER FLOW & RENCANA INTERACTIVE PROTOTYPE

> **Disclaimer:** Interactive Prototype di Figma hanya mensimulasikan navigasi, modal, dan transisi status antarmuka secara visual. Prototype **tidak terhubung ke database MySQL maupun backend Django**.

### Flow A: Customer Booking Flow
1. `Landing Page` (`/`) -> klik kategori atau cari layanan -> `Technician Listing` (`/technicians/`).
2. Klik profil teknisi -> `Technician Detail` (`/technicians/<pk>/`, lihat layanan & 4 mode tarif) -> klik **Pesan Layanan**.
3. `Create Booking` (`/bookings/create/` atau `/technicians/<id>/book/`, isi jadwal, durasi, alamat, foto kerusakan) -> klik **Kirim Booking** -> status `Booking` menjadi `REQUESTED`.
4. Pada `Booking Detail (Customer)` (`/bookings/<uuid>/`), setelah teknisi menerima (`ACCEPTED`), datang (`ARRIVED`), dan melakukan pemeriksaan (`INSPECTION`) untuk layanan non-*Fixed*, status berubah menjadi `QUOTATION_SUBMITTED`.
5. Customer melihat rincian quotation -> klik **Setujui Quotation** (status `Booking` menjadi `CUSTOMER_APPROVED`, `Quotation` menjadi `APPROVED`), atau klik **Minta Revisi** (`REVISION_REQUESTED` -> `Booking` kembali ke `INSPECTION`), atau **Tolak** (`REJECTED`).
6. Dari `Booking Detail (Customer)` (jika memenuhi syarat status & `whatsapp_consent`), klik **Hubungi Teknisi via WhatsApp** (simulasi tooltip/overlay URL `wa.me`).
7. **Alur Pembayaran Manual (Terpisah dari Eksekusi Pekerjaan):**
   - Setelah ada `Quotation` berstatus `APPROVED`, Customer klik **Lakukan Pembayaran** -> `Payment Create` (`/bookings/<uuid>/payment/`).
   - Customer melihat rincian tagihan (`Subtotal Quotation + Service Fee Rp5.000`) & rekening tujuan, lalu mengunggah bukti transfer -> `Payment.status` berubah menjadi **`PROOF_SUBMITTED`** (belum terverifikasi; tidak langsung mengubah status pekerjaan).
   - Customer menunggu pemeriksaan Admin pada `Payment Detail` (`/payments/<pk>/`) atau `Payment History` (`/payments/`).
   - Admin memeriksa bukti pada `Payment Verify` (`/payments/<pk>/verify/`):
     - Jika Admin **Menyetujui (`verify`)** -> `Payment.status` menjadi **`VERIFIED`** (+ `Commission` 15% tercatat).
     - Jika Admin **Menolak (`reject` + alasan)** -> `Payment.status` menjadi **`REJECTED`** -> Customer melihat alasan penolakan dan dapat mengunggah ulang bukti di `Payment Create`.
   - Customer melihat hasil verifikasi pembayaran pada `Payment Detail` / `Booking Detail`.
8. **Alur Pemantauan & Konfirmasi Pekerjaan:**
   - Customer memantau progres & foto pekerjaan di `Job Detail` (`/jobs/<uuid>/`) saat status `IN_PROGRESS` hingga teknisi menandai `COMPLETED`.
   - Setelah status `COMPLETED`, Customer klik **Konfirmasi Pekerjaan Selesai** (`CUSTOMER_CONFIRMED` -> `Warranty` diterbitkan jika `warranty_days_snapshot > 0`) -> lanjut ke `Add Review` (`/bookings/<uuid>/review/`) atau `Complaint Create` (`/bookings/<uuid>/complaint/`).
- **Navigasi Balik:** Breadcrumb / tombol kembali ke `Customer Dashboard` (`/dashboard/customer/`) dan `Booking List` (`/bookings/`) tersedia di setiap halaman.

### Flow B: Technician Job Management Flow
1. `Technician Dashboard` (`/dashboard/technician/`) -> lihat status verifikasi (`VERIFIED`) & order baru (`REQUESTED`) -> klik **Lihat Detail**.
2. `Booking Detail (Technician)` (`/bookings/<uuid>/`) -> klik **Terima Booking** (`ACCEPTED`).
   - *Cabang Harga Tetap (`FIXED`):* Sistem otomatis membuat `Quotation` v1 (`APPROVED`). Setelah `TECHNICIAN_ON_THE_WAY` -> `ARRIVED`, teknisi dapat langsung memulai pekerjaan.
   - *Cabang Non-Fixed (`STARTING`, `RANGE`, `INSPECTION`):* Teknisi menandai `TECHNICIAN_ON_THE_WAY` -> `ARRIVED` -> `INSPECTION` -> klik **Buat Quotation**.
3. `Quotation Create` (`/bookings/<uuid>/quotation/`) -> isi item kerja, biaya jasa/material/tambahan, & masa berlaku -> klik **Kirim Quotation** -> `Quotation.status` menjadi **`SUBMITTED`** dan `Booking.status` menjadi **`QUOTATION_SUBMITTED`** *(tidak otomatis menjadi `APPROVED`)*.
4. **Menunggu Keputusan Customer (Interaksi Lintas Role):**
   - Customer meninjau quotation di `Booking Detail (Customer)`:
     - Jika Customer klik **Minta Revisi** -> `Quotation` menjadi `REVISION_REQUESTED` & `Booking` kembali ke `INSPECTION` -> Teknisi membuat quotation versi baru.
     - Jika Customer klik **Tolak** -> `Quotation` menjadi `REJECTED`.
     - Jika Customer klik **Setujui** -> `Quotation` menjadi **`APPROVED`** dan `Booking` menjadi **`CUSTOMER_APPROVED`**.
5. Setelah `Booking.status == CUSTOMER_APPROVED` (atau `ARRIVED` khusus `FIXED`), Teknisi membuka `Job Detail` (`/jobs/<uuid>/`) -> klik **Mulai / Update Pekerjaan** -> `Job Update Form` (`/jobs/<uuid>/update/`, `stage=STARTED` -> status `IN_PROGRESS`, lalu update progres + foto privat).
6. Setelah pekerjaan beres, Teknisi klik **Selesaikan Pekerjaan** (`job_complete` -> status `COMPLETED`) -> menunggu konfirmasi Customer (`CUSTOMER_CONFIRMED`).
7. Navigasi via Sidebar ke `Technician Pricing` (`/profile/technician/pricing/`), `Technician Availability` (`/profile/technician/availability/`), dan `Technician Dashboard` (memantau metrik pendapatan dari pembayaran `VERIFIED`).

### Flow C: Admin Verification Flow
1. `Admin Dashboard` (`/dashboard/admin/`) -> pantau metrik & antrean -> klik menu **Verifikasi Teknisi**.
2. `Technician Verification Queue` (`/dashboard/admin/technicians/verification/`, khusus `ADMIN`) -> pilih teknisi `PENDING` -> klik tautan dokumen privat (`/technician-documents/<id>/` untuk pratinjau) -> klik **Setujui (`VERIFIED`)** atau **Tolak (`REJECTED` + catatan)** -> status tersimpan ke `TechnicianProfile` & `TechnicianVerificationLog`, lalu teknisi melihat status terbaru pada `Technician Dashboard` / `Technician Profile Settings`.
3. Sidebar -> **Verifikasi Pembayaran** (`Admin Payment List`, `/admin-payments/`) -> pilih transaksi berstatus `PROOF_SUBMITTED` -> `Payment Verify` (`/payments/<pk>/verify/`) -> buka pratinjau bukti bayar (`/payments/<pk>/proof/`) -> klik **Verifikasi (`VERIFIED`)** (otomatis mencatat `Commission` 15%) atau **Tolak (`REJECTED` + alasan)** -> Customer menerima notifikasi & melihat hasil pada `Payment Detail`.
4. Sidebar -> **Pengaduan** (`Complaint List`, `/complaints/`) -> buka `Complaint Detail` (`/complaints/<pk>/`) -> `Complaint Decision` (`/complaints/<pk>/decision/`) -> tetapkan keputusan akhir admin (`ComplaintStatusLog`).

---

## 6. HALAMAN / FITUR YANG BELUM DAPAT DIVISUALISASIKAN

Berdasarkan audit `marketplace/models.py`, `fixit/urls.py`, dan `templates/`, entitas berikut **hanya ada di skema model database** dan **belum memiliki URL, view, maupun template aktif**, sehingga **TIDAK boleh dibuatkan frame di Figma** pada tahap *Reverse Design*:
1. `TechnicianAvailability` (model lama yang telah digantikan oleh `TechnicianWorkingHours` dan `TechnicianUnavailableDate`).
2. `TechnicianPayout` (pencairan dana/payout teknisi).
3. `Conversation` & `Message` (chat real-time internal).
4. `WarrantyClaim` (tabel klaim terpisah; saat ini klaim garansi ditangani melalui `Complaint.is_warranty_claim`).
5. `HomeAsset` & `AssetMaintenance` (manajemen aset rumah pelanggan).
6. `Voucher` & `VoucherRedemption` (sistem kupon/promo).
7. `AuditLog` (log audit umum tingkat sistem).
8. **Self-Service Upload Dokumen Verifikasi oleh Teknisi (`TechnicianDocument`):** Endpoint `/dashboard/admin/technicians/verification/` hanya dapat diakses oleh `ADMIN`, sedangkan halaman `/profile/technician/` dan `/dashboard/technician/` hanya menampilkan status verifikasi (`PENDING`/`VERIFIED`/`REJECTED`) serta catatan penolakan (belum menyediakan form unggah `TechnicianDocument` mandiri oleh teknisi).

---

## 7. REKOMENDASI STRUKTUR FILE FIGMA

Buat satu file Figma berjudul **`FixIt — Home Service Platform (Reverse Design)`** dengan 8 halaman (*Pages*) berurutan:

1. `00 - Cover & Overview` — Sampul proyek, ringkasan arsitektur peran, daftar isi, dan catatan cakupan *Reverse Design*.
2. `01 - Design System` — Color Styles, Typography (`Fraunces` & `Plus Jakarta Sans`), Spacing/Grid, Radius/Shadow, dan Master Components + Variants.
3. `02 - Public Interface` — Desktop (`1440px`) & Mobile (`375px`) untuk halaman publik & autentikasi.
4. `03 - Customer Interface` — Workspace customer dari Dashboard hingga Review & Complaint.
5. `04 - Technician Interface` — Workspace teknisi dari Dashboard, Pricing, Availability, hingga Job Update.
6. `05 - Admin Interface` — Panel admin dari Dashboard hingga Verification, Payment, Review, dan Complaint.
7. `06 - User Flow` — Diagram alur visual *Customer*, *Technician*, dan *Admin* yang menautkan frame terkait.
8. `07 - Interactive Prototype` — Salinan frame terhubung (*Flow A, B, C*) dengan *noodle connections*, modal overlay, dan simulasi transisi status.

**Konvensi Penamaan Frame:** `[Role]/[Section]/[Page-Name]/[Viewport-or-State]` (contoh: `Customer/Booking/Booking-Detail/Desktop-Quoted`, `Admin/Verification/Payment-Verify/Modal-Reject`).
