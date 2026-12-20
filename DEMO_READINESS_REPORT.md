# FixIt Demo Readiness Report

Tanggal pemeriksaan: 11 Desember 2026

## 1. Akun demonstrasi

Akun demonstrasi development-only:

- `demo_customer`
- `demo_technician`
- `demo_admin`

Password tidak ditulis dalam dokumen ini. Password dibuat acak oleh `python manage.py seed_demo_phase8` dan hanya dicetak satu kali ke terminal.

Demo technician status:

- Verified.
- Available.
- Profil lengkap.
- Memiliki satu kategori dan satu layanan aktif.
- Rating awal demonstrasi 5.

## 2. Backup

Backup database berhasil dibuat:

- `fixit_db_before_demo.sql`
- Ukuran backup pada pemeriksaan: 161430 bytes.

File backup tidak digunakan sebagai data produksi dan diabaikan oleh Git.

## 3. Data demonstrasi

Data live yang terverifikasi:

- Booking: 1.
- Booking status: CUSTOMER_CONFIRMED.
- Quotation: 1, APPROVED.
- Total quotation: Rp250.000.
- Payment: 1, VERIFIED.
- Total customer: Rp255.000.
- Komisi: Rp37.500.
- Estimasi pendapatan teknisi: Rp212.500.
- Job update: 1.
- Review: 1, rating 5.
- Complaint: 1, OPEN.

Data tersebut dibuat hanya melalui command development dengan pengecekan `DJANGO_DEBUG=True`.

## 4. Browser verification

Berhasil dibuka:

- Homepage.
- Login.
- Customer dashboard.
- Technician dashboard.
- Admin dashboard.
- Technician search menampilkan Teknisi Demo FixIt.

Browser berhasil melakukan login dan logout ketiga role.

Tidak ditemukan:

- Browser console error pada pemeriksaan halaman utama.
- Horizontal overflow pada homepage dan pencarian pada viewport yang benar-benar dapat diuji.

Viewport 375px belum dapat dipastikan karena browser integrasi membatasi viewport aktual minimum sekitar 450px. Breakpoint CSS telah tersedia untuk 375px.

## 5. Test verification

Hasil akhir:

- `python manage.py check`: PASS.
- `python manage.py makemigrations --check --dry-run`: PASS.
- `python manage.py test accounts marketplace`: 83 test PASS.
- `pip check`: PASS.
- MySQL migrations 0001–0009: applied.

## 6. Masalah yang masih ditemukan

- Password demo bersifat acak dan harus diperbarui kembali setiap rerun seed command.
- Manual acceptance untuk seluruh alur browser belum dijalankan satu persatu oleh manusia; sebagian jalur telah dibuktikan oleh automated test.
- Browser integrasi tidak mendukung 375px tepat pada sesi ini.
- Belum tersedia payout nyata; pendapatan teknisi hanya estimasi snapshot.
- Tidak ada payment gateway atau pencairan payout.
- Seed demo tidak boleh dijalankan pada production karena ada pembatasan `DJANGO_DEBUG=True`.

## 7. Kesiapan demonstrasi

Status: **READY WITH LIMITATIONS**

Proyek siap didemonstrasikan untuk:

- Login tiga role.
- Pencarian dan profil teknisi.
- Dashboard setiap role.
- Data booking, quotation, payment, commission, review, job update, dan complaint demo.
- Test otomatis dan responsibilitas keamanan utama.

Batas presentasi:

- Lakukan langkah demonstrasi manual untuk alur yang belum diklik seluruhnya di browser.
- Gunakan browser desktop dan setidaknya 768px/1280px.
- Jangan menyebut pendapatan teknisi sebagai dana yang sudah diterima sebelum payout.
