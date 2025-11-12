"""
PX4 SITL Integration for Smart Delivery Drone
Real-time simulation using PX4 Software-in-the-Loop

This module provides:
- PX4 SITL connection and control
- Real-time telemetry streaming
- Mission execution and monitoring
- WebSocket integration for live updates
"""

import asyncio
import json
import time
import websockets
import logging
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from dronekit import connect, VehicleMode, LocationGlobalRelative
from pymavlink import mavutil

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class TelemetryData:
    """Real-time telemetry data from PX4 SITL"""
    latitude: float
    longitude: float
    altitude: float
    heading: float
    speed: float
    battery: float
    status: str
    timestamp: float
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0
    vertical_speed: float = 0.0
    ground_speed: float = 0.0
    air_speed: float = 0.0

@dataclass
class MissionWaypoint:
    """Mission waypoint for PX4"""
    lat: float
    lon: float
    alt: float
    speed: float = 10.0  # m/s

class PX4SITLManager:
    """
    PX4 SITL Manager for drone simulation
    Handles connection, mission execution, and telemetry streaming
    """
    
    def __init__(self, connection_string: str = "tcp:127.0.0.1:5760"):
        self.connection_string = connection_string
        self.vehicle = None
        self.is_connected = False
        self.is_mission_active = False
        self.current_mission = []
        self.telemetry_callbacks: List[Callable] = []
        self.websocket_clients = set()
        
        # Mission state
        self.current_waypoint_index = 0
        self.mission_start_time = None
        self.estimated_completion_time = None
        
    async def connect(self) -> bool:
        """Connect to PX4 SITL"""
        try:
            logger.info(f"Connecting to PX4 SITL at {self.connection_string}")
            self.vehicle = connect(self.connection_string, wait_ready=True, timeout=60)
            self.is_connected = True
            
            # Set up telemetry callbacks
            self.vehicle.add_attribute_listener('location', self._on_location_update)
            self.vehicle.add_attribute_listener('attitude', self._on_attitude_update)
            self.vehicle.add_attribute_listener('battery', self._on_battery_update)
            self.vehicle.add_attribute_listener('groundspeed', self._on_speed_update)
            
            logger.info("✅ Connected to PX4 SITL successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to connect to PX4 SITL: {e}")
            self.is_connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from PX4 SITL"""
        if self.vehicle and self.is_connected:
            self.vehicle.close()
            self.is_connected = False
            logger.info("Disconnected from PX4 SITL")
    
    def _on_location_update(self, vehicle, name, location):
        """Handle location updates from PX4"""
        if not self.is_connected:
            return
            
        telemetry = TelemetryData(
            latitude=location.global_relative_frame.lat,
            longitude=location.global_relative_frame.lon,
            altitude=location.global_relative_frame.alt,
            heading=vehicle.heading,
            speed=vehicle.groundspeed,
            battery=self.vehicle.battery.level if hasattr(self.vehicle, 'battery') else 100.0,
            status=self._get_mission_status(),
            timestamp=time.time(),
            roll=vehicle.attitude.roll,
            pitch=vehicle.attitude.pitch,
            yaw=vehicle.attitude.yaw,
            vertical_speed=vehicle.velocity[2] if hasattr(vehicle, 'velocity') else 0.0,
            ground_speed=vehicle.groundspeed,
            air_speed=vehicle.airspeed if hasattr(vehicle, 'airspeed') else vehicle.groundspeed
        )
        
        # Notify callbacks
        for callback in self.telemetry_callbacks:
            try:
                callback(telemetry)
            except Exception as e:
                logger.error(f"Error in telemetry callback: {e}")
        
        # Broadcast to WebSocket clients
        asyncio.create_task(self._broadcast_telemetry(telemetry))
    
    def _on_attitude_update(self, vehicle, name, attitude):
        """Handle attitude updates from PX4"""
        # Attitude is already handled in location update
        pass
    
    def _on_battery_update(self, vehicle, name, battery):
        """Handle battery updates from PX4"""
        # Battery is already handled in location update
        pass
    
    def _on_speed_update(self, vehicle, name, speed):
        """Handle speed updates from PX4"""
        # Speed is already handled in location update
        pass
    
    def _get_mission_status(self) -> str:
        """Get current mission status"""
        if not self.is_mission_active:
            return "Idle"
        elif self.current_waypoint_index >= len(self.current_mission):
            return "Mission Complete"
        else:
            return f"Flying to Waypoint {self.current_waypoint_index + 1}/{len(self.current_mission)}"
    
    async def _broadcast_telemetry(self, telemetry: TelemetryData):
        """Broadcast telemetry to all WebSocket clients"""
        if not self.websocket_clients:
            return
            
        message = json.dumps({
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
        })
        
        # Send to all connected clients
        disconnected_clients = set()
        for client in self.websocket_clients:
            try:
                await client.send(message)
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.add(client)
            except Exception as e:
                logger.error(f"Error sending telemetry to client: {e}")
                disconnected_clients.add(client)
        
        # Remove disconnected clients
        self.websocket_clients -= disconnected_clients
    
    def add_telemetry_callback(self, callback: Callable[[TelemetryData], None]):
        """Add a telemetry callback function"""
        self.telemetry_callbacks.append(callback)
    
    def remove_telemetry_callback(self, callback: Callable[[TelemetryData], None]):
        """Remove a telemetry callback function"""
        if callback in self.telemetry_callbacks:
            self.telemetry_callbacks.remove(callback)
    
    async def add_websocket_client(self, websocket):
        """Add a WebSocket client for real-time updates"""
        self.websocket_clients.add(websocket)
        logger.info(f"WebSocket client connected. Total clients: {len(self.websocket_clients)}")
    
    async def remove_websocket_client(self, websocket):
        """Remove a WebSocket client"""
        self.websocket_clients.discard(websocket)
        logger.info(f"WebSocket client disconnected. Total clients: {len(self.websocket_clients)}")
    
    async def load_mission(self, waypoints: List[Dict]) -> bool:
        """Load a mission with waypoints"""
        try:
            if not self.is_connected:
                logger.error("Not connected to PX4 SITL")
                return False
            
            # Convert waypoints to MissionWaypoint objects
            self.current_mission = []
            for wp_data in waypoints:
                waypoint = MissionWaypoint(
                    lat=wp_data['latitude'],
                    lon=wp_data['longitude'],
                    alt=wp_data.get('altitude', 50.0),
                    speed=wp_data.get('speed', 10.0)
                )
                self.current_mission.append(waypoint)
            
            logger.info(f"Loaded mission with {len(self.current_mission)} waypoints")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load mission: {e}")
            return False
    
    async def start_mission(self) -> bool:
        """Start the loaded mission"""
        try:
            if not self.is_connected:
                logger.error("Not connected to PX4 SITL")
                return False
            
            if not self.current_mission:
                logger.error("No mission loaded")
                return False
            
            # Set vehicle to GUIDED mode
            self.vehicle.mode = VehicleMode("GUIDED")
            await asyncio.sleep(1)  # Wait for mode change
            
            # Arm the vehicle
            self.vehicle.armed = True
            await asyncio.sleep(2)  # Wait for arming
            
            if not self.vehicle.armed:
                logger.error("Failed to arm vehicle")
                return False
            
            # Take off to first waypoint altitude
            first_waypoint = self.current_mission[0]
            logger.info(f"Taking off to {first_waypoint.alt}m")
            
            self.vehicle.simple_takeoff(first_waypoint.alt)
            
            # Wait for takeoff
            while self.vehicle.location.global_relative_frame.alt < first_waypoint.alt * 0.95:
                await asyncio.sleep(1)
            
            # Start mission execution
            self.is_mission_active = True
            self.current_waypoint_index = 0
            self.mission_start_time = time.time()
            
            # Start mission execution loop
            asyncio.create_task(self._execute_mission())
            
            logger.info("✅ Mission started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start mission: {e}")
            return False
    
    async def _execute_mission(self):
        """Execute the loaded mission"""
        try:
            while self.is_mission_active and self.current_waypoint_index < len(self.current_mission):
                waypoint = self.current_mission[self.current_waypoint_index]
                
                logger.info(f"Flying to waypoint {self.current_waypoint_index + 1}: {waypoint.lat}, {waypoint.lon}")
                
                # Create location object
                target_location = LocationGlobalRelative(
                    waypoint.lat,
                    waypoint.lon,
                    waypoint.alt
                )
                
                # Send command to fly to waypoint
                self.vehicle.simple_goto(target_location, groundspeed=waypoint.speed)
                
                # Wait until we reach the waypoint
                while self.is_mission_active:
                    current_location = self.vehicle.location.global_relative_frame
                    distance = self._calculate_distance(
                        current_location.lat, current_location.lon,
                        waypoint.lat, waypoint.lon
                    )
                    
                    if distance < 5.0:  # 5 meter tolerance
                        logger.info(f"Reached waypoint {self.current_waypoint_index + 1}")
                        break
                    
                    await asyncio.sleep(1)
                
                self.current_waypoint_index += 1
            
            # Mission complete
            if self.is_mission_active:
                logger.info("🎉 Mission completed successfully!")
                self.is_mission_active = False
                
                # Land the vehicle
                self.vehicle.mode = VehicleMode("LAND")
                
        except Exception as e:
            logger.error(f"Error executing mission: {e}")
            self.is_mission_active = False
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in meters"""
        from math import radians, cos, sin, asin, sqrt
        
        # Haversine formula
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371000  # Earth radius in meters
        return c * r
    
    async def pause_mission(self):
        """Pause the current mission"""
        if self.is_mission_active:
            self.is_mission_active = False
            self.vehicle.mode = VehicleMode("HOLD")
            logger.info("Mission paused")
    
    async def resume_mission(self):
        """Resume the paused mission"""
        if not self.is_mission_active and self.current_mission:
            self.is_mission_active = True
            self.vehicle.mode = VehicleMode("GUIDED")
            asyncio.create_task(self._execute_mission())
            logger.info("Mission resumed")
    
    async def abort_mission(self):
        """Abort the current mission"""
        self.is_mission_active = False
        self.vehicle.mode = VehicleMode("RTL")  # Return to launch
        logger.info("Mission aborted - returning to launch")
    
    def get_mission_progress(self) -> Dict:
        """Get current mission progress"""
        if not self.current_mission:
            return {"progress": 0, "status": "No mission loaded"}
        
        progress = (self.current_waypoint_index / len(self.current_mission)) * 100
        
        return {
            "progress": progress,
            "current_waypoint": self.current_waypoint_index + 1,
            "total_waypoints": len(self.current_mission),
            "status": self._get_mission_status(),
            "is_active": self.is_mission_active
        }
    
    def get_telemetry(self) -> Optional[TelemetryData]:
        """Get current telemetry data"""
        if not self.is_connected or not self.vehicle:
            return None
        
        try:
            location = self.vehicle.location.global_relative_frame
            attitude = self.vehicle.attitude
            
            return TelemetryData(
                latitude=location.lat,
                longitude=location.lon,
                altitude=location.alt,
                heading=self.vehicle.heading,
                speed=self.vehicle.groundspeed,
                battery=self.vehicle.battery.level if hasattr(self.vehicle, 'battery') else 100.0,
                status=self._get_mission_status(),
                timestamp=time.time(),
                roll=attitude.roll,
                pitch=attitude.pitch,
                yaw=attitude.yaw,
                vertical_speed=self.vehicle.velocity[2] if hasattr(self.vehicle, 'velocity') else 0.0,
                ground_speed=self.vehicle.groundspeed,
                air_speed=self.vehicle.airspeed if hasattr(self.vehicle, 'airspeed') else self.vehicle.groundspeed
            )
        except Exception as e:
            logger.error(f"Error getting telemetry: {e}")
            return None

# Global PX4 SITL manager instance
px4_manager = PX4SITLManager()

async def start_px4_sitl():
    """Start PX4 SITL integration"""
    success = await px4_manager.connect()
    if success:
        logger.info("🚁 PX4 SITL integration started successfully")
    else:
        logger.warning("⚠️  PX4 SITL integration failed - using simulation mode")
    return success

async def stop_px4_sitl():
    """Stop PX4 SITL integration"""
    await px4_manager.disconnect()
    logger.info("PX4 SITL integration stopped")

# Export the manager for use in other modules
__all__ = ['PX4SITLManager', 'px4_manager', 'start_px4_sitl', 'stop_px4_sitl', 'TelemetryData', 'MissionWaypoint']
