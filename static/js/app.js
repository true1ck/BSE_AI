/**
 * BSE Platform JavaScript Utilities
 * Common functions and utilities for the web interface
 */

// Global configuration
const BSE_CONFIG = {
    refreshInterval: 5000,
    maxLogEntries: 100,
    dateFormat: 'YYYY-MM-DD',
    timeFormat: 'HH:mm:ss'
};

// Utility functions
const BSEUtils = {
    /**
     * Format file size in human-readable format
     */
    formatFileSize: function(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
    },

    /**
     * Format date in a consistent way
     */
    formatDate: function(date, includeTime = false) {
        if (!date) return 'N/A';
        const d = new Date(date);
        const options = {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit'
        };
        if (includeTime) {
            options.hour = '2-digit';
            options.minute = '2-digit';
        }
        return d.toLocaleDateString('en-US', options);
    },

    /**
     * Show toast notification
     */
    showToast: function(message, type = 'info', duration = 3000) {
        // Create toast element
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type} border-0 position-fixed`;
        toast.style.cssText = 'top: 20px; right: 20px; z-index: 1055;';
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${message}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        
        document.body.appendChild(toast);
        
        // Initialize and show toast
        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();
        
        // Remove from DOM after hiding
        toast.addEventListener('hidden.bs.toast', function() {
            document.body.removeChild(toast);
        });
    },

    /**
     * Debounce function to limit API calls
     */
    debounce: function(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    /**
     * Copy text to clipboard
     */
    copyToClipboard: function(text) {
        navigator.clipboard.writeText(text).then(() => {
            this.showToast('Copied to clipboard!', 'success', 1500);
        }).catch(() => {
            // Fallback for older browsers
            const textArea = document.createElement('textarea');
            textArea.value = text;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            this.showToast('Copied to clipboard!', 'success', 1500);
        });
    },

    /**
     * Format number with commas
     */
    formatNumber: function(num) {
        return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    },

    /**
     * Get relative time (e.g., "2 hours ago")
     */
    getRelativeTime: function(date) {
        if (!date) return 'Unknown';
        const now = new Date();
        const diff = now - new Date(date);
        const seconds = Math.floor(diff / 1000);
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);

        if (days > 0) return `${days} day${days > 1 ? 's' : ''} ago`;
        if (hours > 0) return `${hours} hour${hours > 1 ? 's' : ''} ago`;
        if (minutes > 0) return `${minutes} minute${minutes > 1 ? 's' : ''} ago`;
        return 'Just now';
    },

    /**
     * Validate form data
     */
    validateForm: function(formData) {
        const errors = [];
        
        // Date validation
        if (formData.start_date && formData.end_date) {
            const startDate = new Date(formData.start_date);
            const endDate = new Date(formData.end_date);
            
            if (startDate > endDate) {
                errors.push('Start date cannot be later than end date');
            }
            
            const daysDiff = Math.ceil((endDate - startDate) / (1000 * 60 * 60 * 24));
            if (daysDiff > 365) {
                errors.push('Date range cannot exceed 365 days');
            }
        }
        
        // Download limit validation
        if (formData.download_limit && (formData.download_limit < 0 || formData.download_limit > 1000)) {
            errors.push('Download limit must be between 0 and 1000');
        }
        
        return errors;
    }
};

// API interaction functions
const BSEAPI = {
    /**
     * Make API request with error handling
     */
    request: function(url, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            }
        };
        
        return fetch(url, { ...defaultOptions, ...options })
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .catch(error => {
                console.error('API request failed:', error);
                BSEUtils.showToast('API request failed: ' + error.message, 'danger');
                throw error;
            });
    },

    /**
     * Get current extraction status
     */
    getExtractionStatus: function() {
        return this.request('/api/extraction_status');
    },

    /**
     * Get platform statistics
     */
    getStats: function() {
        return this.request('/api/stats');
    }
};

// Global event handlers
document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function(popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Auto-close alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Add keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + K for global search
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            const searchInput = document.querySelector('input[name="search"]');
            if (searchInput) {
                searchInput.focus();
            }
        }
        
        // Alt + D for dashboard
        if (e.altKey && e.key === 'd') {
            e.preventDefault();
            window.location.href = '/';
        }
        
        // Alt + A for announcements
        if (e.altKey && e.key === 'a') {
            e.preventDefault();
            window.location.href = '/announcements';
        }
        
        // Alt + F for files
        if (e.altKey && e.key === 'f') {
            e.preventDefault();
            window.location.href = '/files';
        }
        
        // Alt + E for extract
        if (e.altKey && e.key === 'e') {
            e.preventDefault();
            window.location.href = '/extract';
        }
    });
});

// Page-specific initializations
const PageHandlers = {
    dashboard: function() {
        // Dashboard-specific code
        console.log('Dashboard loaded');
    },
    
    announcements: function() {
        // Auto-submit search form on Enter
        const searchInput = document.querySelector('input[name="search"]');
        if (searchInput) {
            searchInput.addEventListener('keypress', function(e) {
                if (e.key === 'Enter') {
                    this.form.submit();
                }
            });
        }
    },
    
    files: function() {
        // File browser enhancements
        const fileItems = document.querySelectorAll('.file-item');
        fileItems.forEach(item => {
            item.addEventListener('dblclick', function() {
                const link = this.querySelector('a');
                if (link) {
                    link.click();
                }
            });
        });
    },
    
    extract: function() {
        // Extraction form enhancements
        const form = document.getElementById('extractForm');
        if (form) {
            form.addEventListener('submit', function(e) {
                const formData = new FormData(this);
                const data = Object.fromEntries(formData.entries());
                const errors = BSEUtils.validateForm(data);
                
                if (errors.length > 0) {
                    e.preventDefault();
                    BSEUtils.showToast('Form validation failed: ' + errors.join(', '), 'danger');
                }
            });
        }
    }
};

// Initialize page-specific handlers
window.addEventListener('load', function() {
    const page = document.body.getAttribute('data-page');
    if (page && PageHandlers[page]) {
        PageHandlers[page]();
    }
});

// Loading overlay utility
const LoadingOverlay = {
    show: function(message = 'Loading...') {
        const overlay = document.createElement('div');
        overlay.id = 'loadingOverlay';
        overlay.className = 'position-fixed top-0 start-0 w-100 h-100 d-flex align-items-center justify-content-center';
        overlay.style.cssText = 'background-color: rgba(0, 0, 0, 0.5); z-index: 9999;';
        overlay.innerHTML = `
            <div class="bg-white rounded p-4 text-center">
                <div class="spinner-border text-primary mb-3" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <div>${message}</div>
            </div>
        `;
        document.body.appendChild(overlay);
    },
    
    hide: function() {
        const overlay = document.getElementById('loadingOverlay');
        if (overlay) {
            overlay.remove();
        }
    }
};

// Export utilities for global use
window.BSEUtils = BSEUtils;
window.BSEAPI = BSEAPI;
window.LoadingOverlay = LoadingOverlay;
