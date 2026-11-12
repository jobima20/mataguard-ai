// MataGuard AI - Main Application JavaScript

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', function () {
    initializeApp();
});

function initializeApp() {
    console.log('🚀 MataGuard AI Web App Initialized');

    // Set up event listeners
    setupEventListeners();
}

function setupEventListeners() {
    // Form validation listeners
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        const inputs = form.querySelectorAll('input[required], select[required]');
        inputs.forEach(input => {
            input.addEventListener('blur', validateField);
            input.addEventListener('input', clearValidationError);
        });
    });
}

// Form Validation
function validateField(event) {
    const field = event.target;
    const value = field.value.trim();

    clearValidationError(event);

    // Basic validation
    if (field.hasAttribute('required') && !value) {
        showFieldError(field, 'This field is required');
        return false;
    }

    // Specific validations
    if (field.type === 'number') {
        const min = parseFloat(field.min);
        const max = parseFloat(field.max);
        const numValue = parseFloat(value);

        if (isNaN(numValue)) {
            showFieldError(field, 'Please enter a valid number');
            return false;
        }

        if (min && numValue < min) {
            showFieldError(field, `Value must be at least ${min}`);
            return false;
        }

        if (max && numValue > max) {
            showFieldError(field, `Value must be at most ${max}`);
            return false;
        }
    }

    return true;
}

function showFieldError(field, message) {
    field.classList.add('is-invalid');

    // Remove existing error message
    const existingError = field.parentNode.querySelector('.invalid-feedback');
    if (existingError) {
        existingError.remove();
    }

    // Add new error message
    const errorDiv = document.createElement('div');
    errorDiv.className = 'invalid-feedback';
    errorDiv.textContent = message;
    field.parentNode.appendChild(errorDiv);
}

function clearValidationError(event) {
    const field = event.target;
    field.classList.remove('is-invalid');

    const errorDiv = field.parentNode.querySelector('.invalid-feedback');
    if (errorDiv) {
        errorDiv.remove();
    }
}

// Utility Functions
function showNotification(message, type = 'info', duration = 5000) {
    // Create toast notification
    const toastContainer = getOrCreateToastContainer();

    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;

    toastContainer.appendChild(toast);

    const bsToast = new bootstrap.Toast(toast, {
        autohide: true,
        delay: duration
    });

    bsToast.show();

    // Remove toast element after it's hidden
    toast.addEventListener('hidden.bs.toast', () => {
        toast.remove();
    });
}

function getOrCreateToastContainer() {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        container.style.zIndex = '1100';
        document.body.appendChild(container);
    }
    return container;
}

// Export functions for global access
window.MataGuardApp = {
    showNotification,
    validateField
};

console.log('📱 MataGuard AI App loaded successfully');
