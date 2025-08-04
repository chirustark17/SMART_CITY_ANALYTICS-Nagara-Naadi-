/**
 * Smart City Analytics - Dashboard Management
 * Handles dashboard data loading, updates, and UI interactions
 */

class DashboardManager {
    constructor() {
        this.data = {
            overview: {},
            metrics: {},
            alerts: [],
            recentActivity: []
        };

        this.updateInterval = 30000; // 30 seconds
        this.intervalId = null;
        this.isLoading = false;

        // Bind methods
        this.updateData = this.updateData.bind(this);
        this.handleError = this.handleError.bind(this);
    }

    async init() {
        try {
            console.log('🎛️ Initializing Dashboard Manager...');

            // Load initial data
            await this.loadInitialData();

            // Setup UI event handlers
            this.setupEventHandlers();

            // Setup periodic updates
            this.startPeriodicUpdates();

            // Setup real-time updates
            this.setupRealtimeUpdates();

            console.log('✅ Dashboard Manager initialized');

        } catch (error) {
            console.error('❌ Dashboard initialization error:', error);
            this.handleError(error);
        }
    }

    async loadInitialData() {
        this.setLoadingState(true);

        try {
            // Load overview data
            await this.loadOverview();

            // Load metrics
            await this.loadMetrics();

            // Load alerts
            await this.loadAlerts();

            // Load recent activity
            await this.loadRecentActivity();

            // Update UI
            this.updateUI();

        } catch (error) {
            console.error('❌ Initial data loading error:', error);
            this.handleError(error);
        } finally {
            this.setLoadingState(false);
        }
    }

    async loadOverview() {
        try {
            const response = await fetch('/api/dashboard/overview');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const result = await response.json();
            this.data.overview = result.data || {};

            // Update overview cards
            this.updateOverviewCards();

        } catch (error) {
            console.error('❌ Overview loading error:', error);
            throw error;
        }
    }

    async loadMetrics() {
        try {
            const response = await fetch('/api/dashboard/metrics');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const result = await response.json();
            this.data.metrics = result.data || {};

            // Update metrics display
            this.updateMetricsDisplay();

        } catch (error) {
            console.error('❌ Metrics loading error:', error);
            throw error;
        }
    }

    async loadAlerts() {
        try {
            const response = await fetch('/api/alerts?limit=10');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const result = await response.json();
            this.data.alerts = result.data || [];

            // Update alerts list
            this.updateAlertsList();

        } catch (error) {
            console.error('❌ Alerts loading error:', error);
            throw error;
        }
    }

    async loadRecentActivity() {
        try {
            const response = await fetch('/api/dashboard/activity?limit=20');
            if (!response.ok) throw new Error(`HTTP ${response.status}`);

            const result = await response.json();
            this.data.recentActivity = result.data || [];

            // Update activity feed
            this.updateActivityFeed();

        } catch (error) {
            console.error('❌ Activity loading error:', error);
            throw error;
        }
    }

    updateOverviewCards() {
        const overview = this.data.overview;

        // Traffic overview
        this.updateCard('traffic-overview', {
            value: overview.traffic?.avg_congestion || 0,
            label: 'Avg Congestion',
            status: this.getTrafficStatus(overview.traffic?.avg_congestion || 0),
            trend: overview.traffic?.trend || 'stable'
        });

        // Air quality overview
        this.updateCard('air-quality-overview', {
            value: overview.air_quality?.avg_aqi || 0,
            label: 'Average AQI',
            status: this.getAQIStatus(overview.air_quality?.avg_aqi || 0),
            trend: overview.air_quality?.trend || 'stable'
        });

        // Weather overview
        this.updateCard('weather-overview', {
            value: `${overview.weather?.temperature || 0}°C`,
            label: overview.weather?.condition || 'Unknown',
            status: 'normal',
            icon: this.getWeatherIcon(overview.weather?.condition)
        });

        // System status
        this.updateCard('system-overview', {
            value: `${overview.system?.active_sensors || 0}`,
            label: 'Active Sensors',
            status: overview.system?.status || 'normal',
            uptime: overview.system?.uptime || '99.9%'
        });
    }

    updateCard(cardId, data) {
        const card = document.getElementById(cardId);
        if (!card) return;

        const valueElement = card.querySelector('.metric-value');
        const labelElement = card.querySelector('.metric-label');
        const statusElement = card.querySelector('.status-indicator');
        const trendElement = card.querySelector('.trend-indicator');

        if (valueElement) valueElement.textContent = data.value;
        if (labelElement) labelElement.textContent = data.label;

        if (statusElement) {
            statusElement.className = `status-indicator status-${data.status}`;
            statusElement.textContent = data.status;
        }

        if (trendElement && data.trend) {
            trendElement.className = `trend-indicator trend-${data.trend}`;
            trendElement.innerHTML = this.getTrendIcon(data.trend);
        }
    }

    updateMetricsDisplay() {
        const metrics = this.data.metrics;

        // Update gauge charts or metric displays
        this.updateGaugeChart('traffic-gauge', metrics.traffic?.congestion || 0, 10);
        this.updateGaugeChart('air-quality-gauge', metrics.air_quality?.aqi || 0, 500);

        // Update metric cards
        const metricsContainer = document.getElementById('metrics-container');
        if (metricsContainer && metrics.detailed) {
            this.renderDetailedMetrics(metricsContainer, metrics.detailed);
        }
    }

    updateGaugeChart(canvasId, value, maxValue) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        const centerX = canvas.width / 2;
        const centerY = canvas.height / 2;
        const radius = Math.min(centerX, centerY) - 10;

        // Clear canvas
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        // Draw gauge
        const startAngle = Math.PI;
        const endAngle = 2 * Math.PI;
        const valueAngle = startAngle + (value / maxValue) * (endAngle - startAngle);

        // Background arc
        ctx.beginPath();
        ctx.arc(centerX, centerY, radius, startAngle, endAngle);
        ctx.lineWidth = 20;
        ctx.strokeStyle = '#e5e7eb';
        ctx.stroke();

        // Value arc
        ctx.beginPath();
        ctx.arc(centerX, centerY, radius, startAngle, valueAngle);
        ctx.lineWidth = 20;
        ctx.strokeStyle = this.getValueColor(value, maxValue);
        ctx.stroke();

        // Value text
        ctx.font = '24px Inter';
        ctx.fillStyle = '#1f2937';
        ctx.textAlign = 'center';
        ctx.fillText(Math.round(value), centerX, centerY + 8);
    }

    updateAlertsList() {
        const alertsContainer = document.getElementById('alerts-list');
        if (!alertsContainer) return;

        if (this.data.alerts.length === 0) {
            alertsContainer.innerHTML = `
                <div class="text-center text-gray-500 py-8">
                    <i class="fas fa-check-circle text-3xl mb-2"></i>
                    <p>No active alerts</p>
                </div>
            `;
            return;
        }

        alertsContainer.innerHTML = this.data.alerts.map(alert => `
            <div class="alert alert-${alert.severity} mb-3" data-alert-id="${alert.id}">
                <div class="flex items-start justify-between">
                    <div class="flex items-start">
                        <i class="fas ${this.getAlertIcon(alert.type)} mr-3 mt-1"></i>
                        <div>
                            <h6 class="font-semibold mb-1">${alert.title}</h6>
                            <p class="text-sm mb-2">${alert.message}</p>
                            <div class="text-xs text-gray-500">
                                <i class="fas fa-clock mr-1"></i>
                                ${Utils.timeAgo(alert.created_at)}
                            </div>
                        </div>
                    </div>
                    <div class="flex space-x-1">
                        <button class="btn btn-sm btn-ghost" onclick="dashboard.acknowledgeAlert('${alert.id}')">
                            <i class="fas fa-check"></i>
                        </button>
                        <button class="btn btn-sm btn-ghost" onclick="dashboard.dismissAlert('${alert.id}')">
                            <i class="fas fa-times"></i>
                        </button>
                    </div>
                </div>
            </div>
        `).join('');

        // Update alerts count
        const alertsCount = document.getElementById('alerts-count');
        if (alertsCount) {
            alertsCount.textContent = this.data.alerts.length;
        }
    }

    updateActivityFeed() {
        const activityContainer = document.getElementById('activity-feed');
        if (!activityContainer) return;

        activityContainer.innerHTML = this.data.recentActivity.map(activity => `
            <div class="activity-item flex items-start space-x-3 mb-4">
                <div class="activity-icon bg-${this.getActivityColor(activity.type)}-100 p-2 rounded-full">
                    <i class="fas ${this.getActivityIcon(activity.type)} text-${this.getActivityColor(activity.type)}-600"></i>
                </div>
                <div class="activity-content flex-1">
                    <p class="text-sm text-gray-900 mb-1">${activity.description}</p>
                    <div class="text-xs text-gray-500 flex items-center">
                        <i class="fas fa-clock mr-1"></i>
                        ${Utils.timeAgo(activity.timestamp)}
                        ${activity.location ? `<span class="ml-2"><i class="fas fa-map-marker-alt mr-1"></i>${activity.location}</span>` : ''}
                    </div>
                </div>
            </div>
        `).join('');
    }

    setupEventHandlers() {
        // Refresh button
        const refreshBtn = document.getElementById('refresh-dashboard');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                this.updateData();
            });
        }

        // Export data button
        const exportBtn = document.getElementById('export-data');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => {
                this.exportData();
            });
        }

        // Time range selector
        const timeRangeSelect = document.getElementById('time-range-select');
        if (timeRangeSelect) {
            timeRangeSelect.addEventListener('change', (e) => {
                this.changeTimeRange(e.target.value);
            });
        }

        // Auto-refresh toggle
        const autoRefreshToggle = document.getElementById('auto-refresh-toggle');
        if (autoRefreshToggle) {
            autoRefreshToggle.addEventListener('change', (e) => {
                if (e.target.checked) {
                    this.startPeriodicUpdates();
                } else {
                    this.stopPeriodicUpdates();
                }
            });
        }
    }

    setupRealtimeUpdates() {
        // Listen for WebSocket updates
        if (window.SmartCityApp && window.SmartCityApp.modules.websocket) {
            const ws = window.SmartCityApp.modules.websocket;

            ws.on('data_update', (data) => {
                this.handleRealtimeUpdate(data);
            });

            ws.on('alert', (alert) => {
                this.handleNewAlert(alert);
            });
        }
    }

    handleRealtimeUpdate(data) {
        if (data.type === 'traffic') {
            this.data.overview.traffic = { ...this.data.overview.traffic, ...data };
            this.updateOverviewCards();
        } else if (data.type === 'air_quality') {
            this.data.overview.air_quality = { ...this.data.overview.air_quality, ...data };
            this.updateOverviewCards();
        }
    }

    handleNewAlert(alert) {
        // Add to alerts array
        this.data.alerts.unshift(alert);

        // Keep only latest 10 alerts
        if (this.data.alerts.length > 10) {
            this.data.alerts = this.data.alerts.slice(0, 10);
        }

        // Update UI
        this.updateAlertsList();

        // Show notification
        if (window.SmartCityApp) {
            window.SmartCityApp.showNotification(alert.title, alert.severity, 10000);
        }
    }

    async updateData() {
        if (this.isLoading) return;

        try {
            await this.loadInitialData();
        } catch (error) {
            console.error('❌ Dashboard update error:', error);
        }
    }

    startPeriodicUpdates() {
        if (this.intervalId) return;

        this.intervalId = setInterval(() => {
            this.updateData();
        }, this.updateInterval);

        console.log('✅ Periodic updates started');
    }

    stopPeriodicUpdates() {
        if (this.intervalId) {
            clearInterval(this.intervalId);
            this.intervalId = null;
            console.log('⏹️ Periodic updates stopped');
        }
    }

    setLoadingState(loading) {
        this.isLoading = loading;

        const loadingIndicator = document.getElementById('dashboard-loading');
        const refreshBtn = document.getElementById('refresh-dashboard');

        if (loadingIndicator) {
            loadingIndicator.classList.toggle('hidden', !loading);
        }

        if (refreshBtn) {
            refreshBtn.disabled = loading;
            if (loading) {
                refreshBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
            } else {
                refreshBtn.innerHTML = '<i class="fas fa-sync"></i> Refresh';
            }
        }
    }

    async acknowledgeAlert(alertId) {
        try {
            const response = await fetch(`/api/alerts/${alertId}/acknowledge`, {
                method: 'POST'
            });

            if (response.ok) {
                // Remove from alerts array
                this.data.alerts = this.data.alerts.filter(alert => alert.id !== alertId);
                this.updateAlertsList();
            }
        } catch (error) {
            console.error('❌ Error acknowledging alert:', error);
        }
    }

    async dismissAlert(alertId) {
        try {
            const response = await fetch(`/api/alerts/${alertId}/dismiss`, {
                method: 'POST'
            });

            if (response.ok) {
                // Remove from alerts array
                this.data.alerts = this.data.alerts.filter(alert => alert.id !== alertId);
                this.updateAlertsList();
            }
        } catch (error) {
            console.error('❌ Error dismissing alert:', error);
        }
    }

    async exportData() {
        try {
            const exportData = {
                overview: this.data.overview,
                metrics: this.data.metrics,
                alerts: this.data.alerts,
                activity: this.data.recentActivity,
                exported_at: new Date().toISOString()
            };

            const filename = `smart_city_dashboard_${new Date().toISOString().split('T')[0]}.json`;
            Utils.downloadData(exportData, filename, 'application/json');

        } catch (error) {
            console.error('❌ Export error:', error);
        }
    }

    updateUI() {
        this.updateOverviewCards();
        this.updateMetricsDisplay();
        this.updateAlertsList();
        this.updateActivityFeed();
    }

    handleError(error) {
        console.error('❌ Dashboard error:', error);

        if (window.SmartCityApp) {
            window.SmartCityApp.showNotification(
                'Dashboard update failed. Please try again.',
                'error',
                5000
            );
        }
    }

    // Helper methods
    getTrafficStatus(congestion) {
        if (congestion <= 3) return 'good';
        if (congestion <= 6) return 'moderate';
        if (congestion <= 8) return 'heavy';
        return 'severe';
    }

    getAQIStatus(aqi) {
        if (aqi <= 50) return 'good';
        if (aqi <= 100) return 'moderate';
        if (aqi <= 150) return 'unhealthy-sensitive';
        return 'unhealthy';
    }

    getTrendIcon(trend) {
        const icons = {
            increasing: '<i class="fas fa-arrow-up text-red-500"></i>',
            decreasing: '<i class="fas fa-arrow-down text-green-500"></i>',
            stable: '<i class="fas fa-minus text-gray-500"></i>'
        };
        return icons[trend] || icons.stable;
    }

    getWeatherIcon(condition) {
        const icons = {
            'clear': 'fa-sun',
            'cloudy': 'fa-cloud',
            'rain': 'fa-cloud-rain',
            'snow': 'fa-snowflake',
            'storm': 'fa-bolt'
        };
        return icons[condition?.toLowerCase()] || 'fa-cloud';
    }

    getAlertIcon(type) {
        const icons = {
            traffic: 'fa-car',
            air_quality: 'fa-lungs',
            weather: 'fa-cloud',
            system: 'fa-server',
            security: 'fa-shield-alt'
        };
        return icons[type] || 'fa-exclamation-triangle';
    }

    getActivityIcon(type) {
        const icons = {
            sensor_update: 'fa-sensors',
            data_processed: 'fa-database',
            alert_generated: 'fa-bell',
            system_event: 'fa-cog',
            user_action: 'fa-user'
        };
        return icons[type] || 'fa-info-circle';
    }

    getActivityColor(type) {
        const colors = {
            sensor_update: 'blue',
            data_processed: 'green',
            alert_generated: 'red',
            system_event: 'purple',
            user_action: 'gray'
        };
        return colors[type] || 'gray';
    }

    getValueColor(value, maxValue) {
        const ratio = value / maxValue;
        if (ratio <= 0.3) return '#22c55e'; // green
        if (ratio <= 0.6) return '#f59e0b'; // yellow
        if (ratio <= 0.8) return '#f97316'; // orange
        return '#ef4444'; // red
    }
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = DashboardManager;
} else {
    window.DashboardManager = DashboardManager;

    // Create global instance
    window.dashboard = new DashboardManager();
}
