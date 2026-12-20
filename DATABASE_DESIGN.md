# Database Design

Database utama: `fixit_db` di MySQL.

## Entitas Utama
User, CustomerProfile, TechnicianProfile, TechnicianDocument, Address, Category, Service, TechnicianService, TechnicianAvailability, Booking, BookingStatusLog, Quotation, QuotationItem, Payment, Commission, TechnicianPayout, Review, Favorite, Conversation, Message, Notification, Complaint, Warranty, WarrantyClaim, HomeAsset, AssetMaintenance, Voucher, VoucherRedemption, dan AuditLog.

## Konvensi
- Nominal menggunakan `DecimalField`.
- Waktu menggunakan `DateTimeField`.
- Identitas publik pesanan menggunakan `UUIDField`.
- Kunci foreign key menggunakan `ForeignKey`/`OneToOneField` dan relasi many-to-many hanya jika diperlukan.
- Status pesanan dicatat pada `BookingStatusLog`.
