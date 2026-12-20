document.addEventListener('DOMContentLoaded', function () {
    // 1. Sticky header subtle scroll border
    var header = document.querySelector('.fixit-header');
    if (header) {
        var onScroll = function () {
            header.classList.toggle('is-scrolled', window.scrollY > 10);
        };
        onScroll();
        window.addEventListener('scroll', onScroll, { passive: true });
    }

    // 2. Empty search validation (keeps focus instead of empty query navigation)
    document.querySelectorAll('[data-fixit-search]').forEach(function (form) {
        form.addEventListener('submit', function (event) {
            var input = form.querySelector('input[name="q"]');
            if (!input || input.value.trim() === '') {
                event.preventDefault();
                if (input) input.focus();
            }
        });
    });

    // 3. Mobile nav collapse aria-expanded sync + Escape close
    var menuButton = document.querySelector('.fixit-menu-btn');
    var navCollapse = document.querySelector('#mainNav');
    if (menuButton && navCollapse) {
        navCollapse.addEventListener('shown.bs.collapse', function () {
            menuButton.setAttribute('aria-expanded', 'true');
        });
        navCollapse.addEventListener('hidden.bs.collapse', function () {
            menuButton.setAttribute('aria-expanded', 'false');
        });
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && navCollapse.classList.contains('show') && typeof bootstrap !== 'undefined') {
                var instance = bootstrap.Collapse.getInstance(navCollapse);
                if (instance) instance.hide();
                menuButton.focus();
            }
        });
    }

    // 4. Customer / Technician workspace mobile sidebar drawer (Escape + overlay)
    var wsShell = document.querySelector('.fx-ws-shell');
    var wsToggle = document.querySelector('[data-ws-toggle]');
    var wsOverlay = document.querySelector('[data-ws-overlay]');
    if (wsShell && wsToggle) {
        var closeWs = function (returnFocus) {
            wsShell.classList.remove('is-sidebar-open');
            wsToggle.setAttribute('aria-expanded', 'false');
            if (returnFocus) wsToggle.focus();
        };
        wsToggle.addEventListener('click', function () {
            var open = wsShell.classList.toggle('is-sidebar-open');
            wsToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        });
        if (wsOverlay) {
            wsOverlay.addEventListener('click', function () {
                closeWs(true);
            });
        }
        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && wsShell.classList.contains('is-sidebar-open')) {
                closeWs(true);
            }
        });
        window.addEventListener('resize', function () {
            if (window.innerWidth > 899) {
                wsShell.classList.remove('is-sidebar-open');
                wsToggle.setAttribute('aria-expanded', 'false');
            }
        });
    }

    // 5. Landing page interactive Service Experience stage tabs (keyboard + mouse)
    var stageTabs = Array.prototype.slice.call(document.querySelectorAll('[data-stage-tab]'));
    var stagePanels = Array.prototype.slice.call(document.querySelectorAll('[data-stage-panel]'));
    if (stageTabs.length && stagePanels.length) {
        var activateStage = function (targetId, moveFocus) {
            stageTabs.forEach(function (tab) {
                var active = tab.getAttribute('data-stage-tab') === targetId;
                tab.setAttribute('aria-selected', active ? 'true' : 'false');
                tab.setAttribute('tabindex', active ? '0' : '-1');
                if (active && moveFocus) tab.focus();
            });
            stagePanels.forEach(function (panel) {
                var active = panel.getAttribute('data-stage-panel') === targetId;
                panel.hidden = !active;
            });
        };

        stageTabs.forEach(function (tab, index) {
            tab.addEventListener('click', function () {
                activateStage(tab.getAttribute('data-stage-tab'), false);
            });
            tab.addEventListener('keydown', function (event) {
                if (event.key === 'ArrowDown' || event.key === 'ArrowRight') {
                    event.preventDefault();
                    var next = stageTabs[(index + 1) % stageTabs.length];
                    activateStage(next.getAttribute('data-stage-tab'), true);
                } else if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') {
                    event.preventDefault();
                    var prev = stageTabs[(index - 1 + stageTabs.length) % stageTabs.length];
                    activateStage(prev.getAttribute('data-stage-tab'), true);
                } else if (event.key === 'Home') {
                    event.preventDefault();
                    activateStage(stageTabs[0].getAttribute('data-stage-tab'), true);
                } else if (event.key === 'End') {
                    event.preventDefault();
                    activateStage(stageTabs[stageTabs.length - 1].getAttribute('data-stage-tab'), true);
                }
            });
        });
    }

    // 6. Accessible FAQ Accordion
    document.querySelectorAll('[data-faq-trigger]').forEach(function (trigger) {
        trigger.addEventListener('click', function () {
            var targetId = trigger.getAttribute('aria-controls');
            var panel = targetId ? document.getElementById(targetId) : null;
            if (!panel) return;
            var isExpanded = trigger.getAttribute('aria-expanded') === 'true';
            trigger.setAttribute('aria-expanded', isExpanded ? 'false' : 'true');
            panel.hidden = isExpanded;
        });
    });

    // 7. Subtle scroll reveal (progressive enhancement, honors prefers-reduced-motion)
    var prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var revealItems = document.querySelectorAll('.fx-reveal');
    if (revealItems.length && !prefersReduced && 'IntersectionObserver' in window) {
        document.documentElement.classList.add('js-reveal-ready');
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12, rootMargin: '0px 0px -30px 0px' });
        revealItems.forEach(function (el) { observer.observe(el); });
    }

    // 8. Live image upload preview for file inputs
    document.querySelectorAll('input[type="file"][accept*="image"], input[type="file"][name="avatar"], input[type="file"][name="photo"], input[type="file"][name="proof"], input[type="file"][name="damage_photo"], input[type="file"][name="evidence"]').forEach(function (input) {
        input.addEventListener('change', function () {
            if (!input.files || !input.files[0]) return;
            var file = input.files[0];
            if (!file.type || file.type.indexOf('image/') !== 0) return;
            var container = input.closest('.mb-3');
            if (!container) return;
            var preview = container.querySelector('.upload-preview');
            if (!preview) {
                preview = document.createElement('img');
                preview.className = 'upload-preview mt-2';
                preview.width = 180;
                preview.height = 120;
                preview.style.objectFit = 'cover';
                preview.style.borderRadius = '10px';
                preview.style.border = '1px solid #DCE5E2';
                preview.setAttribute('alt', 'Pratinjau gambar yang dipilih');
                container.appendChild(preview);
            }
            preview.src = URL.createObjectURL(file);
        });
    });

    // 9. Prevent broken image icons for category/service photos
    document.querySelectorAll('img[data-fallback]').forEach(function (image) {
        image.addEventListener('error', function () {
            if (image.dataset.fallbackApplied) return;
            image.dataset.fallbackApplied = 'true';
            image.src = image.dataset.fallback;
        }, { once: true });
    });

    // 10. Auto-scroll focused inputs cleanly on small screens
    document.querySelectorAll('input, select, textarea').forEach(function (field) {
        field.addEventListener('focus', function () {
            if (window.innerWidth <= 767) {
                window.setTimeout(function () {
                    field.scrollIntoView({ block: 'center', behavior: 'smooth' });
                }, 220);
            }
        });
    });

    // 11. Subtle loading feedback + confirmation for destructive actions
    document.querySelectorAll('form[method="post"]').forEach(function (form) {
        form.addEventListener('submit', function (event) {
            var confirmMsg = form.getAttribute('data-confirm');
            if (!confirmMsg && event.submitter) {
                confirmMsg = event.submitter.getAttribute('data-confirm');
            }
            if (confirmMsg && !window.confirm(confirmMsg)) {
                event.preventDefault();
                return;
            }
            var submitBtn = form.querySelector('button[type="submit"]:not([name]), button:not([type]):not([name])');
            if (submitBtn && !submitBtn.disabled) {
                window.setTimeout(function () {
                    submitBtn.setAttribute('aria-busy', 'true');
                }, 0);
            }
        });
    });
});
