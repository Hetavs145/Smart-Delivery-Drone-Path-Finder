#!/usr/bin/env python3
"""
Smart Delivery Drone Path Finder - Autonomous Flight Controller
Simulates realistic drone flight dynamics with MAVLink compatibility
"""

import asyncio
import time
import math
import random
import json
from typing import List, Dict, Optional, Tuple, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging

import numpy as np
from dronekit import Vehicle, connect, VehicleMode, LocationGlobal, LocationGlobalRelative
from pymavlink import mavutil
import requests
import websockets
from loguru import logger

# Configure logging
logger.add("logs/simulation_{time}.log", rotation="1 day", retention="7 days")


class FlightMode(Enum):
    """Drone flight modes"""
    IDLE = "IDLE"
    TAKEOFF = "TAKEOFF"
    MISSION = "MISSION"
    HOVER = "HOVER"
    RETURN_TO_LAUNCH = "RTL"
    LANDING = "LANDING"
    EMERGENCY = "EMERGENCY"


class DroneStatus(Enum):
    """Drone status states"""
    IDLE = "Idle"
    FLYING = "Flying"
    HOVERING = "Hovering"
    RETURNING = "Returning"
    LANDING = "Landing"
    ERROR = "Error"


@dataclass
class Waypoint:
    """Represents a waypoint in the mission"""
    latitude: float
    longitude: float
    altitude: float
    speed: float = 10.0  # m/s
    loiter_time: float = 0.0  # seconds
    radius: float = 5.0  # meters
    
    def to_location_global(self) -> LocationGlobal:
        """Convert to DroneKit LocationGlobal"""
        return LocationGlobal(self.latitude, self.longitude, self.altitude)


@dataclass
class TelemetryData:
    """Real-time telemetry data"""
    latitude: float
    longitude: float
    altitude: float
    speed: float
    heading: float
    vertical_speed: float
    battery_percentage: int
    status: str
    flight_time: float
    distance_traveled: float
    waypoint_index: int
    timestamp: float
    sequence: int = 0
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API transmission"""
        return {
            "lat": self.latitude,
            "lon": self.longitude,
            "altitude": self.altitude,
            "speed": self.speed,
            "heading": self.heading,
            "vertical_speed": self.vertical_speed,
            "battery": self.battery_percentage,
            "status": self.status,
            "flight_time": self.flight_time,
            "distance_traveled": self.distance_traveled,
            "waypoint_index": self.waypoint_index,
            "timestamp": int(self.timestamp * 1000),  # Convert to milliseconds
            "sequence": self.sequence
        }


@dataclass
class DroneDynamics:
    """Drone physical dynamics parameters"""
    max_speed: float = 15.0  # m/s
    min_speed: float = 5.0   # m/s
    cruise_speed: float = 10.0  # m/s
    max_altitude: float = 120.0  # meters
    min_altitude: float = 10.0   # meters
    battery_capacity: float = 100.0  # percentage
    battery_drain_rate: float = 0.1  # % per meter
    wind_resistance: float = 0.05  # factor
    drift_factor: float = 0.02  # random drift factor
    altitude_variation: float = 5.0  # meters


class AutonomousFlightController:
    """Main flight controller for autonomous drone simulation"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.dynamics = DroneDynamics()
        
        # Connection parameters
        self.connection_string = config.get('connection_string', 'tcp:127.0.0.1:5760')
        self.backend_url = config.get('backend_url', 'http://localhost:8080')
        self.websocket_url = config.get('websocket_url', 'ws://localhost:8080/ws/telemetry')
        
        # Vehicle and mission state
        self.vehicle: Optional[Vehicle] = None
        self.mission_waypoints: List[Waypoint] = []
        self.current_waypoint_index: int = 0
        self.current_mode: FlightMode = FlightMode.IDLE
        self.current_status: DroneStatus = DroneStatus.IDLE
        
        # Position and telemetry
        self.current_position: Optional[LocationGlobal] = None
        self.home_position: Optional[LocationGlobal] = None
        self.telemetry: Optional[TelemetryData] = None
        
        # Flight tracking
        self.flight_start_time: float = 0.0
        self.total_distance: float = 0.0
        self.last_position: Optional[LocationGlobal] = None
        
        # Control parameters
        self.target_speed: float = self.dynamics.cruise_speed
        self.target_altitude: float = 50.0
        self.is_armed: bool = False
        self.is_flying: bool = False
        
        # Communication
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None
        self.telemetry_callbacks: List[Callable[[TelemetryData], None]] = []
        
        # Simulation parameters
        self.update_rate: float = 1.0  # Hz
        self.simulation_speed: float = 1.0  # time multiplier
        
        logger.info("Flight controller initialized")
    
    async def connect_to_vehicle(self) -> bool:
        """Connect to SITL or real vehicle"""
        try:
            logger.info(f"Connecting to vehicle at {self.connection_string}")
            self.vehicle = connect(self.connection_string, wait_ready=True, timeout=30)
            
            # Set up vehicle callbacks
            self.vehicle.add_attribute_listener('location', self._on_location_change)
            self.vehicle.add_attribute_listener('battery', self._on_battery_change)
            self.vehicle.add_attribute_listener('attitude', self._on_attitude_change)
            
            # Get initial position
            self.current_position = self.vehicle.location.global_frame
            self.home_position = self.vehicle.location.global_frame
            
            logger.info("Successfully connected to vehicle")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to vehicle: {e}")
            return False
    
    async def connect_to_backend(self) -> bool:
        """Connect to backend API and WebSocket"""
        try:
            # Test backend connection
            response = requests.get(f"{self.backend_url}/health", timeout=5)
            if response.status_code == 200:
                logger.info("Backend API connection successful")
            else:
                logger.warning("Backend API connection failed")
                return False
            
            # Connect to WebSocket for telemetry streaming
            try:
                self.websocket = await websockets.connect(self.websocket_url)
                logger.info("WebSocket connection established")
            except Exception as e:
                logger.warning(f"WebSocket connection failed: {e}")
                # Continue without WebSocket
            
            return True
            
        except Exception as e:
            logger.error(f"Backend connection failed: {e}")
            return False
    
    def _on_location_change(self, vehicle, name, location):
        """Handle location updates from vehicle"""
        if location.global_frame:
            self.current_position = location.global_frame
            self._update_distance_traveled()
    
    def _on_battery_change(self, vehicle, name, battery):
        """Handle battery updates from vehicle"""
        if hasattr(battery, 'level'):
            # Update battery in telemetry
            if self.telemetry:
                self.telemetry.battery_percentage = int(battery.level * 100)
    
    def _on_attitude_change(self, vehicle, name, attitude):
        """Handle attitude updates from vehicle"""
        # Update heading in telemetry
        if self.telemetry:
            self.telemetry.heading = math.degrees(attitude.yaw) % 360
    
    def _update_distance_traveled(self):
        """Update total distance traveled"""
        if self.last_position and self.current_position:
            distance = self._calculate_distance(self.last_position, self.current_position)
            self.total_distance += distance
        self.last_position = self.current_position
    
    def _calculate_distance(self, pos1: LocationGlobal, pos2: LocationGlobal) -> float:
        """Calculate distance between two positions in meters"""
        lat1, lon1 = math.radians(pos1.lat), math.radians(pos1.lon)
        lat2, lon2 = math.radians(pos2.lat), math.radians(pos2.lon)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return 6371000 * c  # Earth radius in meters
    
    def _calculate_bearing(self, pos1: LocationGlobal, pos2: LocationGlobal) -> float:
        """Calculate bearing between two positions in degrees"""
        lat1, lon1 = math.radians(pos1.lat), math.radians(pos1.lon)
        lat2, lon2 = math.radians(pos2.lat), math.radians(pos2.lon)
        
        dlon = lon2 - lon1
        
        y = math.sin(dlon) * math.cos(lat2)
        x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
        
        bearing = math.degrees(math.atan2(y, x))
        return (bearing + 360) % 360
    
    def _apply_drone_dynamics(self, target_position: LocationGlobal) -> LocationGlobal:
        """Apply realistic drone dynamics to movement"""
        if not self.current_position:
            return target_position
        
        # Calculate distance and bearing to target
        distance = self._calculate_distance(self.current_position, target_position)
        bearing = self._calculate_bearing(self.current_position, target_position)
        
        # Apply speed constraints
        max_distance_per_update = self.target_speed / self.update_rate
        if distance > max_distance_per_update:
            # Move towards target at maximum speed
            move_distance = max_distance_per_update
        else:
            # We're close to target
            move_distance = distance
        
        # Calculate new position
        lat_offset = (move_distance * math.cos(math.radians(bearing))) / 111320  # Rough conversion
        lon_offset = (move_distance * math.sin(math.radians(bearing))) / (111320 * math.cos(math.radians(self.current_position.lat)))
        
        # Add random drift for realism
        drift_lat = random.uniform(-self.dynamics.drift_factor, self.dynamics.drift_factor)
        drift_lon = random.uniform(-self.dynamics.drift_factor, self.dynamics.drift_factor)
        
        # Add altitude variation
        altitude_variation = random.uniform(-self.dynamics.altitude_variation, self.dynamics.altitude_variation)
        
        new_lat = self.current_position.lat + lat_offset + drift_lat
        new_lon = self.current_position.lon + lon_offset + drift_lon
        new_alt = target_position.alt + altitude_variation
        
        # Ensure altitude stays within bounds
        new_alt = max(self.dynamics.min_altitude, min(self.dynamics.max_altitude, new_alt))
        
        return LocationGlobal(new_lat, new_lon, new_alt)
    
    def _update_battery(self, distance_traveled: float):
        """Update battery level based on distance traveled"""
        if not self.telemetry:
            return
        
        # Calculate battery drain
        battery_drain = distance_traveled * self.dynamics.battery_drain_rate
        
        # Apply wind resistance factor
        wind_factor = 1.0 + (self.target_speed / self.dynamics.max_speed) * self.dynamics.wind_resistance
        battery_drain *= wind_factor
        
        # Update battery
        new_battery = self.telemetry.battery_percentage - battery_drain
        self.telemetry.battery_percentage = max(0, min(100, new_battery))
        
        # Check for low battery
        if self.telemetry.battery_percentage < 20 and self.current_mode != FlightMode.RETURN_TO_LAUNCH:
            logger.warning("Low battery detected, initiating RTL")
            self.set_mode(FlightMode.RETURN_TO_LAUNCH)
    
    def _update_telemetry(self):
        """Update telemetry data"""
        if not self.current_position:
            return
        
        current_time = time.time()
        
        # Calculate flight time
        flight_time = current_time - self.flight_start_time if self.is_flying else 0.0
        
        # Calculate speed (distance since last update)
        speed = 0.0
        if self.last_position and self.current_position:
            distance = self._calculate_distance(self.last_position, self.current_position)
            speed = distance * self.update_rate  # m/s
        
        # Calculate vertical speed
        vertical_speed = 0.0
        if self.last_position and self.current_position:
            vertical_speed = (self.current_position.alt - self.last_position.alt) * self.update_rate
        
        # Update telemetry
        self.telemetry = TelemetryData(
            latitude=self.current_position.lat,
            longitude=self.current_position.lon,
            altitude=self.current_position.alt,
            speed=speed,
            heading=self.telemetry.heading if self.telemetry else 0.0,
            vertical_speed=vertical_speed,
            battery_percentage=self.telemetry.battery_percentage if self.telemetry else 100,
            status=self.current_status.value,
            flight_time=flight_time,
            distance_traveled=self.total_distance,
            waypoint_index=self.current_waypoint_index,
            timestamp=current_time,
            sequence=self.telemetry.sequence + 1 if self.telemetry else 0
        )
        
        # Update battery based on movement
        if self.last_position and self.current_position:
            distance = self._calculate_distance(self.last_position, self.current_position)
            self._update_battery(distance)
    
    async def _send_telemetry(self):
        """Send telemetry data to backend"""
        if not self.telemetry:
            return
        
        try:
            # Send via HTTP API
            response = requests.post(
                f"{self.backend_url}/telemetry",
                json=self.telemetry.to_dict(),
                timeout=5
            )
            
            if response.status_code != 200:
                logger.warning(f"Failed to send telemetry: {response.status_code}")
            
        except Exception as e:
            logger.error(f"Error sending telemetry: {e}")
        
        # Send via WebSocket if connected
        if self.websocket and not self.websocket.closed:
            try:
                message = {
                    "type": "telemetry",
                    **self.telemetry.to_dict()
                }
                await self.websocket.send(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending WebSocket telemetry: {e}")
        
        # Notify callbacks
        for callback in self.telemetry_callbacks:
            try:
                callback(self.telemetry)
            except Exception as e:
                logger.error(f"Error in telemetry callback: {e}")
    
    def set_mode(self, mode: FlightMode):
        """Set flight mode"""
        self.current_mode = mode
        
        if mode == FlightMode.IDLE:
            self.current_status = DroneStatus.IDLE
        elif mode == FlightMode.MISSION:
            self.current_status = DroneStatus.FLYING
        elif mode == FlightMode.HOVER:
            self.current_status = DroneStatus.HOVERING
        elif mode == FlightMode.RETURN_TO_LAUNCH:
            self.current_status = DroneStatus.RETURNING
        elif mode == FlightMode.LANDING:
            self.current_status = DroneStatus.LANDING
        elif mode == FlightMode.EMERGENCY:
            self.current_status = DroneStatus.ERROR
        
        logger.info(f"Flight mode changed to {mode.value}")
    
    async def upload_mission(self, waypoints: List[Waypoint]) -> bool:
        """Upload mission waypoints"""
        try:
            self.mission_waypoints = waypoints
            self.current_waypoint_index = 0
            
            logger.info(f"Mission uploaded with {len(waypoints)} waypoints")
            return True
            
        except Exception as e:
            logger.error(f"Failed to upload mission: {e}")
            return False
    
    async def start_mission(self) -> bool:
        """Start mission execution"""
        if not self.mission_waypoints:
            logger.error("No mission loaded")
            return False
        
        self.set_mode(FlightMode.MISSION)
        self.is_flying = True
        self.flight_start_time = time.time()
        self.total_distance = 0.0
        
        logger.info("Mission started")
        return True
    
    async def pause_mission(self):
        """Pause mission execution"""
        self.set_mode(FlightMode.HOVER)
        logger.info("Mission paused")
    
    async def resume_mission(self):
        """Resume mission execution"""
        self.set_mode(FlightMode.MISSION)
        logger.info("Mission resumed")
    
    async def return_to_launch(self):
        """Return to launch position"""
        if not self.home_position:
            logger.error("No home position set")
            return False
        
        self.set_mode(FlightMode.RETURN_TO_LAUNCH)
        logger.info("Returning to launch")
        return True
    
    async def land(self):
        """Land the drone"""
        self.set_mode(FlightMode.LANDING)
        self.is_flying = False
        logger.info("Landing initiated")
    
    async def emergency_stop(self):
        """Emergency stop"""
        self.set_mode(FlightMode.EMERGENCY)
        self.is_flying = False
        logger.error("EMERGENCY STOP ACTIVATED")
    
    async def _execute_mission_step(self):
        """Execute one step of the mission"""
        if not self.mission_waypoints or self.current_waypoint_index >= len(self.mission_waypoints):
            # Mission complete
            await self.land()
            return
        
        current_waypoint = self.mission_waypoints[self.current_waypoint_index]
        target_position = current_waypoint.to_location_global()
        
        # Apply dynamics to get realistic movement
        new_position = self._apply_drone_dynamics(target_position)
        
        # Move to new position
        if self.vehicle:
            self.vehicle.simple_goto(new_position, groundspeed=self.target_speed)
        
        # Check if we've reached the waypoint
        distance_to_waypoint = self._calculate_distance(self.current_position, target_position)
        if distance_to_waypoint < current_waypoint.radius:
            logger.info(f"Reached waypoint {self.current_waypoint_index + 1}")
            self.current_waypoint_index += 1
            
            # Loiter at waypoint if specified
            if current_waypoint.loiter_time > 0:
                await asyncio.sleep(current_waypoint.loiter_time)
    
    async def _execute_rtl_step(self):
        """Execute return to launch step"""
        if not self.home_position:
            return
        
        target_position = self.home_position
        new_position = self._apply_drone_dynamics(target_position)
        
        if self.vehicle:
            self.vehicle.simple_goto(new_position, groundspeed=self.target_speed)
        
        # Check if we've reached home
        distance_to_home = self._calculate_distance(self.current_position, target_position)
        if distance_to_home < 10.0:  # 10 meter radius
            logger.info("Reached home position")
            await self.land()
    
    async def _main_loop(self):
        """Main simulation loop"""
        logger.info("Starting main simulation loop")
        
        while True:
            try:
                # Update telemetry
                self._update_telemetry()
                
                # Send telemetry
                await self._send_telemetry()
                
                # Execute flight logic based on current mode
                if self.current_mode == FlightMode.MISSION:
                    await self._execute_mission_step()
                elif self.current_mode == FlightMode.RETURN_TO_LAUNCH:
                    await self._execute_rtl_step()
                
                # Sleep for update rate
                await asyncio.sleep(1.0 / self.update_rate)
                
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                await asyncio.sleep(1.0)
    
    async def start_simulation(self):
        """Start the simulation"""
        logger.info("Starting autonomous flight simulation")
        
        # Connect to vehicle
        if not await self.connect_to_vehicle():
            logger.error("Failed to connect to vehicle")
            return False
        
        # Connect to backend
        if not await self.connect_to_backend():
            logger.warning("Backend connection failed, continuing in simulation mode")
        
        # Start main loop
        await self._main_loop()
    
    def add_telemetry_callback(self, callback: Callable[[TelemetryData], None]):
        """Add telemetry callback"""
        self.telemetry_callbacks.append(callback)
    
    def get_status(self) -> Dict:
        """Get current status"""
        return {
            "mode": self.current_mode.value,
            "status": self.current_status.value,
            "is_armed": self.is_armed,
            "is_flying": self.is_flying,
            "current_waypoint": self.current_waypoint_index,
            "total_waypoints": len(self.mission_waypoints),
            "battery": self.telemetry.battery_percentage if self.telemetry else 0,
            "flight_time": self.telemetry.flight_time if self.telemetry else 0.0,
            "distance_traveled": self.total_distance
        }


if __name__ == "__main__":
    # Example usage
    config = {
        "connection_string": "tcp:127.0.0.1:5760",
        "backend_url": "http://localhost:8080",
        "websocket_url": "ws://localhost:8080/ws/telemetry"
    }
    
    controller = AutonomousFlightController(config)
    
    # Example mission
    waypoints = [
        Waypoint(19.0760, 72.8777, 50.0, 10.0),  # Mumbai
        Waypoint(19.0820, 72.8820, 60.0, 10.0),
        Waypoint(19.0880, 72.8860, 70.0, 10.0),
    ]
    
    async def run_simulation():
        await controller.upload_mission(waypoints)
        await controller.start_mission()
        await controller.start_simulation()
    
    # Run simulation
    asyncio.run(run_simulation())
