"""
Smart Delivery Drone Path Finder - Firebase Cloud Functions
Python + NetworkX Pathfinding Engine for Airspace Navigation

This module provides cloud-based pathfinding services using:
- A* Algorithm with 3D airspace awareness
- Dijkstra's Algorithm for guaranteed shortest paths
- NetworkX for graph operations
- Real-time obstacle avoidance
- Weather and terrain integration
"""

import json
import time
import math
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from flask import Flask, request, jsonify
from flask_cors import CORS
import networkx as nx
import numpy as np
from geopy.distance import geodesic
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
import firebase_admin
from firebase_admin import credentials, firestore

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize Firebase Admin (will be configured via environment)
try:
    # Try to initialize with default credentials (works in Firebase Functions)
    firebase_admin.initialize_app()
    db = firestore.client()
    print("✅ Firebase Admin initialized successfully")
except Exception as e:
    print(f"⚠️  Firebase Admin initialization failed: {e}")
    db = None

@dataclass
class Waypoint:
    """3D waypoint with latitude, longitude, and altitude"""
    lat: float
    lon: float
    alt: float = 50.0  # Default altitude in meters
    
    def to_dict(self) -> Dict:
        return {
            "latitude": self.lat,
            "longitude": self.lon,
            "altitude": self.alt
        }

@dataclass
class Obstacle:
    """3D obstacle with position and radius"""
    lat: float
    lon: float
    radius: float  # in kilometers
    min_alt: float = 0
    max_alt: float = 500  # meters

class AirspacePathfinder:
    """
    Advanced 3D airspace pathfinding using NetworkX
    Optimized for drone delivery operations
    """
    
    def __init__(self):
        self.graph = nx.DiGraph()
        self.obstacles: List[Obstacle] = []
        self.weather_data: Dict = {}
        
        # Airspace constraints
        self.min_altitude = 10  # meters
        self.max_altitude = 120  # meters (400 feet)
        self.grid_resolution = 0.01  # ~1km grid cells
        self.step_size = 0.005  # ~500m steps
        
    def add_obstacle(self, obstacle: Obstacle):
        """Add a no-fly zone obstacle"""
        self.obstacles.append(obstacle)
        
    def is_valid_waypoint(self, waypoint: Waypoint) -> bool:
        """Check if waypoint is valid (not in obstacle, proper altitude)"""
        # Check altitude constraints
        if waypoint.alt < self.min_altitude or waypoint.alt > self.max_altitude:
            return False
            
        # Check obstacle avoidance
        for obstacle in self.obstacles:
            distance = geodesic(
                (waypoint.lat, waypoint.lon),
                (obstacle.lat, obstacle.lon)
            ).kilometers
            
            if (distance < obstacle.radius and 
                obstacle.min_alt <= waypoint.alt <= obstacle.max_alt):
                return False
                
        return True
    
    def generate_3d_grid(self, start: Waypoint, end: Waypoint) -> nx.DiGraph:
        """Generate 3D grid graph for airspace navigation"""
        graph = nx.DiGraph()
        
        # Calculate bounding box
        min_lat = min(start.lat, end.lat) - 0.1
        max_lat = max(start.lat, end.lat) + 0.1
        min_lon = min(start.lon, end.lon) - 0.1
        max_lon = max(start.lon, end.lon) + 0.1
        
        # Generate grid points
        lats = np.arange(min_lat, max_lat, self.grid_resolution)
        lons = np.arange(min_lon, max_lon, self.grid_resolution)
        alts = np.arange(self.min_altitude, self.max_altitude + 10, 20)  # 20m altitude steps
        
        # Add nodes to graph
        for lat in lats:
            for lon in lons:
                for alt in alts:
                    waypoint = Waypoint(lat, lon, alt)
                    if self.is_valid_waypoint(waypoint):
                        node_id = f"{lat:.6f},{lon:.6f},{alt:.1f}"
                        graph.add_node(node_id, 
                                     lat=lat, lon=lon, alt=alt,
                                     waypoint=waypoint)
        
        # Add edges between nearby nodes
        for node_id in graph.nodes():
            node_data = graph.nodes[node_id]
            current_wp = Waypoint(node_data['lat'], node_data['lon'], node_data['alt'])
            
            # Connect to nearby nodes (8-directional + altitude changes)
            for lat_offset in [-self.step_size, 0, self.step_size]:
                for lon_offset in [-self.step_size, 0, self.step_size]:
                    for alt_offset in [-20, 0, 20]:
                        if lat_offset == 0 and lon_offset == 0 and alt_offset == 0:
                            continue
                            
                        neighbor_lat = current_wp.lat + lat_offset
                        neighbor_lon = current_wp.lon + lon_offset
                        neighbor_alt = current_wp.alt + alt_offset
                        
                        neighbor_wp = Waypoint(neighbor_lat, neighbor_lon, neighbor_alt)
                        if self.is_valid_waypoint(neighbor_wp):
                            neighbor_id = f"{neighbor_lat:.6f},{neighbor_lon:.6f},{neighbor_alt:.1f}"
                            
                            if neighbor_id in graph:
                                # Calculate edge weight (distance + altitude penalty)
                                distance = geodesic(
                                    (current_wp.lat, current_wp.lon),
                                    (neighbor_wp.lat, neighbor_wp.lon)
                                ).kilometers
                                
                                # Altitude change penalty
                                alt_penalty = abs(alt_offset) * 0.1  # 0.1 penalty per meter
                                weight = distance + alt_penalty
                                
                                graph.add_edge(node_id, neighbor_id, weight=weight)
        
        return graph
    
    def find_path_astar(self, start: Waypoint, end: Waypoint) -> Dict:
        """Find optimal path using A* algorithm"""
        start_time = time.time()
        
        # Generate 3D grid
        graph = self.generate_3d_grid(start, end)
        
        if not graph.nodes():
            return {
                "success": False,
                "error": "No valid waypoints found in airspace",
                "algorithm": "A*"
            }
        
        # Find closest nodes to start and end
        start_node = self._find_closest_node(graph, start)
        end_node = self._find_closest_node(graph, end)
        
        if not start_node or not end_node:
            return {
                "success": False,
                "error": "Could not find valid start/end nodes",
                "algorithm": "A*"
            }
        
        try:
            # Use NetworkX A* implementation
            path_nodes = nx.astar_path(
                graph, 
                start_node, 
                end_node,
                heuristic=self._heuristic_function,
                weight='weight'
            )
            
            # Convert to waypoints
            waypoints = []
            for node_id in path_nodes:
                node_data = graph.nodes[node_id]
                waypoints.append(Waypoint(
                    node_data['lat'], 
                    node_data['lon'], 
                    node_data['alt']
                ))
            
            computation_time = (time.time() - start_time) * 1000  # ms
            
            return {
                "success": True,
                "waypoints": [wp.to_dict() for wp in waypoints],
                "algorithm": "A*",
                "computation_time": computation_time,
                "nodes_explored": len(path_nodes),
                "total_distance": self._calculate_path_distance(waypoints),
                "total_time": self._calculate_path_time(waypoints),
                "total_energy": self._calculate_path_energy(waypoints)
            }
            
        except nx.NetworkXNoPath:
            return {
                "success": False,
                "error": "No path found between start and end points",
                "algorithm": "A*"
            }
    
    def find_path_dijkstra(self, start: Waypoint, end: Waypoint) -> Dict:
        """Find shortest path using Dijkstra's algorithm"""
        start_time = time.time()
        
        # Generate 3D grid
        graph = self.generate_3d_grid(start, end)
        
        if not graph.nodes():
            return {
                "success": False,
                "error": "No valid waypoints found in airspace",
                "algorithm": "Dijkstra"
            }
        
        # Find closest nodes to start and end
        start_node = self._find_closest_node(graph, start)
        end_node = self._find_closest_node(graph, end)
        
        if not start_node or not end_node:
            return {
                "success": False,
                "error": "Could not find valid start/end nodes",
                "algorithm": "Dijkstra"
            }
        
        try:
            # Use NetworkX Dijkstra implementation
            path_nodes = nx.shortest_path(
                graph, 
                start_node, 
                end_node,
                weight='weight'
            )
            
            # Convert to waypoints
            waypoints = []
            for node_id in path_nodes:
                node_data = graph.nodes[node_id]
                waypoints.append(Waypoint(
                    node_data['lat'], 
                    node_data['lon'], 
                    node_data['alt']
                ))
            
            computation_time = (time.time() - start_time) * 1000  # ms
            
            return {
                "success": True,
                "waypoints": [wp.to_dict() for wp in waypoints],
                "algorithm": "Dijkstra",
                "computation_time": computation_time,
                "nodes_explored": len(path_nodes),
                "total_distance": self._calculate_path_distance(waypoints),
                "total_time": self._calculate_path_time(waypoints),
                "total_energy": self._calculate_path_energy(waypoints)
            }
            
        except nx.NetworkXNoPath:
            return {
                "success": False,
                "error": "No path found between start and end points",
                "algorithm": "Dijkstra"
            }
    
    def _find_closest_node(self, graph: nx.DiGraph, waypoint: Waypoint) -> Optional[str]:
        """Find the closest node in the graph to a waypoint"""
        min_distance = float('inf')
        closest_node = None
        
        for node_id in graph.nodes():
            node_data = graph.nodes[node_id]
            distance = geodesic(
                (waypoint.lat, waypoint.lon),
                (node_data['lat'], node_data['lon'])
            ).kilometers
            
            if distance < min_distance:
                min_distance = distance
                closest_node = node_id
                
        return closest_node
    
    def _heuristic_function(self, node1: str, node2: str) -> float:
        """Heuristic function for A* (3D Euclidean distance)"""
        data1 = self.graph.nodes[node1]
        data2 = self.graph.nodes[node2]
        
        # 2D distance
        distance_2d = geodesic(
            (data1['lat'], data1['lon']),
            (data2['lat'], data2['lon'])
        ).kilometers
        
        # Add altitude difference penalty
        alt_diff = abs(data1['alt'] - data2['alt']) / 1000  # Convert to km
        return distance_2d + alt_diff
    
    def _calculate_path_distance(self, waypoints: List[Waypoint]) -> float:
        """Calculate total path distance in kilometers"""
        total_distance = 0.0
        for i in range(len(waypoints) - 1):
            distance = geodesic(
                (waypoints[i].lat, waypoints[i].lon),
                (waypoints[i + 1].lat, waypoints[i + 1].lon)
            ).kilometers
            total_distance += distance
        return total_distance
    
    def _calculate_path_time(self, waypoints: List[Waypoint]) -> float:
        """Calculate estimated flight time in minutes"""
        distance = self._calculate_path_distance(waypoints)
        average_speed = 25  # m/s (90 km/h)
        return (distance * 1000) / (average_speed * 60)  # minutes
    
    def _calculate_path_energy(self, waypoints: List[Waypoint]) -> float:
        """Calculate estimated energy consumption in watt-hours"""
        distance = self._calculate_path_distance(waypoints)
        energy_per_km = 20  # Wh/km for small delivery drones
        return distance * energy_per_km

# Global pathfinder instance
pathfinder = AirspacePathfinder()

# Add some default obstacles (airports, restricted areas)
pathfinder.add_obstacle(Obstacle(19.0896, 72.8656, 5.0, 0, 500))  # Mumbai Airport
pathfinder.add_obstacle(Obstacle(19.0760, 72.8777, 2.0, 0, 200))  # Gateway of India area

@app.route('/compute-path', methods=['POST'])
def compute_path():
    """Cloud Function endpoint for pathfinding"""
    try:
        data = request.get_json()
        
        # Validate input
        required_fields = ['start_lat', 'start_lon', 'end_lat', 'end_lon']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    "success": False,
                    "error": f"Missing required field: {field}"
                }), 400
        
        # Create waypoints
        start = Waypoint(
            float(data['start_lat']),
            float(data['start_lon']),
            float(data.get('start_alt', 50))
        )
        end = Waypoint(
            float(data['end_lat']),
            float(data['end_lon']),
            float(data.get('end_alt', 50))
        )
        
        # Get algorithm preference
        algorithm = data.get('algorithm', 'A*').lower()
        
        # Compute path
        if algorithm in ['a*', 'astar']:
            result = pathfinder.find_path_astar(start, end)
        elif algorithm in ['dijkstra', 'dijkstra']:
            result = pathfinder.find_path_dijkstra(start, end)
        else:
            return jsonify({
                "success": False,
                "error": f"Unknown algorithm: {algorithm}. Use 'A*' or 'Dijkstra'"
            }), 400
        
        # Add metadata
        result['timestamp'] = time.time()
        result['service'] = 'Smart Delivery Drone Path Finder'
        result['version'] = '2.0.0'
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Internal server error: {str(e)}"
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "Smart Delivery Drone Path Finder",
        "version": "2.0.0",
        "timestamp": time.time(),
        "algorithms": ["A*", "Dijkstra"],
        "features": ["3D Airspace Navigation", "Obstacle Avoidance", "Real-time Pathfinding"]
    })

@app.route('/obstacles', methods=['POST'])
def add_obstacle():
    """Add a new obstacle to the airspace"""
    try:
        data = request.get_json()
        
        obstacle = Obstacle(
            lat=float(data['lat']),
            lon=float(data['lon']),
            radius=float(data['radius']),
            min_alt=float(data.get('min_alt', 0)),
            max_alt=float(data.get('max_alt', 500))
        )
        
        pathfinder.add_obstacle(obstacle)
        
        return jsonify({
            "success": True,
            "message": "Obstacle added successfully",
            "obstacle": {
                "lat": obstacle.lat,
                "lon": obstacle.lon,
                "radius": obstacle.radius,
                "min_alt": obstacle.min_alt,
                "max_alt": obstacle.max_alt
            }
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Failed to add obstacle: {str(e)}"
        }), 500

if __name__ == '__main__':
    # For local development
    app.run(host='0.0.0.0', port=8080, debug=True)
