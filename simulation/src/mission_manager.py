#!/usr/bin/env python3
"""
Smart Delivery Drone Path Finder - Mission Manager
Handles mission planning, upload, and execution coordination
"""

import asyncio
import json
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import logging

import requests
from loguru import logger

from flight_controller import AutonomousFlightController, Waypoint, FlightMode


@dataclass
class Mission:
    """Represents a complete mission"""
    id: str
    name: str
    waypoints: List[Waypoint]
    algorithm: str
    status: str = "planned"
    created_at: float = 0.0
    updated_at: float = 0.0
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "name": self.name,
            "waypoints": [
                {
                    "latitude": wp.latitude,
                    "longitude": wp.longitude,
                    "altitude": wp.altitude,
                    "speed": wp.speed,
                    "loiter_time": wp.loiter_time,
                    "radius": wp.radius
                }
                for wp in self.waypoints
            ],
            "algorithm": self.algorithm,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class MissionManager:
    """Manages mission planning and execution"""
    
    def __init__(self, backend_url: str = "http://localhost:8080"):
        self.backend_url = backend_url
        self.current_mission: Optional[Mission] = None
        self.mission_history: List[Mission] = []
        
        logger.info("Mission manager initialized")
    
    async def plan_mission(self, start_lat: float, start_lon: float, 
                          end_lat: float, end_lon: float, 
                          algorithm: str = "A*") -> Optional[Mission]:
        """Plan a mission using the backend pathfinding API"""
        try:
            logger.info(f"Planning mission from ({start_lat}, {start_lon}) to ({end_lat}, {end_lon}) using {algorithm}")
            
            # Call backend pathfinding API
            response = requests.post(
                f"{self.backend_url}/compute-path",
                json={
                    "start_lat": start_lat,
                    "start_lon": start_lon,
                    "end_lat": end_lat,
                    "end_lon": end_lon,
                    "algorithm": algorithm
                },
                timeout=30
            )
            
            if response.status_code != 200:
                logger.error(f"Pathfinding API error: {response.status_code}")
                return None
            
            result = response.json()
            
            if not result.get("success", False):
                logger.error(f"Pathfinding failed: {result.get('message', 'Unknown error')}")
                return None
            
            # Convert waypoints to Mission format
            waypoints = []
            for i, wp_data in enumerate(result.get("waypoints", [])):
                waypoint = Waypoint(
                    latitude=wp_data["latitude"],
                    longitude=wp_data["longitude"],
                    altitude=wp_data.get("altitude", 50.0),
                    speed=10.0,  # Default speed
                    loiter_time=0.0,
                    radius=5.0
                )
                waypoints.append(waypoint)
            
            # Create mission
            mission = Mission(
                id=f"mission_{int(time.time())}",
                name=f"Mission from ({start_lat:.4f}, {start_lon:.4f}) to ({end_lat:.4f}, {end_lon:.4f})",
                waypoints=waypoints,
                algorithm=algorithm,
                status="planned",
                created_at=time.time(),
                updated_at=time.time()
            )
            
            self.current_mission = mission
            self.mission_history.append(mission)
            
            logger.info(f"Mission planned with {len(waypoints)} waypoints")
            return mission
            
        except Exception as e:
            logger.error(f"Error planning mission: {e}")
            return None
    
    async def upload_mission_to_vehicle(self, controller: AutonomousFlightController) -> bool:
        """Upload current mission to flight controller"""
        if not self.current_mission:
            logger.error("No mission to upload")
            return False
        
        try:
            success = await controller.upload_mission(self.current_mission.waypoints)
            if success:
                self.current_mission.status = "uploaded"
                self.current_mission.updated_at = time.time()
                logger.info("Mission uploaded to vehicle")
            return success
            
        except Exception as e:
            logger.error(f"Error uploading mission: {e}")
            return False
    
    async def execute_mission(self, controller: AutonomousFlightController) -> bool:
        """Execute the current mission"""
        if not self.current_mission:
            logger.error("No mission to execute")
            return False
        
        try:
            # Upload mission first
            if not await self.upload_mission_to_vehicle(controller):
                return False
            
            # Start mission
            success = await controller.start_mission()
            if success:
                self.current_mission.status = "active"
                self.current_mission.updated_at = time.time()
                logger.info("Mission execution started")
            return success
            
        except Exception as e:
            logger.error(f"Error executing mission: {e}")
            return False
    
    async def pause_mission(self, controller: AutonomousFlightController):
        """Pause current mission"""
        try:
            await controller.pause_mission()
            if self.current_mission:
                self.current_mission.status = "paused"
                self.current_mission.updated_at = time.time()
            logger.info("Mission paused")
        except Exception as e:
            logger.error(f"Error pausing mission: {e}")
    
    async def resume_mission(self, controller: AutonomousFlightController):
        """Resume current mission"""
        try:
            await controller.resume_mission()
            if self.current_mission:
                self.current_mission.status = "active"
                self.current_mission.updated_at = time.time()
            logger.info("Mission resumed")
        except Exception as e:
            logger.error(f"Error resuming mission: {e}")
    
    async def abort_mission(self, controller: AutonomousFlightController):
        """Abort current mission and return to launch"""
        try:
            await controller.return_to_launch()
            if self.current_mission:
                self.current_mission.status = "aborted"
                self.current_mission.updated_at = time.time()
            logger.info("Mission aborted, returning to launch")
        except Exception as e:
            logger.error(f"Error aborting mission: {e}")
    
    async def emergency_stop(self, controller: AutonomousFlightController):
        """Emergency stop mission"""
        try:
            await controller.emergency_stop()
            if self.current_mission:
                self.current_mission.status = "emergency"
                self.current_mission.updated_at = time.time()
            logger.error("EMERGENCY STOP - Mission terminated")
        except Exception as e:
            logger.error(f"Error in emergency stop: {e}")
    
    def get_mission_status(self) -> Dict:
        """Get current mission status"""
        if not self.current_mission:
            return {"status": "no_mission"}
        
        return {
            "mission_id": self.current_mission.id,
            "name": self.current_mission.name,
            "status": self.current_mission.status,
            "waypoint_count": len(self.current_mission.waypoints),
            "algorithm": self.current_mission.algorithm,
            "created_at": self.current_mission.created_at,
            "updated_at": self.current_mission.updated_at
        }
    
    def get_mission_history(self) -> List[Dict]:
        """Get mission history"""
        return [mission.to_dict() for mission in self.mission_history]
    
    def clear_mission_history(self):
        """Clear mission history"""
        self.mission_history.clear()
        logger.info("Mission history cleared")
    
    async def load_mission_from_file(self, filepath: str) -> bool:
        """Load mission from JSON file"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            waypoints = []
            for wp_data in data.get("waypoints", []):
                waypoint = Waypoint(
                    latitude=wp_data["latitude"],
                    longitude=wp_data["longitude"],
                    altitude=wp_data.get("altitude", 50.0),
                    speed=wp_data.get("speed", 10.0),
                    loiter_time=wp_data.get("loiter_time", 0.0),
                    radius=wp_data.get("radius", 5.0)
                )
                waypoints.append(waypoint)
            
            mission = Mission(
                id=data.get("id", f"mission_{int(time.time())}"),
                name=data.get("name", "Loaded Mission"),
                waypoints=waypoints,
                algorithm=data.get("algorithm", "A*"),
                status="loaded",
                created_at=data.get("created_at", time.time()),
                updated_at=time.time()
            )
            
            self.current_mission = mission
            self.mission_history.append(mission)
            
            logger.info(f"Mission loaded from {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"Error loading mission from file: {e}")
            return False
    
    async def save_mission_to_file(self, filepath: str) -> bool:
        """Save current mission to JSON file"""
        if not self.current_mission:
            logger.error("No mission to save")
            return False
        
        try:
            with open(filepath, 'w') as f:
                json.dump(self.current_mission.to_dict(), f, indent=2)
            
            logger.info(f"Mission saved to {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving mission to file: {e}")
            return False


class MissionPlanner:
    """Advanced mission planning with multiple algorithms and optimization"""
    
    def __init__(self, backend_url: str = "http://localhost:8080"):
        self.backend_url = backend_url
        self.available_algorithms = ["A*", "Dijkstra"]
        
        logger.info("Mission planner initialized")
    
    async def get_available_algorithms(self) -> List[Dict]:
        """Get available pathfinding algorithms"""
        try:
            response = requests.get(f"{self.backend_url}/algorithms", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get("algorithms", [])
        except Exception as e:
            logger.error(f"Error getting algorithms: {e}")
        
        # Fallback to default algorithms
        return [
            {"name": "A*", "description": "A* pathfinding algorithm", "best_for": "Optimal pathfinding"},
            {"name": "Dijkstra", "description": "Dijkstra's algorithm", "best_for": "Shortest path"}
        ]
    
    async def plan_mission_with_obstacles(self, start_lat: float, start_lon: float,
                                        end_lat: float, end_lon: float,
                                        obstacles: List[Dict],
                                        algorithm: str = "A*") -> Optional[Mission]:
        """Plan mission with obstacle avoidance"""
        try:
            logger.info(f"Planning mission with {len(obstacles)} obstacles using {algorithm}")
            
            response = requests.post(
                f"{self.backend_url}/compute-path",
                json={
                    "start_lat": start_lat,
                    "start_lon": start_lon,
                    "end_lat": end_lat,
                    "end_lon": end_lon,
                    "algorithm": algorithm,
                    "obstacles": obstacles
                },
                timeout=30
            )
            
            if response.status_code != 200:
                logger.error(f"Pathfinding API error: {response.status_code}")
                return None
            
            result = response.json()
            
            if not result.get("success", False):
                logger.error(f"Pathfinding failed: {result.get('message', 'Unknown error')}")
                return None
            
            # Convert waypoints
            waypoints = []
            for wp_data in result.get("waypoints", []):
                waypoint = Waypoint(
                    latitude=wp_data["latitude"],
                    longitude=wp_data["longitude"],
                    altitude=wp_data.get("altitude", 50.0),
                    speed=10.0,
                    loiter_time=0.0,
                    radius=5.0
                )
                waypoints.append(waypoint)
            
            mission = Mission(
                id=f"mission_obstacles_{int(time.time())}",
                name=f"Mission with obstacles using {algorithm}",
                waypoints=waypoints,
                algorithm=algorithm,
                status="planned",
                created_at=time.time(),
                updated_at=time.time()
            )
            
            logger.info(f"Mission with obstacles planned: {len(waypoints)} waypoints")
            return mission
            
        except Exception as e:
            logger.error(f"Error planning mission with obstacles: {e}")
            return None
    
    async def optimize_mission(self, mission: Mission) -> Mission:
        """Optimize mission for efficiency"""
        try:
            logger.info("Optimizing mission")
            
            # Simple optimization: remove waypoints that are too close together
            optimized_waypoints = []
            min_distance = 10.0  # meters
            
            for i, waypoint in enumerate(mission.waypoints):
                if i == 0 or i == len(mission.waypoints) - 1:
                    # Keep first and last waypoints
                    optimized_waypoints.append(waypoint)
                else:
                    # Check distance to previous waypoint
                    prev_waypoint = optimized_waypoints[-1]
                    distance = self._calculate_distance(
                        prev_waypoint.latitude, prev_waypoint.longitude,
                        waypoint.latitude, waypoint.longitude
                    )
                    
                    if distance > min_distance:
                        optimized_waypoints.append(waypoint)
            
            # Create optimized mission
            optimized_mission = Mission(
                id=f"{mission.id}_optimized",
                name=f"{mission.name} (Optimized)",
                waypoints=optimized_waypoints,
                algorithm=mission.algorithm,
                status="optimized",
                created_at=time.time(),
                updated_at=time.time()
            )
            
            logger.info(f"Mission optimized: {len(mission.waypoints)} -> {len(optimized_waypoints)} waypoints")
            return optimized_mission
            
        except Exception as e:
            logger.error(f"Error optimizing mission: {e}")
            return mission
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in meters"""
        import math
        
        lat1, lon1 = math.radians(lat1), math.radians(lon1)
        lat2, lon2 = math.radians(lat2), math.radians(lon2)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return 6371000 * c  # Earth radius in meters


if __name__ == "__main__":
    # Example usage
    async def main():
        mission_manager = MissionManager()
        mission_planner = MissionPlanner()
        
        # Plan a mission
        mission = await mission_manager.plan_mission(
            start_lat=19.0760,
            start_lon=72.8777,
            end_lat=19.0820,
            end_lon=72.8820,
            algorithm="A*"
        )
        
        if mission:
            print(f"Mission planned: {mission.name}")
            print(f"Waypoints: {len(mission.waypoints)}")
            
            # Save mission
            await mission_manager.save_mission_to_file("missions/example_mission.json")
    
    asyncio.run(main())
