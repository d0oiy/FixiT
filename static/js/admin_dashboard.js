document.addEventListener('DOMContentLoaded', function () {
    var shell = document.querySelector('.fixit-admin-shell');
    var toggle = document.querySelector('#adminSidebarToggle');
    var overlay = document.querySelector('#adminOverlay');

    if (shell && toggle) {
        toggle.addEventListener('click', function () {
            if (window.innerWidth <= 767) {
                var isOpen = shell.classList.toggle('mobile-sidebar-open');
                toggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
            } else {
                var isCollapsed = shell.classList.toggle('sidebar-collapsed');
                toggle.setAttribute('aria-expanded', isCollapsed ? 'false' : 'true');
            }
        });
    }

    if (shell && overlay) {
        overlay.addEventListener('click', function () {
            shell.classList.remove('mobile-sidebar-open');
            if (toggle) toggle.setAttribute('aria-expanded', 'false');
        });
    }

    // Close mobile sidebar on Escape (R-26, R-32)
    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && shell && shell.classList.contains('mobile-sidebar-open')) {
            shell.classList.remove('mobile-sidebar-open');
            if (toggle) {
                toggle.setAttribute('aria-expanded', 'false');
                toggle.focus();
            }
        }
    });

    window.addEventListener('resize', function () {
        if (!shell) return;
        if (window.innerWidth > 767) {
            shell.classList.remove('mobile-sidebar-open');
            if (toggle) {
                toggle.setAttribute('aria-expanded', shell.classList.contains('sidebar-collapsed') ? 'false' : 'true');
            }
        }
    });

    // Compute proportional bar widths for status distribution using real data attributes
    var statusRows = document.querySelectorAll('[data-status-count]');
    var maxCount = 0;
    statusRows.forEach(function (row) {
        var val = parseInt(row.getAttribute('data-status-count'), 10) || 0;
        if (val > maxCount) maxCount = val;
    });
    if (maxCount > 0) {
        statusRows.forEach(function (row) {
            var val = parseInt(row.getAttribute('data-status-count'), 10) || 0;
            var fill = row.querySelector('.fixit-admin-status-bar-fill');
            if (fill) {
                fill.style.width = Math.max(4, Math.round((val / maxCount) * 100)) + '%';
            }
        });
    }
});
