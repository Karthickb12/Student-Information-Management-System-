document.addEventListener('DOMContentLoaded', function() {
    // Theme toggle with localStorage persistence
    const themeToggle = document.getElementById('themeToggle');
    const body = document.body;

    // Load initial theme from localStorage
    if (localStorage.getItem('theme') === 'dark') {
        body.classList.add('dark-mode');
        if (themeToggle) themeToggle.innerHTML = '<i class="bi bi-sun-fill"></i>';
    } else {
        body.classList.remove('dark-mode');
        if (themeToggle) themeToggle.innerHTML = '<i class="bi bi-moon-fill"></i>';
    }

    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            body.classList.toggle('dark-mode');
            if (body.classList.contains('dark-mode')) {
                localStorage.setItem('theme', 'dark');
                themeToggle.innerHTML = '<i class="bi bi-sun-fill"></i>';
            } else {
                localStorage.setItem('theme', 'light');
                themeToggle.innerHTML = '<i class="bi bi-moon-fill"></i>';
            }
        });
    }

    // Sidebar Toggle
    const menuToggle = document.getElementById('menu-toggle');
    const wrapper = document.getElementById('wrapper');
    if (menuToggle && wrapper) {
        menuToggle.addEventListener('click', function(e) {
            e.preventDefault();
            wrapper.classList.toggle('toggled');
        });
    }

    // Confirmation dialog before delete actions
    const deleteButtons = document.querySelectorAll('.confirm-delete');
    deleteButtons.forEach(btn => {
        btn.addEventListener('click', function(e) {
            if (!confirm('Are you sure you want to delete this item? This action is permanent.')) {
                e.preventDefault();
            }
        });
    });

    // Loading spinner overlay toggle on form submissions
    const forms = document.querySelectorAll('form:not(.no-loader)');
    const spinner = document.getElementById('loadingSpinner');
    forms.forEach(form => {
        form.addEventListener('submit', () => {
            if (spinner) {
                spinner.style.display = 'flex';
            }
        });
    });

    // Client-side search/filter on student lists (optional helper)
    const searchInput = document.getElementById('clientSearch');
    const targetTable = document.getElementById('clientSearchTable');
    if (searchInput && targetTable) {
        const rows = Array.from(targetTable.tBodies[0].rows);
        searchInput.addEventListener('input', function(e) {
            const term = e.target.value.trim().toLowerCase();
            rows.forEach(row => {
                const text = Array.from(row.cells).map(c => c.textContent).join(' ').toLowerCase();
                row.style.display = text.includes(term) ? '' : 'none';
            });
        });
    }

    // Close toasts automatically after 5 seconds
    const toastElements = document.querySelectorAll('.toast');
    toastElements.forEach(toastEl => {
        setTimeout(() => {
            const bsToast = new bootstrap.Toast(toastEl);
            bsToast.hide();
        }, 5000);
    });
});
