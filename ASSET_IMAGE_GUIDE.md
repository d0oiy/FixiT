# Panduan Gambar Card dan Slider FixIt

## Gambar kategori populer

Lokasi folder:
- `static/images/demo/categories/electrical.svg`
- `static/images/demo/categories/ac.svg`
- `static/images/demo/categories/computer.svg`
- `static/images/demo/categories/plumbing.svg`
- `static/images/demo/categories/home-improvement.svg`
- `static/images/demo/categories/appliance.svg`

Masukkan file baru ke folder tersebut, gunakan WebP/PNG/JPG, lalu sesuaikan source pada:
- `templates/public/home.html`
- `templates/public/categories.html`

Cari blok `{% if category.slug == ... %}` lalu ganti nilai path `images/demo/categories/...`.

Contoh:
```html
<img src="{% static 'images/demo/categories/electrical-real.webp' %}"
     alt="Teknisi listrik memasang instalasi rumah"
     width="480" height="300" loading="lazy">
```

Untuk slug kategori baru, tambahkan cabang `{% elif category.slug == 'slug-baru' %}` pada kedua template.

## Gambar slider homepage

Lokasi folder:
- `static/images/demo/slider/verified-technician.svg`
- `static/images/demo/slider/transparent-quotation.svg`

Ganti atau tambahkan source gambar pada section `fixitPromotions` di:
- `templates/public/home.html`

Cari `.promotion-media img`. Setiap satu slide memiliki satu `.carousel-item`, satu gambar, dan satu indikator pada `.carousel-indicators`.

## Gambar hero

Lokasi:
- `static/images/demo/hero/hero.svg`

Source template:
- `templates/public/home.html`, pada `.hero-visual img`.

Gunakan rasio mendekati 16:10 atau 800x620 untuk hasil terbaik.
