/**
 * MATAGUARD AI - RURAL APPLICATION
 * Main JavaScript functionality for rural-optimized UI
 */

// ============================================
// GLOBAL VARIABLES
// ============================================

let currentLanguage = localStorage.getItem('language') || 'hi';
let isOnline = navigator.onLine;
let voiceSupported = false;
let currentUtterance = null;
let currentRecognition = null;

// ============================================
// INITIALIZATION
// ============================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 MataGuard AI - Rural App Initializing...');
    
    // Initialize core functionality
    initializeLanguage();
    initializeConnectivity();
    initializePWA();
    initializeTooltips();
    initializeGestures();
    
    // Initialize voice interface
    if (typeof initializeVoice === 'function') {
        initializeVoice();
    }
    
    // Initialize offline manager
    if (typeof initializeOfflineManager === 'function') {
        initializeOfflineManager();
    }
    
    // Check for health reminders
    checkHealthReminders();
    
    console.log('✅ Rural App Initialized');
});

// ============================================
// LANGUAGE MANAGEMENT
// ============================================

function initializeLanguage() {
    updateLanguageDisplay();
    translatePage();
}

function toggleLanguage() {
    currentLanguage = currentLanguage === 'hi' ? 'en' : 'hi';
    localStorage.setItem('language', currentLanguage);
    
    // Update language display
    updateLanguageDisplay();
    
    // Translate page content
    translatePage();
    
    // Update HTML lang attribute
    document.documentElement.lang = currentLanguage;
    
    // Show confirmation
    showToast(
        currentLanguage === 'hi' 
            ? 'भाषा हिंदी में बदली गई'
            : 'Language changed to English',
        'success'
    );
    
    // Announce language change
    if (isVoiceSupported()) {
        const message = currentLanguage === 'hi'
            ? 'भाषा हिंदी में बदली गई'
            : 'Language changed to English';
        speak(message);
    }
}

function updateLanguageDisplay() {
    const langButton = document.getElementById('currentLang');
    if (langButton) {
        langButton.textContent = currentLanguage === 'hi' ? 'EN' : 'हिं';
    }
}

function getCurrentLanguage() {
    return currentLanguage;
}

function translatePage() {
    // This is a simplified implementation
    // In production, you'd have a comprehensive translation system
    const elements = document.querySelectorAll('[data-lang-key]');
    elements.forEach(element => {
        const key = element.getAttribute('data-lang-key');
        const translation = getTranslation(key);
        if (translation) {
            element.textContent = translation;
        }
    });
}

function getTranslation(key) {
    const translations = {
        'hi': {
            'offline': 'ऑफलाइन मोड',
            'emergency_detected': 'आपातकाल का पता लगा',
            'call_now': 'अभी कॉल करें',
            'loading': 'लोड हो रहा है...',
            'please_wait': 'कृपया प्रतीक्षा करें...',
            'error_occurred': 'कोई समस्या हुई',
            'try_again': 'दोबारा कोशिश करें',
            'success': 'सफल',
            'warning': 'चेतावनी',
            'info': 'जानकारी'
        },
        'en': {
            'offline': 'Offline Mode',
            'emergency_detected': 'Emergency detected',
            'call_now': 'Call Now',
            'loading': 'Loading...',
            'please_wait': 'Please wait...',
            'error_occurred': 'An error occurred',
            'try_again': 'Try again',
            'success': 'Success',
            'warning': 'Warning',
            'info': 'Information'
        }
    };
    
    return translations[currentLanguage] && translations[currentLanguage][key];
}

// ============================================
// CONNECTIVITY MANAGEMENT
// ============================================

function initializeConnectivity() {
    updateConnectivityStatus();
    
    // Listen for connectivity changes
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    
    // Check connectivity periodically
    setInterval(checkConnectivity, 30000); // Check every 30 seconds
}

function handleOnline() {
    console.log('📶 Connection restored');
    isOnline = true;
    updateConnectivityStatus();
    
    showToast(
        currentLanguage === 'hi' 
            ? 'इंटरनेट कनेक्शन वापस आ गया'
            : 'Internet connection restored',
        'success'
    );
    
    // Sync offline data if available
    if (typeof syncOfflineData === 'function') {
        syncOfflineData();
    }
}

function handleOffline() {
    console.log('📶 Connection lost');
    isOnline = false;
    updateConnectivityStatus();
    
    showToast(
        currentLanguage === 'hi' 
            ? 'इंटरनेट कनेक्शन नहीं है - ऑफलाइन मोड में चल रहे हैं'
            : 'No internet connection - running in offline mode',
        'warning'
    );
}

function updateConnectivityStatus() {
    const offlineIndicator = document.getElementById('offlineIndicator');
    if (offlineIndicator) {
        if (isOnline) {
            offlineIndicator.classList.add('d-none');
        } else {
            offlineIndicator.classList.remove('d-none');
        }
    }
    
    // Update any connectivity-dependent UI elements
    const onlineElements = document.querySelectorAll('.online-only');
    const offlineElements = document.querySelectorAll('.offline-only');
    
    onlineElements.forEach(el => {
        el.style.display = isOnline ? 'block' : 'none';
    });
    
    offlineElements.forEach(el => {
        el.style.display = isOnline ? 'none' : 'block';
    });
}

async function checkConnectivity() {
    try {
        const response = await fetch('/api/health', { 
            method: 'HEAD',
            cache: 'no-cache'
        });
        
        if (response.ok && !isOnline) {
            handleOnline();
        }
    } catch (error) {
        if (isOnline) {
            handleOffline();
        }
    }
}

// ============================================
// PWA FUNCTIONALITY
// ============================================

let deferredPrompt = null;

function initializePWA() {
    // Listen for PWA install prompt
    window.addEventListener('beforeinstallprompt', function(e) {
        console.log('💾 PWA install prompt available');
        e.preventDefault();
        deferredPrompt = e;
        showInstallPrompt();
    });
    
    // Listen for app installation
    window.addEventListener('appinstalled', function(e) {
        console.log('✅ PWA installed');
        hideInstallPrompt();
        
        showToast(
            currentLanguage === 'hi' 
                ? 'ऐप सफलतापूर्वक इंस्टॉल हो गया'
                : 'App installed successfully',
            'success'
        );
    });
}

function initPWAInstall() {
    const installApp = document.getElementById('installApp');
    const dismissInstall = document.getElementById('dismissInstall');
    
    if (installApp) {
        installApp.addEventListener('click', function() {
            if (deferredPrompt) {
                deferredPrompt.prompt();
                deferredPrompt.userChoice.then(function(choiceResult) {
                    if (choiceResult.outcome === 'accepted') {
                        console.log('✅ User accepted PWA install');
                    } else {
                        console.log('❌ User dismissed PWA install');
                    }
                    deferredPrompt = null;
                    hideInstallPrompt();
                });
            }
        });
    }
    
    if (dismissInstall) {
        dismissInstall.addEventListener('click', function() {
            hideInstallPrompt();
            localStorage.setItem('pwaPromptDismissed', Date.now().toString());
        });
    }
}

function showInstallPrompt() {
    const installPrompt = document.getElementById('installPrompt');
    const dismissedTime = localStorage.getItem('pwaPromptDismissed');
    
    // Don't show if dismissed recently (within 7 days)
    if (dismissedTime) {
        const sevenDays = 7 * 24 * 60 * 60 * 1000;
        if (Date.now() - parseInt(dismissedTime) < sevenDays) {
            return;
        }
    }
    
    if (installPrompt) {
        installPrompt.classList.remove('d-none');
        
        // Auto-hide after 10 seconds
        setTimeout(() => {
            hideInstallPrompt();
        }, 10000);
    }
}

function hideInstallPrompt() {
    const installPrompt = document.getElementById('installPrompt');
    if (installPrompt) {
        installPrompt.classList.add('d-none');
    }
}

// ============================================
// TOAST NOTIFICATIONS
// ============================================

function showToast(message, type = 'info', duration = 5000) {
    // Remove existing toasts
    const existingToasts = document.querySelectorAll('.rural-toast');
    existingToasts.forEach(toast => toast.remove());
    
    // Create toast container if not exists
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }
    
    // Create toast element
    const toast = document.createElement('div');
    toast.className = `rural-toast toast-${type} show`;
    
    const icon = getToastIcon(type);
    
    toast.innerHTML = `
        <div class="toast-header">
            <i class="${icon} me-2"></i>
            <strong class="me-auto">${getToastTitle(type)}</strong>
            <button type="button" class="btn-close" data-bs-dismiss="toast"></button>
        </div>
        <div class="toast-body">
            ${message}
        </div>
    `;
    
    container.appendChild(toast);
    
    // Auto-remove toast
    setTimeout(() => {
        if (toast && toast.parentNode) {
            toast.remove();
        }
    }, duration);
    
    // Add close functionality
    const closeBtn = toast.querySelector('.btn-close');
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            toast.remove();
        });
    }
    
    // Announce to screen readers
    announceToScreenReader(message);
}

function getToastIcon(type) {
    const icons = {
        'success': 'fas fa-check-circle text-success',
        'error': 'fas fa-exclamation-circle text-danger',
        'warning': 'fas fa-exclamation-triangle text-warning',
        'info': 'fas fa-info-circle text-info'
    };
    return icons[type] || icons['info'];
}

function getToastTitle(type) {
    const titles = {
        'success': currentLanguage === 'hi' ? 'सफल' : 'Success',
        'error': currentLanguage === 'hi' ? 'त्रुटि' : 'Error',
        'warning': currentLanguage === 'hi' ? 'चेतावनी' : 'Warning',
        'info': currentLanguage === 'hi' ? 'जानकारी' : 'Information'
    };
    return titles[type] || titles['info'];
}

// ============================================
// LOADING MANAGEMENT
// ============================================

function showLoading(show = true) {
    const loadingOverlay = document.getElementById('loadingOverlay');
    if (loadingOverlay) {
        if (show) {
            loadingOverlay.classList.remove('d-none');
            document.body.style.overflow = 'hidden';
        } else {
            loadingOverlay.classList.add('d-none');
            document.body.style.overflow = '';
        }
    }
}

// ============================================
// EMERGENCY FUNCTIONALITY
// ============================================

function showEmergencyModal() {
    const modal = new bootstrap.Modal(document.getElementById('emergencyModal'));
    modal.show();
    
    // Announce emergency options
    if (isVoiceSupported()) {
        const message = currentLanguage === 'hi'
            ? 'आपातकालीन संपर्क। एक सौ आठ दबाएं आपातकाल के लिए। एक सौ दो दबाएं एम्बुलेंस के लिए।'
            : 'Emergency contacts. Press one zero eight for emergency. Press one zero two for ambulance.';
        speak(message);
    }
}

function callEmergency() {
    showEmergencyModal();
}

function callNumber(number) {
    if (confirm(
        currentLanguage === 'hi' 
            ? `क्या आप ${number} पर कॉल करना चाहते हैं?`
            : `Do you want to call ${number}?`
    )) {
        // Try to make the call
        window.location.href = `tel:${number}`;
        
        // Log emergency call
        logEmergencyCall(number);
        
        // Show confirmation
        showToast(
            currentLanguage === 'hi' 
                ? `${number} पर कॉल की जा रही है...`
                : `Calling ${number}...`,
            'info'
        );
    }
}

function logEmergencyCall(number) {
    const callLog = {
        number: number,
        timestamp: new Date().toISOString(),
        type: 'emergency'
    };
    
    // Store in local storage for offline scenarios
    let emergencyLogs = JSON.parse(localStorage.getItem('emergencyLogs') || '[]');
    emergencyLogs.push(callLog);
    localStorage.setItem('emergencyLogs', JSON.stringify(emergencyLogs));
    
    // Send to server if online
    if (isOnline) {
        fetch('/api/log-emergency', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(callLog)
        }).catch(error => {
            console.warn('Failed to log emergency call to server:', error);
        });
    }
}

// ============================================
// FORM ENHANCEMENTS
// ============================================

function initializeTooltips() {
    // Initialize Bootstrap tooltips
    const tooltipElements = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipElements.forEach(element => {
        new bootstrap.Tooltip(element, {
            delay: { show: 500, hide: 100 }
        });
    });
}

function validateForm(formElement) {
    let isValid = true;
    const requiredFields = formElement.querySelectorAll('[required]');
    
    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            field.classList.add('is-invalid');
            isValid = false;
            
            // Show error message
            showFieldError(field, currentLanguage === 'hi' 
                ? 'यह फील्ड जरूरी है'
                : 'This field is required'
            );
        } else {
            field.classList.remove('is-invalid');
            field.classList.add('is-valid');
            hideFieldError(field);
        }
    });
    
    return isValid;
}

function showFieldError(field, message) {
    // Remove existing error
    hideFieldError(field);
    
    // Create error element
    const errorElement = document.createElement('div');
    errorElement.className = 'invalid-feedback';
    errorElement.textContent = message;
    
    // Insert after field
    field.parentNode.insertBefore(errorElement, field.nextSibling);
    
    // Announce error to screen readers
    announceToScreenReader(message);
}

function hideFieldError(field) {
    const errorElement = field.parentNode.querySelector('.invalid-feedback');
    if (errorElement) {
        errorElement.remove();
    }
}

// ============================================
// GESTURE SUPPORT
// ============================================

function initializeGestures() {
    // Simple gesture support for rural users
    let startY = 0;
    let startX = 0;
    
    document.addEventListener('touchstart', function(e) {
        startY = e.touches[0].clientY;
        startX = e.touches[0].clientX;
    }, { passive: true });
    
    document.addEventListener('touchend', function(e) {
        if (!startY || !startX) return;
        
        const endY = e.changedTouches[0].clientY;
        const endX = e.changedTouches[0].clientX;
        
        const diffY = startY - endY;
        const diffX = startX - endX;
        
        // Vertical swipe
        if (Math.abs(diffY) > Math.abs(diffX)) {
            if (Math.abs(diffY) > 50) { // Minimum swipe distance
                if (diffY > 0) {
                    // Swipe up
                    handleSwipeUp();
                } else {
                    // Swipe down
                    handleSwipeDown();
                }
            }
        }
        // Horizontal swipe
        else {
            if (Math.abs(diffX) > 50) { // Minimum swipe distance
                if (diffX > 0) {
                    // Swipe left
                    handleSwipeLeft();
                } else {
                    // Swipe right
                    handleSwipeRight();
                }
            }
        }
        
        startY = 0;
        startX = 0;
    }, { passive: true });
}

function handleSwipeUp() {
    // Scroll to top or show navigation
    if (window.scrollY > 100) {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }
}

function handleSwipeDown() {
    // Refresh page or show options
    if (window.scrollY < 50) {
        location.reload();
    }
}

function handleSwipeLeft() {
    // Navigate forward if in assessment
    const nextBtn = document.getElementById('nextBtn');
    if (nextBtn && !nextBtn.disabled) {
        nextBtn.click();
    }
}

function handleSwipeRight() {
    // Navigate backward if in assessment
    const prevBtn = document.getElementById('prevBtn');
    if (prevBtn && !prevBtn.disabled) {
        prevBtn.click();
    }
}

// ============================================
// HEALTH REMINDERS
// ============================================

function checkHealthReminders() {
    const reminder = localStorage.getItem('healthReminder');
    if (!reminder) return;
    
    try {
        const reminderData = JSON.parse(reminder);
        const reminderDate = new Date(reminderData.date);
        const now = new Date();
        
        // Check if reminder is due (within 1 hour)
        const timeDiff = reminderDate.getTime() - now.getTime();
        if (timeDiff <= 60 * 60 * 1000 && timeDiff > -60 * 60 * 1000) {
            showReminderNotification(reminderData);
        }
    } catch (error) {
        console.warn('Error checking health reminders:', error);
    }
}

function showReminderNotification(reminderData) {
    showToast(reminderData.message, 'info', 10000);
    
    // Show system notification if supported
    if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('MataGuard AI - स्वास्थ्य याद दिलाने वाला', {
            body: reminderData.message,
            icon: '/static/images/icon-192.png',
            tag: 'health-reminder'
        });
    }
    
    // Announce reminder
    if (isVoiceSupported()) {
        speak(reminderData.message);
    }
}

// ============================================
// ACCESSIBILITY HELPERS
// ============================================

function announceToScreenReader(message) {
    const announcement = document.createElement('div');
    announcement.setAttribute('aria-live', 'polite');
    announcement.setAttribute('aria-atomic', 'true');
    announcement.className = 'sr-only';
    announcement.textContent = message;
    
    document.body.appendChild(announcement);
    
    // Remove after announcement
    setTimeout(() => {
        document.body.removeChild(announcement);
    }, 1000);
}

function increaseFontSize() {
    const currentSize = parseFloat(getComputedStyle(document.documentElement).fontSize);
    document.documentElement.style.fontSize = Math.min(currentSize + 2, 24) + 'px';
    localStorage.setItem('fontSize', document.documentElement.style.fontSize);
}

function decreaseFontSize() {
    const currentSize = parseFloat(getComputedStyle(document.documentElement).fontSize);
    document.documentElement.style.fontSize = Math.max(currentSize - 2, 14) + 'px';
    localStorage.setItem('fontSize', document.documentElement.style.fontSize);
}

function resetFontSize() {
    document.documentElement.style.fontSize = '';
    localStorage.removeItem('fontSize');
}

// Load saved font size
function loadFontSize() {
    const savedSize = localStorage.getItem('fontSize');
    if (savedSize) {
        document.documentElement.style.fontSize = savedSize;
    }
}

// ============================================
// UTILITY FUNCTIONS
// ============================================

function debounce(func, wait, immediate) {
    let timeout;
    return function executedFunction() {
        const context = this;
        const args = arguments;
        const later = function() {
            timeout = null;
            if (!immediate) func.apply(context, args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func.apply(context, args);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

function formatDate(date, format = 'dd/mm/yyyy') {
    const d = new Date(date);
    const day = String(d.getDate()).padStart(2, '0');
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const year = d.getFullYear();
    
    switch (format) {
        case 'dd/mm/yyyy':
            return `${day}/${month}/${year}`;
        case 'mm/dd/yyyy':
            return `${month}/${day}/${year}`;
        case 'yyyy-mm-dd':
            return `${year}-${month}-${day}`;
        default:
            return d.toLocaleDateString();
    }
}

function formatTime(date) {
    const d = new Date(date);
    const hours = String(d.getHours()).padStart(2, '0');
    const minutes = String(d.getMinutes()).padStart(2, '0');
    return `${hours}:${minutes}`;
}

function generateUniqueId() {
    return Date.now().toString(36) + Math.random().toString(36).substr(2);
}

function copyToClipboard(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
        return navigator.clipboard.writeText(text);
    } else {
        // Fallback for older browsers
        const textArea = document.createElement('textarea');
        textArea.value = text;
        document.body.appendChild(textArea);
        textArea.select();
        document.execCommand('copy');
        document.body.removeChild(textArea);
        return Promise.resolve();
    }
}

// ============================================
// ERROR HANDLING
// ============================================

window.addEventListener('error', function(event) {
    console.error('Global error:', event.error);
    
    // Don't show error toast for every error, just log them
    if (event.error && event.error.message && event.error.message.includes('Script error')) {
        return; // Ignore script errors from external sources
    }
    
    // Show user-friendly error for critical failures
    if (event.error && event.error.name === 'ChunkLoadError') {
        showToast(
            currentLanguage === 'hi'
                ? 'ऐप अपडेट हो रहा है। कृपया पेज रीफ्रेश करें।'
                : 'App is updating. Please refresh the page.',
            'warning'
        );
    }
});

window.addEventListener('unhandledrejection', function(event) {
    console.error('Unhandled promise rejection:', event.reason);
    
    // Handle specific promise rejections
    if (event.reason && event.reason.name === 'AbortError') {
        return; // Ignore abort errors (user cancelled actions)
    }
});

// ============================================
// PERFORMANCE MONITORING
// ============================================

function measurePerformance(name, fn) {
    const start = performance.now();
    const result = fn();
    const end = performance.now();
    
    console.log(`Performance [${name}]: ${end - start}ms`);
    
    return result;
}

// ============================================
// ANALYTICS (PRIVACY-FOCUSED)
// ============================================

function trackEvent(action, category = 'General', value = null) {
    // Only track essential events for improving user experience
    // No personal data is collected
    
    const eventData = {
        action: action,
        category: category,
        value: value,
        timestamp: new Date().toISOString(),
        language: currentLanguage,
        userAgent: navigator.userAgent,
        online: isOnline
    };
    
    // Store locally for later analysis
    let analytics = JSON.parse(localStorage.getItem('analytics') || '[]');
    analytics.push(eventData);
    
    // Keep only last 100 events to limit storage
    if (analytics.length > 100) {
        analytics = analytics.slice(-100);
    }
    
    localStorage.setItem('analytics', JSON.stringify(analytics));
    
    // Send to server if online (anonymized)
    if (isOnline) {
        fetch('/api/analytics', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                action: action,
                category: category,
                value: value,
                language: currentLanguage,
                timestamp: eventData.timestamp
            })
        }).catch(error => {
            // Silently fail analytics
            console.warn('Analytics failed:', error);
        });
    }
}

// ============================================
// INITIALIZATION CALLS
// ============================================

// Load saved preferences on startup
document.addEventListener('DOMContentLoaded', function() {
    loadFontSize();
    initPWAInstall();
});

// Track page views
window.addEventListener('load', function() {
    trackEvent('page_view', 'Navigation', window.location.pathname);
});

// Track user engagement
let engagementStartTime = Date.now();
window.addEventListener('beforeunload', function() {
    const timeSpent = Date.now() - engagementStartTime;
    if (timeSpent > 5000) { // Only track if user spent more than 5 seconds
        trackEvent('time_spent', 'Engagement', Math.round(timeSpent / 1000));
    }
});

console.log('🚀 MataGuard AI Rural App - JavaScript Loaded');
