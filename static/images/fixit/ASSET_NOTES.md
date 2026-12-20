# FixIt Visual Assets Notes

All assets in `static/images/fixit/` are local static files optimized for FixIt (no external hotlinks).

## Editorial Photographs (Generated Locally & Optimized to WebP)
- `hero-home-service.webp` (1152x657, 46.0 KB) — Hero editorial image: Indonesian technician inspecting a residential split AC unit in natural daylight.
- `cat-electrical.webp` (960x720, 66.6 KB) — Electrical category: electrician testing a residential breaker panel with a digital multimeter.
- `cat-ac.webp` (960x720, 36.7 KB) — Air Conditioner category: technician cleaning a wall-mounted split AC filter.
- `cat-computer.webp` (960x720, 50.3 KB) — Computer & IT category: technician inspecting a laptop on a home desk.
- `cat-home-improvement.webp` (960x720, 41.9 KB) — Home Improvement category: craftsperson finishing and checking an interior plaster wall.
- `cat-appliance.webp` (960x720, 56.8 KB) — Home Appliances category: technician inspecting a front-load washing machine.

## Technical Vector Illustration
- `cat-plumbing.svg` (960x720) — Plumbing & Sanitation category: original architectural flat-vector illustration of a ceramic basin, P-trap, and shut-off valve matching FixIt's palette. Used because image-generation quota (`RESOURCE_EXHAUSTED`) was reached before generating the plumbing photograph.

## Technician Identity Policy
- Database technicians with uploaded avatars display their real `technician.user.avatar.url`.
- Technicians without uploaded avatars display an initial-based monogram tile (`.fx-monogram`), never fabricated stock portraits.
