/**
 * Smart Delivery Drone Path Finder - Pathfinding Algorithms
 * DAA Project: A* and Dijkstra's Algorithm Implementations
 * 
 * This module implements graph-based pathfinding algorithms for drone navigation
 */

import { calculateDistance, calculateBearing, isValidCoordinate } from '../utils/gps-utils.js';

/**
 * Priority Queue implementation for efficient pathfinding
 */
class PriorityQueue {
    constructor() {
        this.items = [];
    }

    enqueue(element, priority) {
        const queueElement = { element, priority };
        let added = false;

        for (let i = 0; i < this.items.length; i++) {
            if (queueElement.priority < this.items[i].priority) {
                this.items.splice(i, 0, queueElement);
                added = true;
                break;
            }
        }

        if (!added) {
            this.items.push(queueElement);
        }
    }

    dequeue() {
        return this.items.shift();
    }

    isEmpty() {
        return this.items.length === 0;
    }

    size() {
        return this.items.length;
    }
}

/**
 * Graph Node representation
 */
class GraphNode {
    constructor(lat, lon, altitude = 50) {
        this.lat = lat;
        this.lon = lon;
        this.altitude = altitude;
        this.id = `${lat.toFixed(6)},${lon.toFixed(6)}`;
    }

    equals(other) {
        return this.id === other.id;
    }
}

/**
 * A* Algorithm Implementation
 * Uses Haversine distance as heuristic
 * 
 * Time Complexity: O((V + E) log V) where V = vertices, E = edges
 * Space Complexity: O(V)
 */
export function astar(start, end, obstacles = []) {
    const startTime = Date.now();
    let nodesExplored = 0;

    // Validate inputs
    if (!isValidCoordinate(start.lat, start.lon) || !isValidCoordinate(end.lat, end.lon)) {
        throw new Error('Invalid coordinates');
    }

    const startNode = new GraphNode(start.lat, start.lon, start.altitude || 50);
    const endNode = new GraphNode(end.lat, end.lon, end.altitude || 50);

    // Initialize data structures
    const openSet = new PriorityQueue();
    const closedSet = new Set();
    const gScores = new Map(); // Cost from start to node
    const fScores = new Map(); // Estimated total cost (g + h)
    const cameFrom = new Map(); // Path reconstruction

    // Initialize start node
    gScores.set(startNode.id, 0);
    fScores.set(startNode.id, heuristic(startNode, endNode));
    openSet.enqueue(startNode, fScores.get(startNode.id));

    while (!openSet.isEmpty()) {
        const current = openSet.dequeue().element;
        nodesExplored++;

        // Goal reached
        if (calculateDistance(current.lat, current.lon, endNode.lat, endNode.lon) < 0.01) { // 10m tolerance
            const path = reconstructPath(cameFrom, current);
            const computationTime = Date.now() - startTime;

            return {
                success: true,
                waypoints: path,
                algorithm_used: 'A*',
                nodes_explored: nodesExplored,
                computation_time: computationTime,
                total_distance: calculatePathDistance(path),
                total_time: calculatePathTime(path),
                total_energy: calculatePathEnergy(path),
                eta: calculatePathTime(path)
            };
        }

        closedSet.add(current.id);

        // Explore neighbors
        const neighbors = generateNeighbors(current, endNode, obstacles);
        
        for (const neighbor of neighbors) {
            if (closedSet.has(neighbor.id)) {
                continue;
            }

            const tentativeGScore = gScores.get(current.id) + 
                                   calculateDistance(current.lat, current.lon, neighbor.lat, neighbor.lon);

            if (!gScores.has(neighbor.id) || tentativeGScore < gScores.get(neighbor.id)) {
                // This path is better
                cameFrom.set(neighbor.id, current);
                gScores.set(neighbor.id, tentativeGScore);
                fScores.set(neighbor.id, tentativeGScore + heuristic(neighbor, endNode));
                
                openSet.enqueue(neighbor, fScores.get(neighbor.id));
            }
        }
    }

    // No path found
    const computationTime = Date.now() - startTime;
    return {
        success: false,
        waypoints: [],
        algorithm_used: 'A*',
        nodes_explored: nodesExplored,
        computation_time: computationTime,
        error_message: 'No path found between start and end points'
    };
}

/**
 * Dijkstra's Algorithm Implementation
 * Finds shortest path without heuristic
 * 
 * Time Complexity: O((V + E) log V)
 * Space Complexity: O(V)
 */
export function dijkstra(start, end, obstacles = []) {
    const startTime = Date.now();
    let nodesExplored = 0;

    // Validate inputs
    if (!isValidCoordinate(start.lat, start.lon) || !isValidCoordinate(end.lat, end.lon)) {
        throw new Error('Invalid coordinates');
    }

    const startNode = new GraphNode(start.lat, start.lon, start.altitude || 50);
    const endNode = new GraphNode(end.lat, end.lon, end.altitude || 50);

    // Initialize data structures
    const distances = new Map();
    const visited = new Set();
    const previous = new Map();
    const pq = new PriorityQueue();

    // Initialize distances
    distances.set(startNode.id, 0);
    pq.enqueue(startNode, 0);

    while (!pq.isEmpty()) {
        const current = pq.dequeue().element;
        nodesExplored++;

        // Goal reached
        if (calculateDistance(current.lat, current.lon, endNode.lat, endNode.lon) < 0.01) {
            const path = reconstructPath(previous, current);
            const computationTime = Date.now() - startTime;

            return {
                success: true,
                waypoints: path,
                algorithm_used: 'Dijkstra',
                nodes_explored: nodesExplored,
                computation_time: computationTime,
                total_distance: calculatePathDistance(path),
                total_time: calculatePathTime(path),
                total_energy: calculatePathEnergy(path),
                eta: calculatePathTime(path)
            };
        }

        if (visited.has(current.id)) {
            continue;
        }

        visited.add(current.id);

        // Explore neighbors
        const neighbors = generateNeighbors(current, endNode, obstacles);

        for (const neighbor of neighbors) {
            if (visited.has(neighbor.id)) {
                continue;
            }

            const distance = calculateDistance(current.lat, current.lon, neighbor.lat, neighbor.lon);
            const altDistance = distances.get(current.id) + distance;

            if (!distances.has(neighbor.id) || altDistance < distances.get(neighbor.id)) {
                distances.set(neighbor.id, altDistance);
                previous.set(neighbor.id, current);
                pq.enqueue(neighbor, altDistance);
            }
        }
    }

    // No path found
    const computationTime = Date.now() - startTime;
    return {
        success: false,
        waypoints: [],
        algorithm_used: 'Dijkstra',
        nodes_explored: nodesExplored,
        computation_time: computationTime,
        error_message: 'No path found between start and end points'
    };
}

/**
 * Heuristic function for A* (Haversine distance)
 */
function heuristic(node, goal) {
    return calculateDistance(node.lat, node.lon, goal.lat, goal.lon);
}

/**
 * Generate neighboring waypoints for graph exploration
 */
function generateNeighbors(current, goal, obstacles) {
    const neighbors = [];
    const stepSize = 0.01; // ~1km steps

    // Calculate direction towards goal
    const bearing = calculateBearing(current.lat, current.lon, goal.lat, goal.lon);
    
    // Generate 8-directional neighbors (N, NE, E, SE, S, SW, W, NW)
    const directions = [0, 45, 90, 135, 180, 225, 270, 315];
    
    for (const dir of directions) {
        const lat = current.lat + stepSize * Math.cos((bearing + dir) * Math.PI / 180);
        const lon = current.lon + stepSize * Math.sin((bearing + dir) * Math.PI / 180);
        
        // Check if neighbor is valid (not an obstacle)
        if (isValidWaypoint(lat, lon, obstacles)) {
            neighbors.push(new GraphNode(lat, lon, current.altitude));
        }
    }

    // Always include a direct step towards goal
    const directLat = current.lat + (goal.lat - current.lat) * 0.1;
    const directLon = current.lon + (goal.lon - current.lon) * 0.1;
    if (isValidWaypoint(directLat, directLon, obstacles)) {
        neighbors.push(new GraphNode(directLat, directLon, current.altitude));
    }

    return neighbors;
}

/**
 * Check if waypoint is valid (not in obstacle zone)
 */
function isValidWaypoint(lat, lon, obstacles) {
    for (const obstacle of obstacles) {
        const distance = calculateDistance(lat, lon, obstacle.lat, obstacle.lon);
        if (distance < (obstacle.radius || 0.005)) { // 500m default radius
            return false;
        }
    }
    return true;
}

/**
 * Reconstruct path from goal to start
 */
function reconstructPath(cameFrom, current) {
    const path = [{ latitude: current.lat, longitude: current.lon, altitude: current.altitude }];
    
    while (cameFrom.has(current.id)) {
        current = cameFrom.get(current.id);
        path.unshift({ latitude: current.lat, longitude: current.lon, altitude: current.altitude });
    }
    
    return path;
}

/**
 * Calculate total path distance in kilometers
 */
function calculatePathDistance(waypoints) {
    let totalDistance = 0;
    for (let i = 0; i < waypoints.length - 1; i++) {
        totalDistance += calculateDistance(
            waypoints[i].latitude,
            waypoints[i].longitude,
            waypoints[i + 1].latitude,
            waypoints[i + 1].longitude
        );
    }
    return totalDistance;
}

/**
 * Calculate estimated time in seconds (assuming 10 m/s average speed)
 */
function calculatePathTime(waypoints) {
    const distance = calculatePathDistance(waypoints);
    const averageSpeed = 10; // m/s
    return (distance * 1000) / averageSpeed; // Convert km to m
}

/**
 * Calculate estimated energy cost in watt-hours
 */
function calculatePathEnergy(waypoints) {
    const distance = calculatePathDistance(waypoints);
    const energyPerKm = 15; // Wh/km (typical for small drones)
    return distance * energyPerKm;
}

/**
 * Export all algorithms
 */
export const algorithms = {
    'A*': astar,
    'astar': astar,
    'Dijkstra': dijkstra,
    'dijkstra': dijkstra
};

export default {
    astar,
    dijkstra,
    algorithms
};
