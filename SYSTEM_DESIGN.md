# FixIt System Design

## Arsitektur
FixIt menggunakan Django monolith modular dengan dua aplikasi:
- `accounts`: custom user, tiga role, profil teknisi, alamat.
- `marketplace`: kategori, layanan, pesanan, quotation, transaksi, ulasan, pengaduan, dan audit.

Alur server-side menggunakan Django ORM, Forms/ModelForms, authentication middleware, Django Messages, dan role checks pada setiap view.

## Role
- Customer: mencari layanan, membuat pesanan, menyetujui quotation, membayar, mengulas.
- Technician: menerima pesanan, mengirim quotation, memperbarui status, melihat pendapatan.
- Admin: verifikasi teknisi, mengelola master data dan transaksi melalui Django Admin/dashboard.

## Direktori
`fixit/` berisi konfigurasi, `accounts/` dan `marketplace/` berisi domain apps, `templates/` berisi UI, `static/` berisi CSS, dan `media/` menyimpan unggahan.

## Risiko Teknis
- Perlu MySQL Laragon aktif dengan kredensial yang tersedia di `.env`.
- Approval quotation dan transisi status harus tetap divalidasi di server.
- Pembayaran dari integrasi eksternal memerlukan provider berbayar dan persetujuan; implementasi lokal menggunakan bukti transfer.
