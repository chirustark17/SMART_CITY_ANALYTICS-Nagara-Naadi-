/**
 * Smart City Analytics - Chart Management
 * Handles all chart creation, updates, and interactions using Chart.js
 */

class ChartManager {
    constructor() {
        this.charts = new Map();
        this.defaultColors = [
            'rgba(59, 130, 246, 0.8)',   // blue
            'rgba(16, 185, 129, 0.8)',   // green
            'rgba(245, 158, 11, 0.8)',   // yellow
            'rgba(239, 68, 68, 0.8)',    // red
            'rgba(124, 58, 237, 0.8)',   // purple
            'rgba(236, 72, 153, 0.8)',   // pink
        ];

        this.chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        padding: 20,
                        usePointStyle: true
                    }
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    titleColor: 'white',
                    bodyColor: 'white',
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1
                }
            },
            scales: {
                x: {
                    display: true,
                    grid: {
                        color: 'rgba(0, 0, 0, 0.1)'
                    }
                },
                y: {
                    display: true,
                    grid: {
                        color: 'rgba(0, 0, 0, 0.1)'
                    }
                }
            }
        };
    }

    async init() {
        try {
            // Initialize Chart.js defaults
            Chart.defaults.font.family = 'Inter, sans-serif';
            Chart.defaults.color = '#374151';

            // Create initial charts
            await this.createTrafficChart();
            await this.createAirQualityChart();
            await this.createWeatherChart();
            await this.createAnomaliesChart();

            console.log('✅ Chart Manager initialized');
        } catch (error) {
            console.error('❌ Chart Manager initialization error:', error);
        }
    }

    async createTrafficChart() {
        const canvas = document.getElementById('trafficChart');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');

        const chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Congestion Level',
                    data: [],
                    borderColor: this.defaultColors[0],
                    backgroundColor: this.defaultColors[0].replace('0.8', '0.1'),
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                }, {
                    label: 'Average Speed',
                    data: [],
                    borderColor: this.defaultColors[1],
                    backgroundColor: this.defaultColors[1].replace('0.8', '0.1'),
                    borderWidth: 2,
                    fill: false,
                    yAxisID: 'y1'
                }]
            },
            options: {
                ...this.chartOptions,
                scales: {
                    ...this.chartOptions.scales,
                    y: {
                        ...this.chartOptions.scales.y,
                        title: {
                            display: true,
                            text: 'Congestion Level (0-10)'
                        },
                        min: 0,
                        max: 10
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: 'Speed (km/h)'
                        },
                        grid: {
                            drawOnChartArea: false,
                        },
                    }
                }
            }
        });

        this.charts.set('traffic', chart);
    }

    async createAirQualityChart() {
        const canvas = document.getElementById('airQualityChart');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');

        const chart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['PM2.5', 'PM10', 'NO2', 'O3', 'CO', 'SO2'],
                datasets: [{
                    label: 'Current Levels',
                    data: [0, 0, 0, 0, 0, 0],
                    backgroundColor: this.defaultColors.map(color => color.replace('0.8', '0.6')),
                    borderColor: this.defaultColors,
                    borderWidth: 1
                }]
            },
            options: {
                ...this.chartOptions,
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Concentration (μg/m³)'
                        }
                    }
                }
            }
        });

        this.charts.set('airQuality', chart);
    }

    async createWeatherChart() {
        const canvas = document.getElementById('weatherChart');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');

        const chart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Temperature', 'Humidity', 'Wind Speed', 'Pressure'],
                datasets: [{
                    data: [25, 65, 15, 1013],
                    backgroundColor: this.defaultColors.slice(0, 4),
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.parsed;

                                switch(label) {
                                    case 'Temperature':
                                        return `${label}: ${value}°C`;
                                    case 'Humidity':
                                        return `${label}: ${value}%`;
                                    case 'Wind Speed':
                                        return `${label}: ${value} km/h`;
                                    case 'Pressure':
                                        return `${label}: ${value} hPa`;
                                    default:
                                        return `${label}: ${value}`;
                                }
                            }
                        }
                    }
                }
            }
        });

        this.charts.set('weather', chart);
    }

    async createAnomaliesChart() {
        const canvas = document.getElementById('anomaliesChart');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');

        const chart = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: ['Traffic', 'Air Quality', 'Weather', 'Sensors', 'Network', 'System'],
                datasets: [{
                    label: 'Anomaly Score',
                    data: [0, 0, 0, 0, 0, 0],
                    borderColor: this.defaultColors[3],
                    backgroundColor: this.defaultColors[3].replace('0.8', '0.2'),
                    borderWidth: 2,
                    pointBackgroundColor: this.defaultColors[3],
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: this.defaultColors[3]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 10,
                        ticks: {
                            stepSize: 2
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });

        this.charts.set('anomalies', chart);
    }

    updateTrafficChart(data) {
        const chart = this.charts.get('traffic');
        if (!chart || !data) return;

        const now = new Date();
        const timeLabel = now.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});

        // Add new data point
        chart.data.labels.push(timeLabel);
        chart.data.datasets[0].data.push(data.congestion || 0);
        chart.data.datasets[1].data.push(data.speed || 0);

        // Keep only last 20 points
        if (chart.data.labels.length > 20) {
            chart.data.labels.shift();
            chart.data.datasets[0].data.shift();
            chart.data.datasets[1].data.shift();
        }

        chart.update('none');
    }

    updateAirQualityChart(data) {
        const chart = this.charts.get('airQuality');
        if (!chart || !data) return;

        chart.data.datasets[0].data = [
            data.pm25 || 0,
            data.pm10 || 0,
            data.no2 || 0,
            data.o3 || 0,
            data.co || 0,
            data.so2 || 0
        ];

        chart.update('none');
    }

    updateWeatherChart(data) {
        const chart = this.charts.get('weather');
        if (!chart || !data) return;

        chart.data.datasets[0].data = [
            data.temperature || 0,
            data.humidity || 0,
            data.wind_speed || 0,
            data.pressure || 1013
        ];

        chart.update('none');
    }

    updateAnomaliesChart(data) {
        const chart = this.charts.get('anomalies');
        if (!chart || !data) return;

        chart.data.datasets[0].data = [
            data.traffic || 0,
            data.air_quality || 0,
            data.weather || 0,
            data.sensors || 0,
            data.network || 0,
            data.system || 0
        ];

        chart.update('none');
    }

    async updateCharts() {
        try {
            // Fetch latest data from API
            const response = await fetch('/api/dashboard/charts');
            if (!response.ok) return;

            const data = await response.json();

            if (data.traffic) this.updateTrafficChart(data.traffic);
            if (data.air_quality) this.updateAirQualityChart(data.air_quality);
            if (data.weather) this.updateWeatherChart(data.weather);
            if (data.anomalies) this.updateAnomaliesChart(data.anomalies);

        } catch (error) {
            console.error('❌ Chart update error:', error);
        }
    }

    handleResize() {
        this.charts.forEach(chart => {
            chart.resize();
        });
    }

    destroyChart(chartName) {
        const chart = this.charts.get(chartName);
        if (chart) {
            chart.destroy();
            this.charts.delete(chartName);
        }
    }

    destroyAll() {
        this.charts.forEach(chart => chart.destroy());
        this.charts.clear();
    }
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ChartManager;
} else {
    window.ChartManager = ChartManager;
}
