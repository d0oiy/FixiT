# Architecture

Browser -> Django URL routing -> authenticated view -> Django Form/ModelForm -> Django ORM -> MySQL.

Views memeriksa role dan kepemilikan objek sebelum mutasi. Django Admin digunakan untuk operasional internal. Templates server-rendered menggunakan HTML5, Bootstrap 5, Bootstrap Icons, CSS custom, dan JavaScript vanilla.
