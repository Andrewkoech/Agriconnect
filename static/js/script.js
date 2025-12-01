// AgriConnect Dashboard Analytics and Interactivity

// Core functionality for AgriConnect

// Constants
const API_ENDPOINTS = {
    users: '/api/users',
    products: '/api/products',
    orders: '/api/orders'
};

// Utility Functions
const showNotification = (message, type = 'success') => {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type} fade-in`;
    toast.innerHTML = `
        <div class="toast-header">
            <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
            <strong class="me-auto">Notification</strong>
            <button type="button" class="btn-close" onclick="this.parentElement.parentElement.remove()"></button>
        </div>
        <div class="toast-body">${message}</div>
    `;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 5000);
};

// Loading State Management
const loadingState = {
    show: () => {
        const loader = document.createElement('div');
        loader.className = 'loading-overlay';
        loader.innerHTML = '<div class="spinner"></div>';
        document.body.appendChild(loader);
    },
    hide: () => {
        const loader = document.querySelector('.loading-overlay');
        if (loader) loader.remove();
    }
};

// Data Validation
const validators = {
    required: value => !!value || 'This field is required',
    email: value => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value) || 'Invalid email format',
    phone: value => /^\+?[\d\s-]{10,}$/.test(value) || 'Invalid phone number',
    password: value => value.length >= 6 || 'Password must be at least 6 characters'
};

// Form Handling
class FormHandler {
    constructor(formId) {
        this.form = document.getElementById(formId);
        this.submitButton = this.form.querySelector('button[type="submit"]');
        this.setupListeners();
    }

    setupListeners() {
        this.form.addEventListener('submit', this.handleSubmit.bind(this));
        this.form.addEventListener('input', this.validateField.bind(this));
    }

    async handleSubmit(event) {
        event.preventDefault();
        if (!this.validateForm()) return;

        const formData = new FormData(this.form);
        const data = Object.fromEntries(formData.entries());

        try {
            loadingState.show();
            const response = await this.submitData(data);
            if (response.ok) {
                showNotification('Form submitted successfully!');
                this.form.reset();
            } else {
                throw new Error('Submission failed');
            }
        } catch (error) {
            showNotification(error.message, 'error');
        } finally {
            loadingState.hide();
        }
    }

    validateField(event) {
        const field = event.target;
        const validations = field.dataset.validate?.split(' ') || [];
        let isValid = true;
        let errorMessage = '';

        validations.forEach(validation => {
            if (validators[validation]) {
                const result = validators[validation](field.value);
                if (result !== true) {
                    isValid = false;
                    errorMessage = result;
                }
            }
        });

        this.toggleFieldError(field, isValid, errorMessage);
        this.updateSubmitButton();
    }

    toggleFieldError(field, isValid, message) {
        const errorDiv = field.nextElementSibling;
        if (!isValid) {
            if (!errorDiv || !errorDiv.classList.contains('error-message')) {
                const div = document.createElement('div');
                div.className = 'error-message text-danger';
                div.textContent = message;
                field.parentNode.insertBefore(div, field.nextSibling);
            } else {
                errorDiv.textContent = message;
            }
            field.classList.add('is-invalid');
        } else {
            if (errorDiv?.classList.contains('error-message')) {
                errorDiv.remove();
            }
            field.classList.remove('is-invalid');
        }
    }

    validateForm() {
        let isValid = true;
        this.form.querySelectorAll('input, select, textarea').forEach(field => {
            const event = { target: field };
            this.validateField(event);
            if (field.classList.contains('is-invalid')) {
                isValid = false;
            }
        });
        return isValid;
    }

    updateSubmitButton() {
        this.submitButton.disabled = this.form.querySelector('.is-invalid') !== null;
    }

    async submitData(data) {
        const endpoint = this.form.action;
        const method = this.form.method.toUpperCase();
        return await fetch(endpoint, {
            method,
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-Token': document.querySelector('meta[name="csrf-token"]').content
            },
            body: JSON.stringify(data)
        });
    }
}

// Table Management
class TableManager {
    constructor(tableId) {
        this.table = document.getElementById(tableId);
        this.setupSort();
        this.setupSearch();
    }

    setupSort() {
        this.table.querySelectorAll('th[data-sort]').forEach(header => {
            header.addEventListener('click', () => this.sortTable(header));
        });
    }

    setupSearch() {
        const searchInput = document.querySelector(`[data-search="${this.table.id}"]`);
        if (searchInput) {
            searchInput.addEventListener('input', (e) => this.searchTable(e.target.value));
        }
    }

    sortTable(header) {
        const column = header.cellIndex;
        const type = header.dataset.sort;
        const rows = Array.from(this.table.querySelectorAll('tbody tr'));
        const direction = header.classList.contains('sort-asc') ? -1 : 1;

        rows.sort((a, b) => {
            const aVal = a.cells[column].textContent;
            const bVal = b.cells[column].textContent;
            return this.compare(aVal, bVal, type) * direction;
        });

        this.table.querySelectorAll('th').forEach(th => th.classList.remove('sort-asc', 'sort-desc'));
        header.classList.add(direction === 1 ? 'sort-asc' : 'sort-desc');

        const tbody = this.table.querySelector('tbody');
        tbody.innerHTML = '';
        rows.forEach(row => tbody.appendChild(row));
    }

    compare(a, b, type) {
        switch (type) {
            case 'number':
                return parseFloat(a) - parseFloat(b);
            case 'date':
                return new Date(a) - new Date(b);
            default:
                return a.localeCompare(b);
        }
    }

    searchTable(query) {
        const rows = this.table.querySelectorAll('tbody tr');
        const lowercaseQuery = query.toLowerCase();

        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(lowercaseQuery) ? '' : 'none';
        });
    }
}

// Load Charts on Admin Dashboard
document.addEventListener('DOMContentLoaded', function() {
    // Check if we're on admin dashboard
    if (document.getElementById('categoryChart')) {
        loadAdminCharts();
    }
    
    // Initialize tooltips
    const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltips.forEach(tooltip => {
        new bootstrap.Tooltip(tooltip);
    });
    
    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });
});

// Load Admin Dashboard Charts
async function loadAdminCharts() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        // Category Distribution Chart
        const categoryCtx = document.getElementById('categoryChart');
        if (categoryCtx) {
            new Chart(categoryCtx, {
                type: 'doughnut',
                data: {
                    labels: data.categories.map(c => c.name),
                    datasets: [{
                        label: 'Products by Category',
                        data: data.categories.map(c => c.count),
                        backgroundColor: [
                            '#2ecc71',
                            '#27ae60',
                            '#a8e6cf',
                            '#3498db',
                            '#f39c12',
                            '#e74c3c'
                        ],
                        borderWidth: 2,
                        borderColor: '#fff'
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        },
                        title: {
                            display: true,
                            text: 'Product Categories Distribution'
                        }
                    }
                }
            });
        }
        
        // User Roles Chart
        const rolesCtx = document.getElementById('rolesChart');
        if (rolesCtx) {
            new Chart(rolesCtx, {
                type: 'bar',
                data: {
                    labels: data.roles.map(r => r.name.charAt(0).toUpperCase() + r.name.slice(1)),
                    datasets: [{
                        label: 'Number of Users',
                        data: data.roles.map(r => r.count),
                        backgroundColor: '#2ecc71',
                        borderColor: '#27ae60',
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                stepSize: 1
                            }
                        }
                    },
                    plugins: {
                        legend: {
                            display: false
                        },
                        title: {
                            display: true,
                            text: 'Users by Role'
                        }
                    }
                }
            });
        }
        
    } catch (error) {
        console.error('Error loading charts:', error);
    }
}

// Confirm before deleting/suspending
function confirmAction(message) {
    return confirm(message);
}

// Search functionality for tables
function searchTable(inputId, tableId) {
    const input = document.getElementById(inputId);
    const table = document.getElementById(tableId);
    const filter = input.value.toUpperCase();
    const rows = table.getElementsByTagName('tr');
    
    for (let i = 1; i < rows.length; i++) {
        const cells = rows[i].getElementsByTagName('td');
        let found = false;
        
        for (let j = 0; j < cells.length; j++) {
            if (cells[j].textContent.toUpperCase().indexOf(filter) > -1) {
                found = true;
                break;
            }
        }
        
        rows[i].style.display = found ? '' : 'none';
    }
}

// Form validation
function validateProductForm() {
    const name = document.getElementById('productName').value.trim();
    const price = parseFloat(document.getElementById('productPrice').value);
    const quantity = parseFloat(document.getElementById('productQuantity').value);
    
    if (!name) {
        alert('Please enter product name');
        return false;
    }
    
    if (price <= 0) {
        alert('Price must be greater than 0');
        return false;
    }
    
    if (quantity <= 0) {
        alert('Quantity must be greater than 0');
        return false;
    }
    
    return true;
}

// Format currency
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-KE', {
        style: 'currency',
        currency: 'KES'
    }).format(amount);
}

// Format date
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-KE', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

// Real-time market price updates (simulated)
function updateMarketPrices() {
    const priceElements = document.querySelectorAll('.market-price');
    priceElements.forEach(element => {
        const currentPrice = parseFloat(element.dataset.price);
        // Simulate small price fluctuations (±5%)
        const fluctuation = (Math.random() - 0.5) * 0.1;
        const newPrice = currentPrice * (1 + fluctuation);
        element.textContent = formatCurrency(newPrice);
    });
}

// Set interval for price updates (every 30 seconds)
if (document.querySelector('.market-price')) {
    setInterval(updateMarketPrices, 30000);
}

// Smooth scroll for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        e.preventDefault();
        const target = document.querySelector(this.getAttribute('href'));
        if (target) {
            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }
    });
});

// Add animation on scroll
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('fade-in');
        }
    });
}, observerOptions);

document.querySelectorAll('.card, .stat-card').forEach(el => {
    observer.observe(el);
});

// Print functionality
function printPage() {
    window.print();
}

// Export table to CSV
function exportTableToCSV(tableId, filename) {
    const table = document.getElementById(tableId);
    let csv = [];
    const rows = table.querySelectorAll('tr');
    
    rows.forEach(row => {
        const cols = row.querySelectorAll('td, th');
        const csvRow = Array.from(cols).map(col => col.textContent.trim());
        csv.push(csvRow.join(','));
    });
    
    const csvContent = csv.join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    // Initialize form handlers
    document.querySelectorAll('form[data-form-handler]').forEach(form => {
        new FormHandler(form.id);
    });

    // Initialize tables
    document.querySelectorAll('table[data-table-manager]').forEach(table => {
        new TableManager(table.id);
    });

    // Setup sidebar toggle for mobile
    const sidebarToggle = document.getElementById('sidebarToggle');
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', () => {
            document.querySelector('.sidebar').classList.toggle('active');
        });
    }
});