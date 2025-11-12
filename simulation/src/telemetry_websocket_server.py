"""
WebSocket Server for Real-time Telemetry Streaming
Integrates with PX4 SITL and provides live updates to frontend

This module provides:
- WebSocket server for real-time telemetry
- Integration with PX4 SITL manager
- Live mission updates
- Camera feed simulation
"""

import asyncio
import json
import logging
import websockets
from typing import Set, Dict, Any
from datetime import datetime
import sys
import os

# Add the parent directory to the path to import px4_sitl_integration
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from px4_sitl_integration import px4_manager, TelemetryData

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TelemetryWebSocketServer:
    """
    WebSocket server for real-time telemetry streaming
    """
    
    def __init__(self, host: str = "localhost", port: int = 8765):
        self.host = host
        self.port = port
        self.clients: Set[websockets.WebSocketServerProtocol] = set()
        self.is_running = False
        
        # Mission state
        self.current_mission_id = None
        self.mission_start_time = None
        
    async def start_server(self):
        """Start the WebSocket server"""
        try:
            logger.info(f"Starting WebSocket server on {self.host}:{self.port}")
            
            # Start PX4 SITL integration
            await px4_manager.connect()
            
            # Add telemetry callback
            px4_manager.add_telemetry_callback(self._on_telemetry_update)
            
            # Start WebSocket server
            async with websockets.serve(self._handle_client, self.host, self.port):
                self.is_running = True
                logger.info("✅ WebSocket server started successfully")
                
                # Keep server running
                await asyncio.Future()  # Run forever
                
        except Exception as e:
            logger.error(f"❌ Failed to start WebSocket server: {e}")
            self.is_running = False
    
    async def stop_server(self):
        """Stop the WebSocket server"""
        self.is_running = False
        await px4_manager.disconnect()
        logger.info("WebSocket server stopped")
    
    async def _handle_client(self, websocket, path):
        """Handle new WebSocket client connection"""
        client_id = f"{websocket.remote_address[0]}:{websocket.remote_address[1]}"
        logger.info(f"New WebSocket client connected: {client_id}")
        
        # Add client to set
        self.clients.add(websocket)
        await px4_manager.add_websocket_client(websocket)
        
        try:
            # Send initial telemetry data
            initial_telemetry = px4_manager.get_telemetry()
            if initial_telemetry:
                await self._send_telemetry_update(websocket, initial_telemetry)
            
            # Send mission status
            mission_progress = px4_manager.get_mission_progress()
            await self._send_mission_update(websocket, mission_progress)
            
            # Keep connection alive and handle messages
            async for message in websocket:
                await self._handle_message(websocket, message)
                
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"WebSocket client disconnected: {client_id}")
        except Exception as e:
            logger.error(f"Error handling client {client_id}: {e}")
        finally:
            # Clean up
            self.clients.discard(websocket)
            await px4_manager.remove_websocket_client(websocket)
    
    async def _handle_message(self, websocket, message: str):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(message)
            message_type = data.get("type")
            
            if message_type == "start_mission":
                await self._handle_start_mission(websocket, data)
            elif message_type == "pause_mission":
                await self._handle_pause_mission(websocket, data)
            elif message_type == "resume_mission":
                await self._handle_resume_mission(websocket, data)
            elif message_type == "abort_mission":
                await self._handle_abort_mission(websocket, data)
            elif message_type == "get_telemetry":
                await self._handle_get_telemetry(websocket, data)
            elif message_type == "get_mission_status":
                await self._handle_get_mission_status(websocket, data)
            else:
                logger.warning(f"Unknown message type: {message_type}")
                
        except json.JSONDecodeError:
            logger.error("Invalid JSON message received")
        except Exception as e:
            logger.error(f"Error handling message: {e}")
    
    async def _handle_start_mission(self, websocket, data: Dict[str, Any]):
        """Handle start mission request"""
        try:
            waypoints = data.get("waypoints", [])
            if not waypoints:
                await self._send_error(websocket, "No waypoints provided")
                return
            
            # Load mission
            success = await px4_manager.load_mission(waypoints)
            if not success:
                await self._send_error(websocket, "Failed to load mission")
                return
            
            # Start mission
            success = await px4_manager.start_mission()
            if success:
                self.current_mission_id = data.get("mission_id", "default")
                self.mission_start_time = datetime.now().isoformat()
                
                await self._send_success(websocket, "Mission started successfully")
                logger.info(f"Mission started: {self.current_mission_id}")
            else:
                await self._send_error(websocket, "Failed to start mission")
                
        except Exception as e:
            logger.error(f"Error starting mission: {e}")
            await self._send_error(websocket, f"Error starting mission: {str(e)}")
    
    async def _handle_pause_mission(self, websocket, data: Dict[str, Any]):
        """Handle pause mission request"""
        try:
            await px4_manager.pause_mission()
            await self._send_success(websocket, "Mission paused")
            logger.info("Mission paused")
        except Exception as e:
            logger.error(f"Error pausing mission: {e}")
            await self._send_error(websocket, f"Error pausing mission: {str(e)}")
    
    async def _handle_resume_mission(self, websocket, data: Dict[str, Any]):
        """Handle resume mission request"""
        try:
            await px4_manager.resume_mission()
            await self._send_success(websocket, "Mission resumed")
            logger.info("Mission resumed")
        except Exception as e:
            logger.error(f"Error resuming mission: {e}")
            await self._send_error(websocket, f"Error resuming mission: {str(e)}")
    
    async def _handle_abort_mission(self, websocket, data: Dict[str, Any]):
        """Handle abort mission request"""
        try:
            await px4_manager.abort_mission()
            await self._send_success(websocket, "Mission aborted")
            logger.info("Mission aborted")
        except Exception as e:
            logger.error(f"Error aborting mission: {e}")
            await self._send_error(websocket, f"Error aborting mission: {str(e)}")
    
    async def _handle_get_telemetry(self, websocket, data: Dict[str, Any]):
        """Handle get telemetry request"""
        try:
            telemetry = px4_manager.get_telemetry()
            if telemetry:
                await self._send_telemetry_update(websocket, telemetry)
            else:
                await self._send_error(websocket, "No telemetry data available")
        except Exception as e:
            logger.error(f"Error getting telemetry: {e}")
            await self._send_error(websocket, f"Error getting telemetry: {str(e)}")
    
    async def _handle_get_mission_status(self, websocket, data: Dict[str, Any]):
        """Handle get mission status request"""
        try:
            mission_progress = px4_manager.get_mission_progress()
            await self._send_mission_update(websocket, mission_progress)
        except Exception as e:
            logger.error(f"Error getting mission status: {e}")
            await self._send_error(websocket, f"Error getting mission status: {str(e)}")
    
    def _on_telemetry_update(self, telemetry: TelemetryData):
        """Handle telemetry updates from PX4 SITL"""
        # This will be called by the PX4 manager
        # The actual broadcasting is handled by the PX4 manager
        pass
    
    async def _send_telemetry_update(self, websocket, telemetry: TelemetryData):
        """Send telemetry update to a specific client"""
        try:
            message = {
                "type": "telemetry",
                "data": {
                    "latitude": telemetry.latitude,
                    "longitude": telemetry.longitude,
                    "altitude": telemetry.altitude,
                    "heading": telemetry.heading,
                    "speed": telemetry.speed,
                    "battery": telemetry.battery,
                    "status": telemetry.status,
                    "timestamp": telemetry.timestamp,
                    "roll": telemetry.roll,
                    "pitch": telemetry.pitch,
                    "yaw": telemetry.yaw,
                    "vertical_speed": telemetry.vertical_speed,
                    "ground_speed": telemetry.ground_speed,
                    "air_speed": telemetry.air_speed
                }
            }
            
            await websocket.send(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending telemetry update: {e}")
    
    async def _send_mission_update(self, websocket, mission_progress: Dict[str, Any]):
        """Send mission update to a specific client"""
        try:
            message = {
                "type": "mission_update",
                "data": {
                    "mission_id": self.current_mission_id,
                    "start_time": self.mission_start_time,
                    "progress": mission_progress.get("progress", 0),
                    "current_waypoint": mission_progress.get("current_waypoint", 0),
                    "total_waypoints": mission_progress.get("total_waypoints", 0),
                    "status": mission_progress.get("status", "Unknown"),
                    "is_active": mission_progress.get("is_active", False)
                }
            }
            
            await websocket.send(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending mission update: {e}")
    
    async def _send_success(self, websocket, message: str):
        """Send success message to client"""
        try:
            response = {
                "type": "success",
                "message": message,
                "timestamp": datetime.now().isoformat()
            }
            await websocket.send(json.dumps(response))
        except Exception as e:
            logger.error(f"Error sending success message: {e}")
    
    async def _send_error(self, websocket, message: str):
        """Send error message to client"""
        try:
            response = {
                "type": "error",
                "message": message,
                "timestamp": datetime.now().isoformat()
            }
            await websocket.send(json.dumps(response))
        except Exception as e:
            logger.error(f"Error sending error message: {e}")
    
    async def broadcast_to_all(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        if not self.clients:
            return
        
        message_str = json.dumps(message)
        disconnected_clients = set()
        
        for client in self.clients:
            try:
                await client.send(message_str)
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.add(client)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                disconnected_clients.add(client)
        
        # Remove disconnected clients
        self.clients -= disconnected_clients

# Global WebSocket server instance
telemetry_server = TelemetryWebSocketServer()

async def start_telemetry_server():
    """Start the telemetry WebSocket server"""
    await telemetry_server.start_server()

async def stop_telemetry_server():
    """Stop the telemetry WebSocket server"""
    await telemetry_server.stop_server()

if __name__ == "__main__":
    # Run the server
    try:
        asyncio.run(start_telemetry_server())
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
