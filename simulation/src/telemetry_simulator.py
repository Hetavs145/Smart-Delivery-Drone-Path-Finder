#!/usr/bin/env python3
"""
Smart Delivery Drone Path Finder - Telemetry Simulator
Generates realistic telemetry data for simulation and testing
"""

import asyncio
import time
import math
import random
import json
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
import logging

import requests
import websockets
from loguru import logger


@dataclass
class SimulatedTelemetry:
    """Simulated telemetry data"""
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
    
    # Additional simulation data
    gps_accuracy: float = 1.0
    signal_strength: int = 100
    temperature: float = 25.0
    humidity: float = 60.0
    wind_speed: float = 0.0
    wind_direction: float = 0.0
    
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
            "timestamp": int(self.timestamp * 1000),
            "sequence": self.sequence,
            "gps_accuracy": self.gps_accuracy,
            "signal_strength": self.signal_strength,
            "temperature": self.temperature,
            "humidity": self.humidity,
            "wind_speed": self.wind_speed,
            "wind_direction": self.wind_direction
        }


class TelemetrySimulator:
    """Simulates realistic drone telemetry data"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.backend_url = config.get('backend_url', 'http://localhost:8080')
        self.websocket_url = config.get('websocket_url', 'ws://localhost:8080/ws/telemetry')
        
        # Simulation parameters
        self.update_rate = config.get('update_rate', 1.0)  # Hz
        self.simulation_speed = config.get('simulation_speed', 1.0)
        
        # Drone state
        self.current_position = {
            'latitude': config.get('start_lat', 19.0760),
            'longitude': config.get('start_lon', 72.8777),
            'altitude': config.get('start_alt', 50.0)
        }
        
        self.target_position = None
        self.current_speed = 0.0
        self.target_speed = 10.0
        self.current_heading = 0.0
        self.target_heading = 0.0
        
        # Flight parameters
        self.battery_level = 100.0
        self.battery_drain_rate = 0.1  # % per meter
        self.flight_start_time = 0.0
        self.total_distance = 0.0
        self.waypoint_index = 0
        self.status = "Idle"
        
        # Environmental factors
        self.wind_speed = random.uniform(0, 5.0)  # m/s
        self.wind_direction = random.uniform(0, 360)  # degrees
        self.temperature = random.uniform(20, 30)  # Celsius
        self.humidity = random.uniform(40, 80)  # %
        
        # Communication
        self.websocket = None
        self.telemetry_callbacks: List[Callable[[SimulatedTelemetry], None]] = []
        
        # Simulation state
        self.is_running = False
        self.sequence_counter = 0
        
        logger.info("Telemetry simulator initialized")
    
    def set_target_position(self, latitude: float, longitude: float, altitude: float):
        """Set target position for navigation"""
        self.target_position = {
            'latitude': latitude,
            'longitude': longitude,
            'altitude': altitude
        }
        
        # Calculate target heading
        if self.target_position:
            self.target_heading = self._calculate_bearing(
                self.current_position['latitude'], self.current_position['longitude'],
                self.target_position['latitude'], self.target_position['longitude']
            )
        
        logger.info(f"Target position set: ({latitude}, {longitude}, {altitude})")
    
    def set_speed(self, speed: float):
        """Set target speed"""
        self.target_speed = max(0, min(15, speed))  # Clamp between 0-15 m/s
        logger.info(f"Target speed set: {self.target_speed} m/s")
    
    def set_status(self, status: str):
        """Set drone status"""
        self.status = status
        if status == "Flying" and self.flight_start_time == 0:
            self.flight_start_time = time.time()
        logger.info(f"Status changed to: {status}")
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in meters"""
        lat1, lon1 = math.radians(lat1), math.radians(lon1)
        lat2, lon2 = math.radians(lat2), math.radians(lon2)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return 6371000 * c  # Earth radius in meters
    
    def _calculate_bearing(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate bearing between two points in degrees"""
        lat1, lon1 = math.radians(lat1), math.radians(lon1)
        lat2, lon2 = math.radians(lat2), math.radians(lon2)
        
        dlon = lon2 - lon1
        
        y = math.sin(dlon) * math.cos(lat2)
        x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
        
        bearing = math.degrees(math.atan2(y, x))
        return (bearing + 360) % 360
    
    def _apply_wind_effects(self, speed: float, heading: float) -> float:
        """Apply wind effects to speed"""
        if self.wind_speed == 0:
            return speed
        
        # Calculate wind component in direction of travel
        wind_component = self.wind_speed * math.cos(math.radians(heading - self.wind_direction))
        
        # Apply wind effect (simplified)
        effective_speed = speed + wind_component * 0.1  # Wind has 10% effect
        return max(0, effective_speed)
    
    def _update_position(self):
        """Update drone position based on current speed and heading"""
        if not self.target_position:
            return
        
        # Calculate distance to target
        distance_to_target = self._calculate_distance(
            self.current_position['latitude'], self.current_position['longitude'],
            self.target_position['latitude'], self.target_position['longitude']
        )
        
        # Calculate movement for this update
        time_step = 1.0 / self.update_rate
        max_movement = self.current_speed * time_step
        
        if distance_to_target > max_movement:
            # Move towards target
            move_distance = max_movement
        else:
            # We're close to target
            move_distance = distance_to_target
            self.waypoint_index += 1
        
        # Calculate new position
        if move_distance > 0:
            # Convert distance to lat/lon offsets
            lat_offset = (move_distance * math.cos(math.radians(self.current_heading))) / 111320
            lon_offset = (move_distance * math.sin(math.radians(self.current_heading))) / (111320 * math.cos(math.radians(self.current_position['latitude'])))
            
            # Add random drift for realism
            drift_lat = random.uniform(-0.00001, 0.00001)  # ~1 meter
            drift_lon = random.uniform(-0.00001, 0.00001)
            
            # Update position
            self.current_position['latitude'] += lat_offset + drift_lat
            self.current_position['longitude'] += lon_offset + drift_lon
            
            # Update altitude gradually
            altitude_diff = self.target_position['altitude'] - self.current_position['altitude']
            altitude_change = altitude_diff * 0.1  # 10% of difference per update
            self.current_position['altitude'] += altitude_change
            
            # Update total distance
            self.total_distance += move_distance
            
            # Update battery
            self._update_battery(move_distance)
    
    def _update_speed(self):
        """Update current speed towards target speed"""
        speed_diff = self.target_speed - self.current_speed
        acceleration = 2.0  # m/s²
        
        time_step = 1.0 / self.update_rate
        speed_change = acceleration * time_step
        
        if abs(speed_diff) > speed_change:
            self.current_speed += speed_change if speed_diff > 0 else -speed_change
        else:
            self.current_speed = self.target_speed
        
        # Apply wind effects
        self.current_speed = self._apply_wind_effects(self.current_speed, self.current_heading)
    
    def _update_heading(self):
        """Update current heading towards target heading"""
        heading_diff = self.target_heading - self.current_heading
        
        # Normalize heading difference
        if heading_diff > 180:
            heading_diff -= 360
        elif heading_diff < -180:
            heading_diff += 360
        
        turn_rate = 30.0  # degrees per second
        time_step = 1.0 / self.update_rate
        heading_change = turn_rate * time_step
        
        if abs(heading_diff) > heading_change:
            self.current_heading += heading_change if heading_diff > 0 else -heading_change
        else:
            self.current_heading = self.target_heading
        
        # Normalize heading
        self.current_heading = (self.current_heading + 360) % 360
    
    def _update_battery(self, distance: float):
        """Update battery level based on distance traveled"""
        # Calculate battery drain
        battery_drain = distance * self.battery_drain_rate
        
        # Apply environmental factors
        wind_factor = 1.0 + (self.wind_speed / 10.0) * 0.1  # Wind increases drain
        temperature_factor = 1.0 + abs(self.temperature - 25) * 0.01  # Temperature affects battery
        
        total_drain = battery_drain * wind_factor * temperature_factor
        self.battery_level = max(0, self.battery_level - total_drain)
        
        # Check for low battery
        if self.battery_level < 20 and self.status != "Returning":
            logger.warning("Low battery detected!")
            self.set_status("Returning")
    
    def _update_environmental_factors(self):
        """Update environmental factors for realism"""
        # Slowly change wind
        self.wind_speed += random.uniform(-0.1, 0.1)
        self.wind_speed = max(0, min(10, self.wind_speed))
        
        self.wind_direction += random.uniform(-5, 5)
        self.wind_direction = (self.wind_direction + 360) % 360
        
        # Slowly change temperature
        self.temperature += random.uniform(-0.1, 0.1)
        self.temperature = max(15, min(35, self.temperature))
        
        # Slowly change humidity
        self.humidity += random.uniform(-1, 1)
        self.humidity = max(20, min(90, self.humidity))
    
    def _generate_telemetry(self) -> SimulatedTelemetry:
        """Generate current telemetry data"""
        current_time = time.time()
        
        # Calculate flight time
        flight_time = current_time - self.flight_start_time if self.flight_start_time > 0 else 0.0
        
        # Calculate vertical speed (simplified)
        vertical_speed = 0.0  # Would need previous altitude for accurate calculation
        
        # Calculate GPS accuracy based on signal strength
        gps_accuracy = max(0.5, 5.0 - (self.battery_level / 20))  # Better accuracy with more battery
        
        # Calculate signal strength
        signal_strength = max(0, min(100, int(self.battery_level + random.uniform(-10, 10))))
        
        telemetry = SimulatedTelemetry(
            latitude=self.current_position['latitude'],
            longitude=self.current_position['longitude'],
            altitude=self.current_position['altitude'],
            speed=self.current_speed,
            heading=self.current_heading,
            vertical_speed=vertical_speed,
            battery_percentage=int(self.battery_level),
            status=self.status,
            flight_time=flight_time,
            distance_traveled=self.total_distance,
            waypoint_index=self.waypoint_index,
            timestamp=current_time,
            sequence=self.sequence_counter,
            gps_accuracy=gps_accuracy,
            signal_strength=signal_strength,
            temperature=self.temperature,
            humidity=self.humidity,
            wind_speed=self.wind_speed,
            wind_direction=self.wind_direction
        )
        
        self.sequence_counter += 1
        return telemetry
    
    async def _send_telemetry(self, telemetry: SimulatedTelemetry):
        """Send telemetry data to backend"""
        try:
            # Send via HTTP API
            response = requests.post(
                f"{self.backend_url}/telemetry",
                json=telemetry.to_dict(),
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
                    **telemetry.to_dict()
                }
                await self.websocket.send(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending WebSocket telemetry: {e}")
        
        # Notify callbacks
        for callback in self.telemetry_callbacks:
            try:
                callback(telemetry)
            except Exception as e:
                logger.error(f"Error in telemetry callback: {e}")
    
    async def _connect_websocket(self):
        """Connect to WebSocket for real-time streaming"""
        try:
            self.websocket = await websockets.connect(self.websocket_url)
            logger.info("WebSocket connected for telemetry streaming")
        except Exception as e:
            logger.warning(f"WebSocket connection failed: {e}")
    
    async def start_simulation(self):
        """Start the telemetry simulation"""
        logger.info("Starting telemetry simulation")
        
        # Connect to WebSocket
        await self._connect_websocket()
        
        self.is_running = True
        
        while self.is_running:
            try:
                # Update drone dynamics
                self._update_speed()
                self._update_heading()
                self._update_position()
                self._update_environmental_factors()
                
                # Generate telemetry
                telemetry = self._generate_telemetry()
                
                # Send telemetry
                await self._send_telemetry(telemetry)
                
                # Sleep for update rate
                await asyncio.sleep(1.0 / self.update_rate)
                
            except Exception as e:
                logger.error(f"Error in simulation loop: {e}")
                await asyncio.sleep(1.0)
    
    def stop_simulation(self):
        """Stop the telemetry simulation"""
        logger.info("Stopping telemetry simulation")
        self.is_running = False
        
        if self.websocket and not self.websocket.closed:
            asyncio.create_task(self.websocket.close())
    
    def add_telemetry_callback(self, callback: Callable[[SimulatedTelemetry], None]):
        """Add telemetry callback"""
        self.telemetry_callbacks.append(callback)
    
    def get_status(self) -> Dict:
        """Get current simulation status"""
        return {
            "is_running": self.is_running,
            "position": self.current_position,
            "target_position": self.target_position,
            "speed": self.current_speed,
            "target_speed": self.target_speed,
            "heading": self.current_heading,
            "battery": self.battery_level,
            "status": self.status,
            "flight_time": time.time() - self.flight_start_time if self.flight_start_time > 0 else 0,
            "distance_traveled": self.total_distance,
            "waypoint_index": self.waypoint_index
        }


if __name__ == "__main__":
    # Example usage
    config = {
        "backend_url": "http://localhost:8080",
        "websocket_url": "ws://localhost:8080/ws/telemetry",
        "update_rate": 1.0,
        "start_lat": 19.0760,
        "start_lon": 72.8777,
        "start_alt": 50.0
    }
    
    simulator = TelemetrySimulator(config)
    
    # Set up a simple mission
    simulator.set_target_position(19.0820, 72.8820, 60.0)
    simulator.set_speed(10.0)
    simulator.set_status("Flying")
    
    # Add callback for logging
    def log_telemetry(telemetry):
        logger.info(f"Telemetry: {telemetry.status} - Battery: {telemetry.battery_percentage}% - Speed: {telemetry.speed:.1f} m/s")
    
    simulator.add_telemetry_callback(log_telemetry)
    
    # Run simulation
    async def run_simulation():
        await simulator.start_simulation()
    
    asyncio.run(run_simulation())
