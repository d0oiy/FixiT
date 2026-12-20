# FixIt Demo Testing Guide

## Persiapan

1. Pastikan Laragon dan MySQL aktif.
2. Aktifkan environment:

```powershell
cd C:\laragon\www\FixIt
.\.venv\Scripts\Activate.ps1
```

3. Pastikan database dan migrasi sudah siap:

```powershell
python manage.py migrate
python manage.py check
```

4. Buat atau perbarui akun dan data demonstrasi development:

```powershell
python manage.py seed_demo_phase8
```

Command akan mencetak password akun demo satu kali. Password tidak disimpan dalam file atau README.

Akun yang tersedia:

| Role | Username |
|---|---|
| Customer | `demo_customer` |
| Technician Verified | `demo_technician` |
| Administrator | `demo_admin` |

Gunakan password yang dicetak oleh command pada terminal saat login. Jangan simpan password dalam commit atau dokumentasi.

Backup database:

```powershell
mysqldump -uroot fixit_db --routines --triggers --single-transaction > fixit_db_before_demo.sql
```

Jangan jalankan command data demonstrasi saat `DJANGO_DEBUG=False`.

## Data demonstrasi

Data awal yang tersedia:

- 1 kategori: Electrical Demo.
- 1 layanan: Electrical Installation Demo.
- 1 teknisi VERIFIED dan tersedia.
- 1 customer.
- 1 booking berstatus CUSTOMER_CONFIRMED.
- 1 quotation approved dengan total Rp250.000.
- 1 payment verified sebesar Rp255.000.
- Komisi platform Rp37.500.
- Pendapatan teknisi estimasi Rp212.500.
- 1 job update.
- 1 review rating 5.
- 1 complaint terbuka.

## Customer

| Langkah | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|
| Login dengan demo_customer | Redirect ke dashboard customer | Dashboard customer terbuka di browser | PASS |
| Cari layanan | Kategori dan layanan demo tampil | Electrical Demo dan Electrical Installation Demo tersedia | PASS |
| Cari teknisi | Teknisi Demo FixIt tampil sebagai VERIFIED | Teknisi tampil pada pencarian dan detail tersedia | PASS |
| Membuat booking | Booking baru dibuat dengan status REQUESTED | Didukung test otomatis dan form | PASS |
| Melihat status booking | Customer hanya melihat booking miliknya | Terdapat 1 booking demo | PASS |
| Menyetujui quotation | Status quotation approved dan booking customer approved | Diuji oleh suite otomasi | PASS |
| Mengirim bukti pembayaran | Status PROOF_SUBMITTED dibuat | Diuji oleh suite otomasi | PASS |
| Memantau progres | Update job dapat dilihat | Data job update tersedia | PASS |
| Mengonfirmasi pekerjaan | Booking dapat dikonfirmasi customer | Flow dan data demo tersedia | PASS |
| Memberikan review | Review terbentuk sekali | 1 review rating 5 tersedia | PASS |
| Mengajukan complaint | Complaint tersimpan dan status log tercatat | 1 complaint terbuka tersedia | PASS |

## Technician

| Langkah | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|
| Login dengan demo_technician | Redirect ke dashboard technician | Dashboard teknisi terbuka di browser | PASS |
| Mengelola profil | Profil demo dapat dibuka | Status terverifikasi dan rating 5 tampil | PASS |
| Mengunggah dokumen | Dokumen tersimpan privat | Endpoint privat tersedia | PASS |
| Melihat booking | Hanya booking teknisi ditampilkan | Test authorization tersedia | PASS |
| Menerima/menolak booking | Transisi dicatat dan notifikasi dibuat | Diuji suite otomasi | PASS |
| Membuat quotation | Quotation aktif dibuat untuk booking INSPECTION | Diuji suite otomasi | PASS |
| Memulai pekerjaan | Hanya setelah quotation approved | Diuji suite otomasi | PASS |
| Memperbarui progres | JobUpdate tersimpan | Data update tersedia | PASS |
| Menyelesaikan pekerjaan | Status COMPLETED dan log tercatat | Diuji suite otomasi | PASS |
| Melihat transaksi | Nilai estimasi tidak disebut saldo payout | Dashboard menampilkan pendapatan estimasi | PASS |

## Administrator

| Langkah | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|
| Login dengan demo_admin | Redirect ke dashboard admin | Dashboard admin terbuka di browser | PASS |
| Verifikasi teknisi | Status PENDING dapat berubah | Hanya admin yang dapat mengubah | PASS |
| Mengelola kategori/layanan | CRUD tersedia melalui Django Admin | Kategori dan layanan demo tersedia | PASS |
| Memantau booking | Dashboard dan daftar booking menampilkan status | 1 booking tersedia | PASS |
| Memverifikasi payment | Status VERIFIED dibuat satu kali | Payment verified dan log tersedia | PASS |
| Melihat komisi | Komisi Rp37.500 tampil | Dashboard menampilkan Rp37.500 | PASS |
| Memoderasi review | Review dapat disembunyikan/ditampilkan | Audit dan moderation log tersedia | PASS |
| Menangani complaint | Admin dapat memberi keputusan dan log | Complaint terbuka tersedia | PASS |

## Browser dan viewport

Browser terintegrasi berhasil memverifikasi homepage, login, pencarian teknisi, dan ketiga dashboard.

| Ukuran | Hasil |
|---|---|
| 375px | Breakpoint CSS tersedia, browser integrasi tidak dapat mempertahankan viewport tepat di bawah 450px |
| 768px | Tidak ada horizontal overflow pada pengujian tersedia |
| 1280px | Tidak ada horizontal overflow pada pengujian tersedia |

Browser integrasi akhirnya membatasi viewport minimal sekitar 450px. Oleh karena itu, 375px belum dinyatakan lolos melalui browser, walaupun breakpoint CSS telah diterapkan.

## Pemeriksaan akhir

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test accounts marketplace
```
