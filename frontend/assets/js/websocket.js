/**
 * Smart City Analytics - WebSocket Manager
 * Handles WebSocket connections for real-time data updates
 */

class WebSocketManager {
    constructor(url) {
        this.url = url;
        this.socket = null;
        this.isConnected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000; // Start with 1 second
        this.maxReconnectDelay = 30000; // Max 30 seconds
        this.heartbeatInterval = 30000; // 30 seconds
        this.heartbeatTimer = null;
        this.subscriptions = new Set();
        this.messageQueue = [];
        this.eventHandlers = new Map();

        // Bind methods
        this.connect = this.connect.bind(this);
        this.disconnect = this.disconnect.bind(this);
        this.onOpen = this.onOpen.bind(this);
        this.onClose = this.onClose.bind(this);
        this.onMessage = this.onMessage.bind(this);
        this.onError = this.onError.bind(this);
        this.sendHeartbeat = this.sendHeartbeat.bind(this);
    }

    async connect() {
        try {
            console.log('🔌 Connecting to WebSocket:', this.url);

            this.socket = new WebSocket(this.url);

            this.socket.onopen = this.onOpen;
            this.socket.onclose = this.onClose;
            this.socket.onmessage = this.onMessage;
            this.socket.onerror = this.onError;

            return new Promise((resolve, reject) => {
                const timeout = setTimeout(() => {
                    reject(new Error('WebSocket connection timeout'));
                }, 10000);

                this.socket.addEventListener('open', () => {
                    clearTimeout(timeout);
                    resolve();
                });

                this.socket.addEventListener('error', (error) => {
                    clearTimeout(timeout);
                    reject(error);
                });
            });

        } catch (error) {
            console.error('❌ WebSocket connection error:', error);
            throw error;
        }
    }

    disconnect() {
        console.log('🔌 Disconnecting WebSocket...');

        if (this.heartbeatTimer) {
            clearInterval(this.heartbeatTimer);
            this.heartbeatTimer = null;
        }

        if (this.socket) {
            this.socket.close(1000, 'Normal closure');
        }

        this.isConnected = false;
        this.subscriptions.clear();
        this.messageQueue = [];
    }

    onOpen(event) {
        console.log('✅ WebSocket connected');

        this.isConnected = true;
        this.reconnectAttempts = 0;
        this.reconnectDelay = 1000;

        // Start heartbeat
        this.startHeartbeat();

        // Send queued messages
        this.sendQueuedMessages();

        // Re-establish subscriptions
        this.reestablishSubscriptions();

        // Emit connected event
        this.emit('connected', { timestamp: new Date() });

        // Show connection status
        this.updateConnectionStatus(true);
    }

    onClose(event) {
        console.log('🔌 WebSocket disconnected:', event.code, event.reason);

        this.isConnected = false;

        if (this.heartbeatTimer) {
            clearInterval(this.heartbeatTimer);
            this.heartbeatTimer = null;
        }

        // Emit disconnected event
        this.emit('disconnected', {
            code: event.code,
            reason: event.reason,
            timestamp: new Date()
        });

        // Show connection status
        this.updateConnectionStatus(false);

        // Attempt reconnection if not a normal closure
        if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
            this.attemptReconnection();
        }
    }

    onMessage(event) {
        try {
            const data = JSON.parse(event.data);

            // Handle different message types
            switch (data.type) {
                case 'pong':
                    // Heartbeat response
                    console.log('💗 Heartbeat pong received');
                    break;

                case 'live_update':
                    this.handleLiveUpdate(data);
                    break;

                case 'anomaly_alert':
                    this.handleAnomalyAlert(data);
                    break;

                case 'system_status':
                    this.handleSystemStatus(data);
                    break;

                case 'data_update':
                    this.handleDataUpdate(data);
                    break;

                case 'subscription':
                    this.handleSubscriptionResponse(data);
                    break;

                case 'error':
                    this.handleServerError(data);
                    break;

                default:
                    console.log('📨 Unknown message type:', data.type);
                    break;
            }

            // Emit raw message event
            this.emit('message', data);

        } catch (error) {
            console.error('❌ WebSocket message parsing error:', error);
        }
    }

    onError(error) {
        console.error('❌ WebSocket error:', error);
        this.emit('error', error);
    }

    send(data) {
        if (this.isConnected && this.socket.readyState === WebSocket.OPEN) {
            try {
                this.socket.send(JSON.stringify(data));
                return true;
            } catch (error) {
                console.error('❌ WebSocket send error:', error);
                this.messageQueue.push(data);
                return false;
            }
        } else {
            // Queue message for later
            this.messageQueue.push(data);
            return false;
        }
    }

    subscribe(subscriptionType) {
        console.log(`📡 Subscribing to: ${subscriptionType}`);

        this.subscriptions.add(subscriptionType);

        const message = {
            type: 'subscribe',
            subscription: subscriptionType,
            timestamp: new Date().toISOString()
        };

        return this.send(message);
    }

    unsubscribe(subscriptionType) {
        console.log(`📡 Unsubscribing from: ${subscriptionType}`);

        this.subscriptions.delete(subscriptionType);

        const message = {
            type: 'unsubscribe',
            subscription: subscriptionType,
            timestamp: new Date().toISOString()
        };

        return this.send(message);
    }

    startHeartbeat() {
        if (this.heartbeatTimer) {
            clearInterval(this.heartbeatTimer);
        }

        this.heartbeatTimer = setInterval(this.sendHeartbeat, this.heartbeatInterval);
        console.log('💗 Heartbeat started');
    }

    sendHeartbeat() {
        const heartbeat = {
            type: 'ping',
            timestamp: new Date().toISOString()
        };

        if (!this.send(heartbeat)) {
            console.warn('⚠️ Failed to send heartbeat');
        }
    }

    sendQueuedMessages() {
        if (this.messageQueue.length === 0) return;

        console.log(`📤 Sending ${this.messageQueue.length} queued messages`);

        const queue = [...this.messageQueue];
        this.messageQueue = [];

        queue.forEach(message => {
            this.send(message);
        });
    }

    reestablishSubscriptions() {
        console.log(`📡 Re-establishing ${this.subscriptions.size} subscriptions`);

        this.subscriptions.forEach(subscription => {
            const message = {
                type: 'subscribe',
                subscription: subscription,
                timestamp: new Date().toISOString()
            };
            this.send(message);
        });
    }

    async attemptReconnection() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('❌ Max reconnection attempts reached');
            this.emit('max_reconnects_reached');
            return;
        }

        this.reconnectAttempts++;

        console.log(`🔄 Attempting reconnection ${this.reconnectAttempts}/${this.maxReconnectAttempts} in ${this.reconnectDelay}ms`);

        await new Promise(resolve => setTimeout(resolve, this.reconnectDelay));

        try {
            await this.connect();
        } catch (error) {
            console.error('❌ Reconnection failed:', error);

            // Exponential backoff
            this.reconnectDelay = Math.min(this.reconnectDelay * 2, this.maxReconnectDelay);

            // Try again
            this.attemptReconnection();
        }
    }

    async reconnect() {
        this.disconnect();
        this.reconnectAttempts = 0;
        this.reconnectDelay = 1000;

        try {
            await this.connect();
        } catch (error) {
            console.error('❌ Manual reconnection failed:', error);
            throw error;
        }
    }

    // Message handlers
    handleLiveUpdate(data) {
        console.log('📊 Live update received:', data.data_type);
        this.emit('live_update', data.data);
        this.emit(`${data.data_type}_update`, data.data);
    }

    handleAnomalyAlert(data) {
        console.log('🚨 Anomaly alert received:', data.data.severity);
        this.emit('anomaly_alert', data.data);

        // Show browser notification for critical alerts
        if (data.data.severity === 'critical' && 'Notification' in window) {
            if (Notification.permission === 'granted') {
                new Notification('Smart City Alert', {
                    body: data.data.message || 'Critical anomaly detected',
                    icon: '/favicon.ico',
                    tag: 'smart-city-alert'
                });
            }
        }
    }

    handleSystemStatus(data) {
        console.log('⚙️ System status update:', data.data);
        this.emit('system_status', data.data);
    }

    handleDataUpdate(data) {
        console.log('📈 Data update received:', data.subscription);
        this.emit('data_update', data);
        this.emit(`${data.subscription}_data`, data.data);
    }

    handleSubscriptionResponse(data) {
        console.log(`📡 Subscription ${data.status}:`, data.subscription);
        this.emit('subscription_response', data);
    }

    handleServerError(data) {
        console.error('❌ Server error:', data.error);
        this.emit('server_error', data);
    }

    // Event system
    on(event, handler) {
        if (!this.eventHandlers.has(event)) {
            this.eventHandlers.set(event, new Set());
        }
        this.eventHandlers.get(event).add(handler);
    }

    off(event, handler) {
        if (this.eventHandlers.has(event)) {
            this.eventHandlers.get(event).delete(handler);
        }
    }

    emit(event, data) {
        if (this.eventHandlers.has(event)) {
            this.eventHandlers.get(event).forEach(handler => {
                try {
                    handler(data);
                } catch (error) {
                    console.error(`❌ Event handler error for ${event}:`, error);
                }
            });
        }
    }

    // UI helpers
    updateConnectionStatus(connected) {
        const statusElement = document.getElementById('connection-status');
        if (statusElement) {
            statusElement.className = `connection-status ${connected ? 'connected' : 'disconnected'}`;
            statusElement.innerHTML = connected
                ? '<i class="fas fa-wifi text-green-500"></i> Connected'
                : '<i class="fas fa-wifi text-red-500"></i> Disconnected';
        }

        // Update nav indicator
        const navIndicator = document.querySelector('.nav-connection-indicator');
        if (navIndicator) {
            navIndicator.className = `nav-connection-indicator status-dot status-${connected ? 'online' : 'offline'}`;
        }
    }

    // Utility methods
    getConnectionInfo() {
        return {
            url: this.url,
            isConnected: this.isConnected,
            reconnectAttempts: this.reconnectAttempts,
            subscriptions: Array.from(this.subscriptions),
            queuedMessages: this.messageQueue.length,
            readyState: this.socket ? this.socket.readyState : null
        };
    }

    getSubscriptions() {
        return Array.from(this.subscriptions);
    }

    clearQueue() {
        this.messageQueue = [];
    }
}

// Auto-request notification permission
if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission().then(permission => {
        console.log(`🔔 Notification permission: ${permission}`);
    });
}

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = WebSocketManager;
} else {
    window.WebSocketManager = WebSocketManager;
}
