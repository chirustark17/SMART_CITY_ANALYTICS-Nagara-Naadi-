/**
 * Smart City Analytics - Main Application JavaScript
 * Handles application initialization, routing, and global functionality
 */

class SmartCityApp {
    constructor() {
        this.config = {
            apiBaseUrl: window.location.origin,
            websocketUrl: `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/default`,
            mapConfig: {
                center: [40.7589, -73.9851], // NYC coordinates
                zoom: 12,
                minZoom: 8,
                maxZoom: 18
            },
            updateIntervals: {
                dashboard: 30000,   // 30 seconds
                realtime: 10000,    // 10 seconds
                charts: 60000       // 1 minute
            }
        };

        this.state = {
            initialized: false,
            connected: false,
            currentUser: null,
            preferences: {},
            notifications: [],
            activeModals: [],
            loadingStates: new Set()
        };

        this.modules = {
            websocket: null,
            dashboard: null,
            charts: null,
            map: null,
            chatbot: null
        };

        this.eventHandlers = new Map();
        this.intervals = new Map();

        // Bind methods
        this.init = this.init.bind(this);
        this.handleError = this.handleError.bind(this);
        this.showLoading = this.showLoading.bind(this);
        this.hideLoading = this.hideLoading.bind(this);
    }

    /**
     * Initialize the application
     */
    async init() {
        try {
            console.log('🚀 Initializing Smart City Analytics...');

            // Set loading state
            this.showLoading('app-init');

            // Initialize core modules
            await this.initializeCore();

            // Setup event listeners
            this.setupEventListeners();

            // Initialize UI components
            await this.initializeUI();

            // Initialize modules
            await this.initializeModules();

            // Setup periodic updates
            this.setupPeriodicUpdates();

            // Mark as initialized
            this.state.initialized = true;

            console.log('✅ Smart City Analytics initialized successfully');

            // Show success notification
            this.showNotification('Application loaded successfully!', 'success');

            // Hide loading state
            this.hideLoading('app-init');

        } catch (error) {
            console.error('❌ Failed to initialize application:', error);
            this.handleError(error, 'Failed to initialize application');
            this.hideLoading('app-init');
        }
    }

    /**
     * Initialize core application functionality
     */
    async initializeCore() {
        // Load user preferences
        await this.loadUserPreferences();

        // Setup theme
        this.setupTheme();

        // Setup API client
        this.setupApiClient();

        // Initialize error handling
        this.setupErrorHandling();

        // Setup service worker
        await this.setupServiceWorker();

        console.log('✅ Core initialization complete');
    }

    /**
     * Setup event listeners
     */
    setupEventListeners() {
        // Window events
        window.addEventListener('beforeunload', this.handleBeforeUnload.bind(this));
        window.addEventListener('online', this.handleOnline.bind(this));
        window.addEventListener('offline', this.handleOffline.bind(this));
        window.addEventListener('resize', Utils.debounce(this.handleResize.bind(this), 250));

        // Keyboard shortcuts
        document.addEventListener('keydown', this.handleKeyboard.bind(this));

        // Global click handler for dropdowns and modals
        document.addEventListener('click', this.handleGlobalClick.bind(this));

        // Navigation events
        this.setupNavigationHandlers();

        // Form events
        this.setupFormHandlers();

        console.log('✅ Event listeners setup complete');
    }

    /**
     * Initialize UI components
     */
    async initializeUI() {
        // Initialize dropdowns
        this.initializeDropdowns();

        // Initialize modals
        this.initializeModals();

        // Initialize tooltips
        this.initializeTooltips();

        // Initialize form validation
        this.initializeFormValidation();

        // Initialize responsive behavior
        this.initializeResponsive();

        console.log('✅ UI components initialized');
    }

    /**
     * Initialize application modules
     */
    async initializeModules() {
        try {
            // Initialize WebSocket connection
            if (typeof WebSocketManager !== 'undefined') {
                this.modules.websocket = new WebSocketManager(this.config.websocketUrl);
                await this.modules.websocket.connect();
                this.state.connected = true;
            }

            // Initialize Dashboard
            if (typeof DashboardManager !== 'undefined') {
                this.modules.dashboard = new DashboardManager();
                await this.modules.dashboard.init();
            }

            // Initialize Charts
            if (typeof ChartManager !== 'undefined') {
                this.modules.charts = new ChartManager();
                await this.modules.charts.init();
            }

            // Initialize Map
            await this.initializeMap();

            // Initialize Chatbot
            this.initializeChatbot();

            console.log('✅ All modules initialized');

        } catch (error) {
            console.error('❌ Module initialization error:', error);
            throw error;
        }
    }

    /**
     * Initialize Leaflet map
     */
    async initializeMap() {
        const mapElement = document.getElementById('map');
        if (!mapElement || typeof L === 'undefined') {
            console.warn('⚠️ Map container or Leaflet library not found');
            return;
        }

        try {
            // Create map instance
            this.modules.map = L.map('map', {
                center: this.config.mapConfig.center,
                zoom: this.config.mapConfig.zoom,
                minZoom: this.config.mapConfig.minZoom,
                maxZoom: this.config.mapConfig.maxZoom,
                zoomControl: false
            });

            // Add tile layer
            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '© OpenStreetMap contributors'
            }).addTo(this.modules.map);

            // Add custom controls
            this.setupMapControls();

            // Setup map event handlers
            this.setupMapEvents();

            // Load initial data
            await this.loadMapData();

            console.log('✅ Map initialized');

        } catch (error) {
            console.error('❌ Map initialization error:', error);
            this.showNotification('Failed to initialize map', 'error');
        }
    }

    /**
     * Setup map controls
     */
    setupMapControls() {
        if (!this.modules.map) return;

        // Zoom controls
        const zoomInBtn = document.getElementById('zoom-in');
        const zoomOutBtn = document.getElementById('zoom-out');
        const locateMeBtn = document.getElementById('locate-me');
        const centerMapBtn = document.getElementById('center-map');
        const mapStyleBtn = document.getElementById('map-style-toggle');

        if (zoomInBtn) {
            zoomInBtn.addEventListener('click', () => {
                this.modules.map.zoomIn();
            });
        }

        if (zoomOutBtn) {
            zoomOutBtn.addEventListener('click', () => {
                this.modules.map.zoomOut();
            });
        }

        if (locateMeBtn) {
            locateMeBtn.addEventListener('click', () => {
                this.locateUser();
            });
        }

        if (centerMapBtn) {
            centerMapBtn.addEventListener('click', () => {
                this.modules.map.setView(this.config.mapConfig.center, this.config.mapConfig.zoom);
            });
        }

        if (mapStyleBtn) {
            mapStyleBtn.addEventListener('click', () => {
                this.toggleMapStyle();
            });
        }
    }

    /**
     * Setup map event handlers
     */
    setupMapEvents() {
        if (!this.modules.map) return;

        this.modules.map.on('click', (e) => {
            console.log('Map clicked at:', e.latlng);
            this.handleMapClick(e);
        });

        this.modules.map.on('zoomend', () => {
            this.handleMapZoom();
        });

        this.modules.map.on('moveend', () => {
            this.handleMapMove();
        });
    }

    /**
     * Load map data
     */
    async loadMapData() {
        try {
            this.showLoading('map-data');

            // Load traffic data
            await this.loadTrafficData();

            // Load air quality data
            await this.loadAirQualityData();

            // Load weather data
            await this.loadWeatherData();

            this.hideLoading('map-data');

        } catch (error) {
            console.error('❌ Failed to load map data:', error);
            this.hideLoading('map-data');
        }
    }

    /**
     * Load traffic data for map
     */
    async loadTrafficData() {
        try {
            const response = await this.apiCall('/api/dashboard/overview');
            const data = response.data;

            if (data && data.traffic) {
                this.updateTrafficLayer(data.traffic);
            }

        } catch (error) {
            console.error('❌ Failed to load traffic data:', error);
        }
    }

    /**
     * Initialize chatbot
     */
    initializeChatbot() {
        const chatContainer = document.getElementById('chat-messages');
        const chatInput = document.getElementById('chat-input');
        const sendButton = document.getElementById('send-message');
        const quickQuestions = document.querySelectorAll('.quick-question');

        if (!chatContainer || !chatInput || !sendButton) {
            console.warn('⚠️ Chatbot elements not found');
            return;
        }

        // Setup chat handlers
        sendButton.addEventListener('click', () => {
            this.sendChatMessage();
        });

        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendChatMessage();
            }
        });

        // Setup quick questions
        quickQuestions.forEach(btn => {
            btn.addEventListener('click', () => {
                const question = btn.textContent.trim();
                chatInput.value = question;
                this.sendChatMessage();
            });
        });

        console.log('✅ Chatbot initialized');
    }

    /**
     * Send chat message
     */
    async sendChatMessage() {
        const chatInput = document.getElementById('chat-input');
        const message = chatInput.value.trim();

        if (!message) return;

        try {
            // Clear input
            chatInput.value = '';

            // Add user message to chat
            this.addChatMessage(message, 'user');

            // Show typing indicator
            this.showTypingIndicator();

            // Send to API
            const response = await this.apiCall('/api/chat', {
                method: 'POST',
                body: JSON.stringify({ message, user_id: 'default' })
            });

            // Hide typing indicator
            this.hideTypingIndicator();

            if (response.success) {
                // Add bot response
                this.addChatMessage(response.data.text, 'bot');

                // Show suggestions if available
                if (response.data.suggestions) {
                    this.showChatSuggestions(response.data.suggestions);
                }
            } else {
                this.addChatMessage('Sorry, I encountered an error. Please try again.', 'bot');
            }

        } catch (error) {
            console.error('❌ Chat error:', error);
            this.hideTypingIndicator();
            this.addChatMessage('Sorry, I\'m having trouble connecting. Please try again later.', 'bot');
        }
    }

    /**
     * Add message to chat
     */
    addChatMessage(message, sender) {
        const chatContainer = document.getElementById('chat-messages');
        if (!chatContainer) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = `flex items-start space-x-3 mb-4 animate-fade-in`;

        if (sender === 'user') {
            messageDiv.innerHTML = `
                <div class="bg-blue-600 p-2.5 rounded-full">
                    <i class="fas fa-user text-white text-sm"></i>
                </div>
                <div class="bg-blue-600 text-white p-4 rounded-lg max-w-xs">
                    <p class="text-sm">${this.escapeHtml(message)}</p>
                </div>
            `;
        } else {
            messageDiv.innerHTML = `
                <div class="bg-gradient-to-r from-purple-500 to-indigo-600 p-2.5 rounded-full">
                    <i class="fas fa-robot text-white text-sm"></i>
                </div>
                <div class="bg-white p-4 rounded-lg shadow-sm max-w-xs border border-gray-100">
                    <p class="text-sm text-gray-800">${this.escapeHtml(message)}</p>
                </div>
            `;
        }

        chatContainer.appendChild(messageDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    /**
     * Setup periodic updates
     */
    setupPeriodicUpdates() {
        // Dashboard updates
        this.intervals.set('dashboard', setInterval(() => {
            if (this.modules.dashboard && this.state.initialized) {
                this.modules.dashboard.updateData();
            }
        }, this.config.updateIntervals.dashboard));

        // Real-time data updates
        this.intervals.set('realtime', setInterval(() => {
            if (this.state.connected && this.state.initialized) {
                this.updateRealTimeData();
            }
        }, this.config.updateIntervals.realtime));

        // Chart updates
        this.intervals.set('charts', setInterval(() => {
            if (this.modules.charts && this.state.initialized) {
                this.modules.charts.updateCharts();
            }
        }, this.config.updateIntervals.charts));

        console.log('✅ Periodic updates setup complete');
    }

    /**
     * API call helper
     */
    async apiCall(endpoint, options = {}) {
        const defaultOptions = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json'
            }
        };

        const finalOptions = { ...defaultOptions, ...options };

        try {
            const response = await fetch(`${this.config.apiBaseUrl}${endpoint}`, finalOptions);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || `HTTP error! status: ${response.status}`);
            }

            return { success: true, data: data.data || data };

        } catch (error) {
            console.error(`❌ API call failed (${endpoint}):`, error);
            return { success: false, error: error.message };
        }
    }

    /**
     * Show loading state
     */
    showLoading(key) {
        this.state.loadingStates.add(key);

        // Update UI
        const loadingElement = document.getElementById('data-loading');
        if (loadingElement) {
            loadingElement.classList.remove('hidden');
        }
    }

    /**
     * Hide loading state
     */
    hideLoading(key) {
        this.state.loadingStates.delete(key);

        // Update UI if no more loading states
        if (this.state.loadingStates.size === 0) {
            const loadingElement = document.getElementById('data-loading');
            if (loadingElement) {
                loadingElement.classList.add('hidden');
            }
        }
    }

    /**
     * Show notification
     */
    showNotification(message, type = 'info', duration = 5000) {
        const notification = {
            id: Date.now().toString(),
            message,
            type,
            timestamp: new Date().toISOString()
        };

        this.state.notifications.unshift(notification);

        // Update UI
        this.updateNotificationUI();

        // Create toast
        this.createToast(notification, duration);

        // Limit notifications array
        if (this.state.notifications.length > 50) {
            this.state.notifications = this.state.notifications.slice(0, 50);
        }
    }

    /**
     * Create toast notification
     */
    createToast(notification, duration) {
        const toastContainer = document.getElementById('toast-container');
        if (!toastContainer) return;

        const toast = document.createElement('div');
        toast.className = `toast toast-${notification.type}`;
        toast.innerHTML = `
            <div class="toast-header">
                <div class="toast-title">${this.getNotificationTitle(notification.type)}</div>
                <button class="toast-close" onclick="this.parentElement.parentElement.remove()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <div class="toast-body">
                ${this.escapeHtml(notification.message)}
            </div>
        `;

        toastContainer.appendChild(toast);

        // Show toast
        setTimeout(() => toast.classList.add('show'), 100);

        // Auto remove
        if (duration > 0) {
            setTimeout(() => {
                if (toast.parentElement) {
                    toast.classList.remove('show');
                    setTimeout(() => toast.remove(), 300);
                }
            }, duration);
        }
    }

    /**
     * Handle application errors
     */
    handleError(error, context = '') {
        console.error('❌ Application error:', error);

        const errorMessage = context ? `${context}: ${error.message}` : error.message;
        this.showNotification(errorMessage, 'error', 10000);

        // Log to analytics (if available)
        if (window.gtag) {
            window.gtag('event', 'exception', {
                description: errorMessage,
                fatal: false
            });
        }
    }

    /**
     * Utility methods
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    getNotificationTitle(type) {
        const titles = {
            success: 'Success',
            error: 'Error',
            warning: 'Warning',
            info: 'Information'
        };
        return titles[type] || 'Notification';
    }

    async loadUserPreferences() {
        try {
            const saved = localStorage.getItem('smartcity_preferences');
            if (saved) {
                this.state.preferences = JSON.parse(saved);
            }
        } catch (error) {
            console.warn('⚠️ Failed to load user preferences:', error);
        }
    }

    setupTheme() {
        const theme = this.state.preferences.theme || 'light';
        document.documentElement.setAttribute('data-theme', theme);
    }

    setupApiClient() {
        // Setup default headers, interceptors, etc.
        console.log('✅ API client setup complete');
    }

    setupErrorHandling() {
        window.addEventListener('error', (event) => {
            this.handleError(event.error, 'Uncaught error');
        });

        window.addEventListener('unhandledrejection', (event) => {
            this.handleError(event.reason, 'Unhandled promise rejection');
        });
    }

    async setupServiceWorker() {
        if ('serviceWorker' in navigator) {
            try {
                await navigator.serviceWorker.register('/sw.js');
                console.log('✅ Service worker registered');
            } catch (error) {
                console.warn('⚠️ Service worker registration failed:', error);
            }
        }
    }

    // Event handlers
    handleBeforeUnload(event) {
        // Save user preferences
        try {
            localStorage.setItem('smartcity_preferences', JSON.stringify(this.state.preferences));
        } catch (error) {
            console.warn('⚠️ Failed to save preferences:', error);
        }
    }

    handleOnline() {
        console.log('📡 Connection restored');
        this.showNotification('Connection restored', 'success', 3000);

        // Reconnect WebSocket if needed
        if (this.modules.websocket && !this.state.connected) {
            this.modules.websocket.reconnect();
        }
    }

    handleOffline() {
        console.log('📡 Connection lost');
        this.showNotification('Connection lost - working offline', 'warning', 5000);
        this.state.connected = false;
    }

    handleResize() {
        // Responsive updates
        if (this.modules.charts) {
            this.modules.charts.handleResize();
        }

        if (this.modules.map) {
            this.modules.map.invalidateSize();
        }
    }

    handleKeyboard(event) {
        // Global keyboard shortcuts
        if (event.ctrlKey || event.metaKey) {
            switch (event.key) {
                case 'k':
                    event.preventDefault();
                    this.focusSearch();
                    break;
                case 'r':
                    event.preventDefault();
                    this.refreshData();
                    break;
            }
        }

        // Escape key handling
        if (event.key === 'Escape') {
            this.closeModals();
            this.closeDropdowns();
        }
    }

    handleGlobalClick(event) {
        // Close dropdowns when clicking outside
        const dropdown = event.target.closest('.dropdown');
        if (!dropdown) {
            this.closeDropdowns();
        }

        // Handle modal backdrop clicks
        if (event.target.classList.contains('modal-backdrop')) {
            this.closeModals();
        }
    }

    // UI initialization methods
    initializeDropdowns() {
        const dropdownButtons = document.querySelectorAll('[data-dropdown]');
        dropdownButtons.forEach(button => {
            button.addEventListener('click', (e) => {
                e.stopPropagation();
                const dropdownId = button.getAttribute('data-dropdown');
                this.toggleDropdown(dropdownId);
            });
        });
    }

    initializeModals() {
        const modalTriggers = document.querySelectorAll('[data-modal]');
        modalTriggers.forEach(trigger => {
            trigger.addEventListener('click', (e) => {
                e.preventDefault();
                const modalId = trigger.getAttribute('data-modal');
                this.openModal(modalId);
            });
        });

        const modalCloses = document.querySelectorAll('.modal-close, [data-modal-close]');
        modalCloses.forEach(close => {
            close.addEventListener('click', () => {
                this.closeModals();
            });
        });
    }

    initializeTooltips() {
        const tooltipElements = document.querySelectorAll('[data-tooltip]');
        tooltipElements.forEach(element => {
            element.addEventListener('mouseenter', (e) => {
                this.showTooltip(e.target, e.target.getAttribute('data-tooltip'));
            });

            element.addEventListener('mouseleave', () => {
                this.hideTooltip();
            });
        });
    }

    initializeFormValidation() {
        const forms = document.querySelectorAll('form[data-validate]');
        forms.forEach(form => {
            form.addEventListener('submit', (e) => {
                if (!this.validateForm(form)) {
                    e.preventDefault();
                }
            });
        });
    }

    initializeResponsive() {
        // Setup mobile menu toggle
        const mobileMenuButton = document.getElementById('mobile-menu-toggle');
        const sidebar = document.querySelector('.sidebar');

        if (mobileMenuButton && sidebar) {
            mobileMenuButton.addEventListener('click', () => {
                sidebar.classList.toggle('open');
            });
        }

        // Handle responsive breakpoint changes
        this.handleResize();
    }

    // Cleanup method
    destroy() {
        // Clear intervals
        this.intervals.forEach((interval) => {
            clearInterval(interval);
        });
        this.intervals.clear();

        // Close WebSocket connection
        if (this.modules.websocket) {
            this.modules.websocket.disconnect();
        }

        // Remove event listeners
        // (In a real app, you'd store references to remove them)

        console.log('🧹 Application cleanup complete');
    }
}

// Initialize application when DOM is loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        window.SmartCityApp = new SmartCityApp();
    });
} else {
    window.SmartCityApp = new SmartCityApp();
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = SmartCityApp;
}
