# ERD Ringkas

- User 1:1 CustomerProfile atau TechnicianProfile.
- TechnicianProfile 1:M TechnicianDocument dan TechnicianAvailability.
- TechnicianProfile M:N Service melalui TechnicianService.
- Customer User 1:M Address dan Booking.
- Booking M:1 Customer, Technician, Service, dan Address.
- Booking 1:M BookingStatusLog dan Quotation.
- Quotation 1:M QuotationItem.
- Booking 1:1 Payment, Commission, dan Review.
- Booking 1:M Complaint.
- Booking 1:1 Warranty.
- Warranty 1:M WarrantyClaim.
- Customer 1:M Favorite; Technician M:1 Favorite.
- Booking 1:1 Conversation; Conversation 1:M Message.
