"""
WebSocket Service for Smart City Analytics
Handles real-time WebSocket connections and data broadcasting
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Any
from fastapi import WebSocket, WebSocketDisconnect
from enum import Enum
import uuid
import time
from concurrent.futures import ThreadPoolExecutor
import weakref

# Configure logging
logger = logging.getLogger(__name__)


class MessageType(str, Enum):
    """WebSocket message types"""

    CONNECTION = "connection"
    PING = "ping"
    PONG = "pong"
    SUBSCRIBE = "subscribe"
    UNSUBSCRIBE = "unsubscribe"
    DATA_UPDATE = "data_update"
    LIVE_UPDATE = "live_update"
    ANOMALY_ALERT = "anomaly_alert"
    SYSTEM_STATUS = "system_status"
    ERROR = "error"


class SubscriptionType(str, Enum):
    """Available subscription types"""

    ALL = "all"
    TRAFFIC = "traffic"
    AIR_QUALITY = "air_quality"
    WEATHER = "weather"
    ANOMALIES = "anomalies"
    SYSTEM = "system"


class WebSocketConnection:
    """Represents a WebSocket connection with metadata"""

    def __init__(self, websocket: WebSocket, client_id: str, room: str = "default"):
        self.websocket = websocket
        self.client_id = client_id
        self.room = room
        self.connected_at = datetime.now()
        self.last_ping = datetime.now()
        self.subscriptions: Set[SubscriptionType] = set()
        self.is_active = True
        self.message_count = 0
        self.error_count = 0
        self.user_agent = None
        self.ip_address = None

    async def send_message(self, message: Dict[str, Any]) -> bool:
        """Send message to client with error handling"""
        try:
            if not self.is_active:
                return False

            await self.websocket.send_json(message)
            self.message_count += 1
            return True

        except Exception as e:
            logger.error(f"Error sending message to {self.client_id}: {e}")
            self.error_count += 1
            self.is_active = False
            return False

    def update_last_ping(self):
        """Update last ping timestamp"""
        self.last_ping = datetime.now()

    def add_subscription(self, subscription: SubscriptionType):
        """Add subscription type"""
        self.subscriptions.add(subscription)

    def remove_subscription(self, subscription: SubscriptionType):
        """Remove subscription type"""
        self.subscriptions.discard(subscription)

    def has_subscription(self, subscription: SubscriptionType) -> bool:
        """Check if client has subscription"""
        return (
            subscription in self.subscriptions
            or SubscriptionType.ALL in self.subscriptions
        )

    def get_connection_info(self) -> Dict[str, Any]:
        """Get connection information"""
        return {
            "client_id": self.client_id,
            "room": self.room,
            "connected_at": self.connected_at.isoformat(),
            "last_ping": self.last_ping.isoformat(),
            "subscriptions": list(self.subscriptions),
            "message_count": self.message_count,
            "error_count": self.error_count,
            "uptime_seconds": (datetime.now() - self.connected_at).total_seconds(),
            "is_active": self.is_active,
        }


class WebSocketManager:
    """Enhanced WebSocket connection manager with advanced features"""

    def __init__(self):
        self.connections: Dict[str, WebSocketConnection] = {}
        self.rooms: Dict[str, Set[str]] = {}  # room_name -> set of client_ids
        self.subscriptions: Dict[SubscriptionType, Set[str]] = {
            sub_type: set() for sub_type in SubscriptionType
        }
        self.message_history: List[Dict[str, Any]] = []
        self.max_history_size = 100
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.stats = {
            "total_connections": 0,
            "total_messages": 0,
            "total_errors": 0,
            "start_time": datetime.now(),
        }

        # Start background tasks
        asyncio.create_task(self._connection_health_monitor())
        asyncio.create_task(self._cleanup_inactive_connections())

    async def connect(
        self,
        websocket: WebSocket,
        room: str = "default",
        client_id: Optional[str] = None,
    ) -> str:
        """Connect a new WebSocket client"""
        if not client_id:
            client_id = str(uuid.uuid4())[:8]

        try:
            await websocket.accept()

            # Create connection object
            connection = WebSocketConnection(websocket, client_id, room)

            # Extract client info
            headers = dict(websocket.headers)
            connection.user_agent = headers.get("user-agent", "Unknown")
            connection.ip_address = (
                websocket.client.host if websocket.client else "Unknown"
            )

            # Store connection
            self.connections[client_id] = connection

            # Add to room
            if room not in self.rooms:
                self.rooms[room] = set()
            self.rooms[room].add(client_id)

            # Update stats
            self.stats["total_connections"] += 1

            logger.info(f"WebSocket connected: {client_id} in room {room}")

            # Send welcome message
            await self.send_to_client(
                client_id,
                {
                    "type": MessageType.CONNECTION,
                    "status": "connected",
                    "client_id": client_id,
                    "room": room,
                    "timestamp": datetime.now().isoformat(),
                    "message": f"Connected to Smart City Analytics - Room: {room}",
                },
            )

            return client_id

        except Exception as e:
            logger.error(f"Connection error: {e}")
            raise

    async def disconnect(self, client_id: str, reason: str = "normal"):
        """Disconnect a WebSocket client"""
        if client_id not in self.connections:
            return

        connection = self.connections[client_id]

        try:
            # Remove from room
            if connection.room in self.rooms:
                self.rooms[connection.room].discard(client_id)
                if not self.rooms[connection.room]:
                    del self.rooms[connection.room]

            # Remove from subscriptions
            for sub_type in SubscriptionType:
                self.subscriptions[sub_type].discard(client_id)

            # Close WebSocket if still active
            if connection.is_active:
                try:
                    await connection.websocket.close()
                except:
                    pass

            # Remove connection
            del self.connections[client_id]

            logger.info(f"WebSocket disconnected: {client_id} - Reason: {reason}")

        except Exception as e:
            logger.error(f"Disconnect error for {client_id}: {e}")

    async def handle_message(self, client_id: str, message: Dict[str, Any]) -> bool:
        """Handle incoming WebSocket message"""
        if client_id not in self.connections:
            return False

        connection = self.connections[client_id]
        message_type = message.get("type")

        try:
            if message_type == MessageType.PING:
                connection.update_last_ping()
                await self.send_to_client(
                    client_id,
                    {"type": MessageType.PONG, "timestamp": datetime.now().isoformat()},
                )

            elif message_type == MessageType.SUBSCRIBE:
                subscription = message.get("subscription")
                if subscription and subscription in [s.value for s in SubscriptionType]:
                    sub_type = SubscriptionType(subscription)
                    connection.add_subscription(sub_type)
                    self.subscriptions[sub_type].add(client_id)

                    await self.send_to_client(
                        client_id,
                        {
                            "type": MessageType.SUBSCRIBE,
                            "subscription": subscription,
                            "status": "subscribed",
                            "timestamp": datetime.now().isoformat(),
                        },
                    )

                    # Send latest data for this subscription
                    await self._send_subscription_data(client_id, sub_type)

            elif message_type == MessageType.UNSUBSCRIBE:
                subscription = message.get("subscription")
                if subscription and subscription in [s.value for s in SubscriptionType]:
                    sub_type = SubscriptionType(subscription)
                    connection.remove_subscription(sub_type)
                    self.subscriptions[sub_type].discard(client_id)

                    await self.send_to_client(
                        client_id,
                        {
                            "type": MessageType.UNSUBSCRIBE,
                            "subscription": subscription,
                            "status": "unsubscribed",
                            "timestamp": datetime.now().isoformat(),
                        },
                    )

            return True

        except Exception as e:
            logger.error(f"Message handling error for {client_id}: {e}")
            connection.error_count += 1

            await self.send_to_client(
                client_id,
                {
                    "type": MessageType.ERROR,
                    "error": "Message processing failed",
                    "timestamp": datetime.now().isoformat(),
                },
            )

            return False

    async def send_to_client(self, client_id: str, message: Dict[str, Any]) -> bool:
        """Send message to specific client"""
        if client_id not in self.connections:
            return False

        connection = self.connections[client_id]
        success = await connection.send_message(message)

        if success:
            self.stats["total_messages"] += 1
            self._add_to_history(message)
        else:
            self.stats["total_errors"] += 1

        return success

    async def broadcast_to_room(
        self, room: str, message: Dict[str, Any], exclude_client: Optional[str] = None
    ) -> int:
        """Broadcast message to all clients in a room"""
        if room not in self.rooms:
            return 0

        sent_count = 0
        disconnected_clients = []

        for client_id in self.rooms[room].copy():
            if exclude_client and client_id == exclude_client:
                continue

            success = await self.send_to_client(client_id, message)
            if success:
                sent_count += 1
            else:
                disconnected_clients.append(client_id)

        # Clean up disconnected clients
        for client_id in disconnected_clients:
            await self.disconnect(client_id, "send_failed")

        return sent_count

    async def broadcast_to_subscribers(
        self, subscription: SubscriptionType, message: Dict[str, Any]
    ) -> int:
        """Broadcast message to all subscribers of a specific type"""
        sent_count = 0
        disconnected_clients = []

        for client_id in self.subscriptions[subscription].copy():
            if client_id in self.connections:
                connection = self.connections[client_id]
                if connection.has_subscription(subscription):
                    success = await self.send_to_client(client_id, message)
                    if success:
                        sent_count += 1
                    else:
                        disconnected_clients.append(client_id)

        # Clean up disconnected clients
        for client_id in disconnected_clients:
            await self.disconnect(client_id, "send_failed")

        return sent_count

    async def broadcast_to_all(self, message: Dict[str, Any]) -> int:
        """Broadcast message to all connected clients"""
        sent_count = 0
        disconnected_clients = []

        for client_id in list(self.connections.keys()):
            success = await self.send_to_client(client_id, message)
            if success:
                sent_count += 1
            else:
                disconnected_clients.append(client_id)

        # Clean up disconnected clients
        for client_id in disconnected_clients:
            await self.disconnect(client_id, "send_failed")

        return sent_count

    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        active_connections = len([c for c in self.connections.values() if c.is_active])

        return {
            "active_connections": active_connections,
            "total_connections": len(self.connections),
            "rooms": {room: len(clients) for room, clients in self.rooms.items()},
            "subscriptions": {
                sub.value: len(clients) for sub, clients in self.subscriptions.items()
            },
            "stats": {
                **self.stats,
                "uptime_seconds": (
                    datetime.now() - self.stats["start_time"]
                ).total_seconds(),
            },
        }

    def get_client_info(self, client_id: str) -> Optional[Dict[str, Any]]:
        """Get information about specific client"""
        if client_id not in self.connections:
            return None

        return self.connections[client_id].get_connection_info()

    def get_all_clients_info(self) -> List[Dict[str, Any]]:
        """Get information about all clients"""
        return [conn.get_connection_info() for conn in self.connections.values()]

    async def _send_subscription_data(
        self, client_id: str, subscription: SubscriptionType
    ):
        """Send latest data for a subscription"""
        try:
            current_time = datetime.now()

            if subscription == SubscriptionType.TRAFFIC:
                data = {
                    "type": MessageType.DATA_UPDATE,
                    "subscription": subscription.value,
                    "data": {
                        "avg_congestion": 3.2,
                        "avg_speed": 42.5,
                        "total_vehicles": 1247,
                        "status": "smooth",
                    },
                    "timestamp": current_time.isoformat(),
                }

            elif subscription == SubscriptionType.AIR_QUALITY:
                data = {
                    "type": MessageType.DATA_UPDATE,
                    "subscription": subscription.value,
                    "data": {
                        "avg_aqi": 45,
                        "avg_pm25": 12.3,
                        "status": "good",
                        "health_advisory": "Air quality is satisfactory",
                    },
                    "timestamp": current_time.isoformat(),
                }

            elif subscription == SubscriptionType.WEATHER:
                data = {
                    "type": MessageType.DATA_UPDATE,
                    "subscription": subscription.value,
                    "data": {
                        "temperature": 22,
                        "condition": "Partly Cloudy",
                        "humidity": 65,
                        "wind_speed": 5.2,
                    },
                    "timestamp": current_time.isoformat(),
                }

            elif subscription == SubscriptionType.SYSTEM:
                data = {
                    "type": MessageType.SYSTEM_STATUS,
                    "subscription": subscription.value,
                    "data": {
                        "active_sensors": 24,
                        "system_health": "operational",
                        "last_update": current_time.isoformat(),
                    },
                    "timestamp": current_time.isoformat(),
                }

            else:
                return

            await self.send_to_client(client_id, data)

        except Exception as e:
            logger.error(f"Error sending subscription data: {e}")

    def _add_to_history(self, message: Dict[str, Any]):
        """Add message to history"""
        self.message_history.append(
            {"timestamp": datetime.now().isoformat(), "message": message}
        )

        # Limit history size
        if len(self.message_history) > self.max_history_size:
            self.message_history.pop(0)

    async def _connection_health_monitor(self):
        """Monitor connection health and send ping requests"""
        while True:
            try:
                current_time = datetime.now()
                stale_connections = []

                for client_id, connection in self.connections.items():
                    # Check for stale connections (no ping for 2 minutes)
                    if (current_time - connection.last_ping).total_seconds() > 120:
                        stale_connections.append(client_id)

                    # Send periodic ping to active connections
                    elif (current_time - connection.last_ping).total_seconds() > 30:
                        await self.send_to_client(
                            client_id,
                            {
                                "type": MessageType.PING,
                                "timestamp": current_time.isoformat(),
                            },
                        )

                # Disconnect stale connections
                for client_id in stale_connections:
                    await self.disconnect(client_id, "stale_connection")

                await asyncio.sleep(30)  # Check every 30 seconds

            except Exception as e:
                logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(60)

    async def _cleanup_inactive_connections(self):
        """Clean up inactive connections"""
        while True:
            try:
                inactive_clients = []

                for client_id, connection in self.connections.items():
                    if not connection.is_active or connection.error_count > 10:
                        inactive_clients.append(client_id)

                for client_id in inactive_clients:
                    await self.disconnect(client_id, "inactive")

                await asyncio.sleep(300)  # Check every 5 minutes

            except Exception as e:
                logger.error(f"Cleanup error: {e}")
                await asyncio.sleep(600)


# Global WebSocket manager instance
websocket_manager = WebSocketManager()


# Helper functions for external use
async def broadcast_traffic_update(data: Dict[str, Any]):
    """Broadcast traffic update to subscribers"""
    message = {
        "type": MessageType.LIVE_UPDATE,
        "data_type": "traffic",
        "data": data,
        "timestamp": datetime.now().isoformat(),
    }

    sent_count = await websocket_manager.broadcast_to_subscribers(
        SubscriptionType.TRAFFIC, message
    )
    logger.debug(f"Traffic update sent to {sent_count} clients")


async def broadcast_air_quality_update(data: Dict[str, Any]):
    """Broadcast air quality update to subscribers"""
    message = {
        "type": MessageType.LIVE_UPDATE,
        "data_type": "air_quality",
        "data": data,
        "timestamp": datetime.now().isoformat(),
    }

    sent_count = await websocket_manager.broadcast_to_subscribers(
        SubscriptionType.AIR_QUALITY, message
    )
    logger.debug(f"Air quality update sent to {sent_count} clients")


async def broadcast_anomaly_alert(anomaly_data: Dict[str, Any]):
    """Broadcast anomaly alert to all subscribers"""
    message = {
        "type": MessageType.ANOMALY_ALERT,
        "data": anomaly_data,
        "timestamp": datetime.now().isoformat(),
        "severity": anomaly_data.get("severity", "medium"),
    }

    # Send to anomaly subscribers and ALL subscribers
    sent_count1 = await websocket_manager.broadcast_to_subscribers(
        SubscriptionType.ANOMALIES, message
    )
    sent_count2 = await websocket_manager.broadcast_to_subscribers(
        SubscriptionType.ALL, message
    )

    logger.info(f"Anomaly alert sent to {sent_count1 + sent_count2} clients")


async def broadcast_system_status(status_data: Dict[str, Any]):
    """Broadcast system status update"""
    message = {
        "type": MessageType.SYSTEM_STATUS,
        "data": status_data,
        "timestamp": datetime.now().isoformat(),
    }

    sent_count = await websocket_manager.broadcast_to_subscribers(
        SubscriptionType.SYSTEM, message
    )
    logger.debug(f"System status sent to {sent_count} clients")


def get_websocket_manager() -> WebSocketManager:
    """Get the global WebSocket manager instance"""
    return websocket_manager
