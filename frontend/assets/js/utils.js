/**
 * Smart City Analytics - Utility Functions
 * Common utility functions used throughout the application
 */

const Utils = {

    /**
     * Debounce function execution
     */
    debounce(func, wait, immediate = false) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                timeout = null;
                if (!immediate) func.apply(this, args);
            };
            const callNow = immediate && !timeout;
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
            if (callNow) func.apply(this, args);
        };
    },

    /**
     * Throttle function execution
     */
    throttle(func, limit) {
        let inThrottle;
        return function executedFunction(...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    },

    /**
     * Format numbers with appropriate units
     */
    formatNumber(num, decimals = 1) {
        if (num === null || num === undefined) return 'N/A';

        const number = parseFloat(num);
        if (isNaN(number)) return 'N/A';

        if (number >= 1000000) {
            return (number / 1000000).toFixed(decimals) + 'M';
        } else if (number >= 1000) {
            return (number / 1000).toFixed(decimals) + 'K';
        } else {
            return number.toFixed(decimals);
        }
    },

    /**
     * Format time ago
     */
    timeAgo(date) {
        if (!date) return 'Unknown';

        const now = new Date();
        const diffMs = now - new Date(date);
        const diffSecs = Math.floor(diffMs / 1000);
        const diffMins = Math.floor(diffSecs / 60);
        const diffHours = Math.floor(diffMins / 60);
        const diffDays = Math.floor(diffHours / 24);

        if (diffSecs < 60) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        if (diffDays < 7) return `${diffDays}d ago`;

        return new Date(date).toLocaleDateString();
    },

    /**
     * Format date for display
     */
    formatDate(date, options = {}) {
        if (!date) return 'N/A';

        const defaultOptions = {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        };

        const finalOptions = { ...defaultOptions, ...options };

        try {
            return new Date(date).toLocaleDateString('en-US', finalOptions);
        } catch (error) {
            console.warn('Date formatting error:', error);
            return 'Invalid Date';
        }
    },

    /**
     * Generate random ID
     */
    generateId(length = 8) {
        const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
        let result = '';
        for (let i = 0; i < length; i++) {
            result += chars.charAt(Math.floor(Math.random() * chars.length));
        }
        return result;
    },

    /**
     * Deep clone object
     */
    deepClone(obj) {
        if (obj === null || typeof obj !== 'object') return obj;
        if (obj instanceof Date) return new Date(obj);
        if (obj instanceof Array) return obj.map(item => this.deepClone(item));

        const cloned = {};
        for (const key in obj) {
            if (obj.hasOwnProperty(key)) {
                cloned[key] = this.deepClone(obj[key]);
            }
        }
        return cloned;
    },

    /**
     * Check if object is empty
     */
    isEmpty(obj) {
        if (obj === null || obj === undefined) return true;
        if (typeof obj === 'string') return obj.trim().length === 0;
        if (Array.isArray(obj)) return obj.length === 0;
        if (typeof obj === 'object') return Object.keys(obj).length === 0;
        return false;
    },

    /**
     * Get color based on value and thresholds
     */
    getStatusColor(value, thresholds = {}) {
        const defaultThresholds = {
            good: 50,
            moderate: 100,
            unhealthy: 150
        };

        const t = { ...defaultThresholds, ...thresholds };

        if (value <= t.good) return '#22c55e'; // green
        if (value <= t.moderate) return '#f59e0b'; // yellow
        if (value <= t.unhealthy) return '#f97316'; // orange
        return '#ef4444'; // red
    },

    /**
     * Get AQI status text and color
     */
    getAQIStatus(aqi) {
        if (aqi <= 50) {
            return { text: 'Good', color: '#22c55e', level: 'good' };
        } else if (aqi <= 100) {
            return { text: 'Moderate', color: '#f59e0b', level: 'moderate' };
        } else if (aqi <= 150) {
            return { text: 'Unhealthy for Sensitive Groups', color: '#f97316', level: 'unhealthy_sensitive' };
        } else if (aqi <= 200) {
            return { text: 'Unhealthy', color: '#ef4444', level: 'unhealthy' };
        } else if (aqi <= 300) {
            return { text: 'Very Unhealthy', color: '#991b1b', level: 'very_unhealthy' };
        } else {
            return { text: 'Hazardous', color: '#7f1d1d', level: 'hazardous' };
        }
    },

    /**
     * Get traffic status
     */
    getTrafficStatus(congestion) {
        if (congestion <= 3) {
            return { text: 'Smooth', color: '#22c55e', level: 'good' };
        } else if (congestion <= 6) {
            return { text: 'Moderate', color: '#f59e0b', level: 'moderate' };
        } else if (congestion <= 8) {
            return { text: 'Heavy', color: '#f97316', level: 'heavy' };
        } else {
            return { text: 'Severe', color: '#ef4444', level: 'severe' };
        }
    },

    /**
     * Convert coordinates to human readable location
     */
    coordinatesToLocation(lat, lon) {
        // This would typically use a geocoding service
        // For now, return approximate location based on coordinates

        // NYC area coordinates
        if (lat >= 40.7 && lat <= 40.8 && lon >= -74.0 && lon <= -73.9) {
            if (lat > 40.75) return 'Upper Manhattan';
            if (lat > 40.72) return 'Midtown Manhattan';
            return 'Lower Manhattan';
        }

        return `${lat.toFixed(4)}, ${lon.toFixed(4)}`;
    },

    /**
     * Calculate distance between two coordinates (Haversine formula)
     */
    calculateDistance(lat1, lon1, lat2, lon2) {
        const R = 6371; // Earth's radius in kilometers
        const dLat = this.toRadians(lat2 - lat1);
        const dLon = this.toRadians(lon2 - lon1);

        const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
                  Math.cos(this.toRadians(lat1)) * Math.cos(this.toRadians(lat2)) *
                  Math.sin(dLon / 2) * Math.sin(dLon / 2);

        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        return R * c; // Distance in kilometers
    },

    /**
     * Convert degrees to radians
     */
    toRadians(degrees) {
        return degrees * (Math.PI / 180);
    },

    /**
     * Validate email format
     */
    isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    },

    /**
     * Validate coordinates
     */
    isValidCoordinates(lat, lon) {
        return lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180;
    },

    /**
     * Sanitize HTML to prevent XSS
     */
    sanitizeHTML(html) {
        const temp = document.createElement('div');
        temp.textContent = html;
        return temp.innerHTML;
    },

    /**
     * Get query parameters from URL
     */
    getQueryParams() {
        const params = {};
        const searchParams = new URLSearchParams(window.location.search);
        for (const [key, value] of searchParams) {
            params[key] = value;
        }
        return params;
    },

    /**
     * Set query parameter
     */
    setQueryParam(key, value) {
        const url = new URL(window.location);
        url.searchParams.set(key, value);
        window.history.pushState({}, '', url);
    },

    /**
     * Download data as file
     */
    downloadData(data, filename, type = 'application/json') {
        let content;

        if (type === 'application/json') {
            content = JSON.stringify(data, null, 2);
        } else if (type === 'text/csv') {
            content = this.jsonToCSV(data);
        } else {
            content = data;
        }

        const blob = new Blob([content], { type });
        const url = URL.createObjectURL(blob);

        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);

        URL.revokeObjectURL(url);
    },

    /**
     * Convert JSON to CSV
     */
    jsonToCSV(data) {
        if (!Array.isArray(data) || data.length === 0) {
            return '';
        }

        const headers = Object.keys(data[0]);
        const csvRows = [headers.join(',')];

        for (const row of data) {
            const values = headers.map(header => {
                let value = row[header];
                if (value === null || value === undefined) {
                    value = '';
                }
                // Escape quotes and wrap in quotes if contains comma
                value = String(value).replace(/"/g, '""');
                if (value.includes(',') || value.includes('"') || value.includes('\n')) {
                    value = `"${value}"`;
                }
                return value;
            });
            csvRows.push(values.join(','));
        }

        return csvRows.join('\n');
    },

    /**
     * Copy text to clipboard
     */
    async copyToClipboard(text) {
        try {
            if (navigator.clipboard && window.isSecureContext) {
                await navigator.clipboard.writeText(text);
                return true;
            } else {
                // Fallback for older browsers
                const textArea = document.createElement('textarea');
                textArea.value = text;
                textArea.style.position = 'fixed';
                textArea.style.left = '-999999px';
                textArea.style.top = '-999999px';
                document.body.appendChild(textArea);
                textArea.focus();
                textArea.select();

                const result = document.execCommand('copy');
                document.body.removeChild(textArea);
                return result;
            }
        } catch (error) {
            console.error('Failed to copy to clipboard:', error);
            return false;
        }
    },

    /**
     * Format bytes to human readable format
     */
    formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';

        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'];

        const i = Math.floor(Math.log(bytes) / Math.log(k));

        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    },

    /**
     * Generate chart colors
     */
    generateColors(count, opacity = 1) {
        const baseColors = [
            `rgba(59, 130, 246, ${opacity})`,   // blue
            `rgba(16, 185, 129, ${opacity})`,   // green
            `rgba(245, 158, 11, ${opacity})`,   // yellow
            `rgba(239, 68, 68, ${opacity})`,    // red
            `rgba(124, 58, 237, ${opacity})`,   // purple
            `rgba(236, 72, 153, ${opacity})`,   // pink
            `rgba(14, 165, 233, ${opacity})`,   // sky
            `rgba(34, 197, 94, ${opacity})`,    // emerald
        ];

        const colors = [];
        for (let i = 0; i < count; i++) {
            colors.push(baseColors[i % baseColors.length]);
        }

        return colors;
    },

    /**
     * Local storage helpers
     */
    storage: {
        set(key, value) {
            try {
                localStorage.setItem(key, JSON.stringify(value));
                return true;
            } catch (error) {
                console.warn('Failed to save to localStorage:', error);
                return false;
            }
        },

        get(key, defaultValue = null) {
            try {
                const item = localStorage.getItem(key);
                return item ? JSON.parse(item) : defaultValue;
            } catch (error) {
                console.warn('Failed to read from localStorage:', error);
                return defaultValue;
            }
        },

        remove(key) {
            try {
                localStorage.removeItem(key);
                return true;
            } catch (error) {
                console.warn('Failed to remove from localStorage:', error);
                return false;
            }
        },

        clear() {
            try {
                localStorage.clear();
                return true;
            } catch (error) {
                console.warn('Failed to clear localStorage:', error);
                return false;
            }
        }
    },

    /**
     * Device detection
     */
    device: {
        isMobile() {
            return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
        },

        isTablet() {
            return /(tablet|ipad|playbook|silk)|(android(?!.*mobi))/i.test(navigator.userAgent);
        },

        isDesktop() {
            return !this.isMobile() && !this.isTablet();
        },

        getScreenSize() {
            const width = window.innerWidth;
            if (width < 640) return 'xs';
            if (width < 768) return 'sm';
            if (width < 1024) return 'md';
            if (width < 1280) return 'lg';
            return 'xl';
        }
    },

    /**
     * Animation helpers
     */
    animate: {
        fadeIn(element, duration = 300) {
            element.style.opacity = '0';
            element.style.display = 'block';

            const start = performance.now();

            function fade(currentTime) {
                const elapsed = currentTime - start;
                const progress = Math.min(elapsed / duration, 1);

                element.style.opacity = progress;

                if (progress < 1) {
                    requestAnimationFrame(fade);
                }
            }

            requestAnimationFrame(fade);
        },

        fadeOut(element, duration = 300) {
            const start = performance.now();
            const startOpacity = parseFloat(element.style.opacity) || 1;

            function fade(currentTime) {
                const elapsed = currentTime - start;
                const progress = Math.min(elapsed / duration, 1);

                element.style.opacity = startOpacity * (1 - progress);

                if (progress < 1) {
                    requestAnimationFrame(fade);
                } else {
                    element.style.display = 'none';
                }
            }

            requestAnimationFrame(fade);
        },

        slideDown(element, duration = 300) {
            element.style.height = '0';
            element.style.overflow = 'hidden';
            element.style.display = 'block';

            const targetHeight = element.scrollHeight;
            const start = performance.now();

            function slide(currentTime) {
                const elapsed = currentTime - start;
                const progress = Math.min(elapsed / duration, 1);

                element.style.height = (targetHeight * progress) + 'px';

                if (progress < 1) {
                    requestAnimationFrame(slide);
                } else {
                    element.style.height = 'auto';
                    element.style.overflow = 'visible';
                }
            }

            requestAnimationFrame(slide);
        },

        slideUp(element, duration = 300) {
            const startHeight = element.offsetHeight;
            const start = performance.now();

            element.style.overflow = 'hidden';

            function slide(currentTime) {
                const elapsed = currentTime - start;
                const progress = Math.min(elapsed / duration, 1);

                element.style.height = (startHeight * (1 - progress)) + 'px';

                if (progress < 1) {
                    requestAnimationFrame(slide);
                } else {
                    element.style.display = 'none';
                    element.style.height = 'auto';
                    element.style.overflow = 'visible';
                }
            }

            requestAnimationFrame(slide);
        }
    }
};

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = Utils;
} else if (typeof window !== 'undefined') {
    window.Utils = Utils;
}
