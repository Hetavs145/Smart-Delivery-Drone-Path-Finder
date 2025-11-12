/**
 * Smart Delivery Drone Path Finder - Node.js Backend Server
 * DAA Project: A* and Dijkstra's Algorithm Implementation
 * 
 * This server provides REST API and WebSocket endpoints for drone pathfinding
 */

import express from 'express';
import cors from 'cors';
import { WebSocketServer } from 'ws';
import { createServer } from 'http';
import dotenv from 'dotenv';
import { algorithms } from './algorithms/pathfinding.js';
import { TelemetryManager } from './telemetry/telemetry-manager.js';
import { DroneManager } from './services/DroneManager.js';
import droneRoutes, { setDroneManager } from './routes/drones.js';
import flightRoutes, { setDroneManager as setFlightDroneManager } from './routes/flight.js';

dotenv.config();

const app = express();
const PORT = process.env.PORT || 8080;

// Middleware
app.use(cors({
    origin: process.env.CORS_ORIGINS?.split(',') || ['http://localhost:3000'],
    credentials: true
}));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Initialize managers
const telemetryManager = new TelemetryManager();
const droneManager = new DroneManager();

// Initialize simulated drones
droneManager.initializeSimulatedDrones(5);

// Logging middleware
app.use((req, res, next) => {
    console.log(`${new Date().toISOString()} - ${req.method} ${req.path}`);
    next();
});

/**
 * Health Check Endpoint
 */
app.get('/health', (req, res) => {
    res.json({
        status: 'healthy',
        service: 'Smart Delivery Drone Path Finder',
        version: '1.0.0',
        timestamp: new Date().toISOString()
    });
});

/**
 * Get Available Algorithms
 */
app.get('/algorithms', (req, res) => {
    res.json({
        success: true,
        algorithms: [
            {
                name: 'A*',
                description: 'A* pathfinding algorithm with Haversine heuristic',
                best_for: 'Optimal pathfinding with heuristic guidance',
                time_complexity: 'O((V + E) log V)',
                space_complexity: 'O(V)'
            },
            {
                name: 'Dijkstra',
                description: 'Dijkstra\'s shortest path algorithm',
                best_for: 'Guaranteed shortest path without heuristic',
                time_complexity: 'O((V + E) log V)',
                space_complexity: 'O(V)'
            }
        ]
    });
});

/**
 * Compute Path Endpoint - Cloud Function Integration
 * POST /compute-path
 * Routes to Firebase Cloud Functions for advanced 3D pathfinding
 */
app.post('/compute-path', async (req, res) => {
    try {
        const { start_lat, start_lon, end_lat, end_lon, algorithm, obstacles } = req.body;

        // Validate inputs
        if (!start_lat || !start_lon || !end_lat || !end_lon) {
            return res.status(400).json({
                success: false,
                error: 'Missing required parameters: start_lat, start_lon, end_lat, end_lon'
            });
        }

        // Use Firebase Cloud Functions for pathfinding
        const cloudFunctionUrl = process.env.FIREBASE_FUNCTIONS_URL || 'https://us-central1-drone-hetav.cloudfunctions.net';
        
        try {
            const response = await fetch(`${cloudFunctionUrl}/compute-path`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    start_lat,
                    start_lon,
                    end_lat,
                    end_lon,
                    algorithm: algorithm || 'A*',
                    obstacles: obstacles || []
                })
            });

            if (!response.ok) {
                throw new Error(`Cloud Function error: ${response.status}`);
            }

            const result = await response.json();
            
            // Log metrics
            console.log(`Cloud pathfinding complete:
   - Algorithm: ${result.algorithm}
   - Success: ${result.success}
   - Nodes Explored: ${result.nodes_explored}
   - Computation Time: ${result.computation_time}ms
   - Distance: ${result.total_distance ? result.total_distance.toFixed(2) + ' km' : 'N/A'}
   - Waypoints: ${result.waypoints ? result.waypoints.length : 0}`);

            res.json(result);

        } catch (cloudError) {
            console.warn('Cloud Function unavailable, falling back to local pathfinding:', cloudError.message);
            
            // Fallback to local pathfinding
            const algorithmName = algorithm || 'A*';
            const algorithmFunc = algorithms[algorithmName];

            if (!algorithmFunc) {
                return res.status(400).json({
                    success: false,
                    error: `Unknown algorithm: ${algorithmName}. Use 'A*' or 'Dijkstra'`
                });
            }

            const result = algorithmFunc(
                { lat: start_lat, lon: start_lon },
                { lat: end_lat, lon: end_lon },
                obstacles || []
            );

            res.json(result);
        }

    } catch (error) {
        console.error('Error computing path:', error);
        res.status(500).json({
            success: false,
            error: error.message || 'Internal server error'
        });
    }
});

/**
 * Get Current Telemetry
 * GET /telemetry
 */
app.get('/telemetry', (req, res) => {
    const telemetry = telemetryManager.getCurrentTelemetry();
    res.json({
        success: true,
        data: telemetry
    });
});

/**
 * Get Telemetry Status
 * GET /telemetry/status
 */
app.get('/telemetry/status', (req, res) => {
    const telemetry = telemetryManager.getCurrentTelemetry();
    res.json({
        success: true,
        status: telemetry.status,
        battery: telemetry.battery,
        is_flying: telemetry.status === 'Flying'
    });
});

/**
 * Get Battery Status
 * GET /telemetry/battery
 */
app.get('/telemetry/battery', (req, res) => {
    const telemetry = telemetryManager.getCurrentTelemetry();
    res.json({
        success: true,
        battery: telemetry.battery,
        voltage: (telemetry.battery / 100 * 12.6).toFixed(2),
        status: telemetry.battery > 20 ? 'Good' : 'Low'
    });
});

/**
 * Get GPS Data
 * GET /telemetry/gps
 */
app.get('/telemetry/gps', (req, res) => {
    const telemetry = telemetryManager.getCurrentTelemetry();
    res.json({
        success: true,
        lat: telemetry.lat,
        lon: telemetry.lon,
        altitude: telemetry.altitude,
        accuracy: 1.0
    });
});

/**
 * Get Flight Data
 * GET /telemetry/flight
 */
app.get('/telemetry/flight', (req, res) => {
    const telemetry = telemetryManager.getCurrentTelemetry();
    res.json({
        success: true,
        speed: telemetry.speed,
        heading: telemetry.heading,
        vertical_speed: telemetry.vertical_speed,
        altitude: telemetry.altitude
    });
});

/**
 * Start Mission
 * POST /mission/start
 */
app.post('/mission/start', (req, res) => {
    const { waypoints } = req.body;
    
    if (!waypoints || !Array.isArray(waypoints) || waypoints.length === 0) {
        return res.status(400).json({
            success: false,
            error: 'Missing or invalid waypoints array'
        });
    }

    telemetryManager.startMission(waypoints);
    
    res.json({
        success: true,
        message: 'Mission started',
        waypoint_count: waypoints.length
    });
});

/**
 * Stop Mission
 * POST /mission/stop
 */
app.post('/mission/stop', (req, res) => {
    telemetryManager.stopMission();
    
    res.json({
        success: true,
        message: 'Mission stopped'
    });
});

/**
 * Get Metrics
 * GET /metrics
 */
app.get('/metrics', (req, res) => {
    res.json({
        success: true,
        metrics: {
            uptime: process.uptime(),
            memory: process.memoryUsage(),
            telemetry_updates: telemetryManager.getUpdateCount()
        }
    });
});

// Set drone manager for routes
setDroneManager(droneManager);
setFlightDroneManager(droneManager);

// Mount API routes
app.use('/api/drones', droneRoutes);
app.use('/api/flight', flightRoutes);

// Create HTTP server
const server = createServer(app);

// WebSocket Server for Real-time Telemetry
const wss = new WebSocketServer({ server, path: '/ws/telemetry' });

wss.on('connection', (ws) => {
    console.log('WebSocket client connected');

    // Send telemetry updates every second
    const interval = setInterval(() => {
        if (ws.readyState === ws.OPEN) {
            const telemetry = telemetryManager.getCurrentTelemetry();
            ws.send(JSON.stringify({
                type: 'telemetry',
                ...telemetry
            }));
        }
    }, 1000);

    ws.on('close', () => {
        console.log('WebSocket client disconnected');
        clearInterval(interval);
    });

    ws.on('error', (error) => {
        console.error('WebSocket error:', error);
        clearInterval(interval);
    });
});

// Start server
server.listen(PORT, () => {
    console.log('\n🚁 Smart Delivery Drone Path Finder - Backend Server');
    console.log('====================================================');
    console.log(`🌐 Server running on http://localhost:${PORT}`);
    console.log(`📊 Health check: http://localhost:${PORT}/health`);
    console.log(`🔌 WebSocket: ws://localhost:${PORT}/ws/telemetry`);
    console.log('');
    console.log('🎯 Available Endpoints:');
    console.log('   Pathfinding:');
    console.log('     POST /compute-path - Compute optimal path (A* or Dijkstra)');
    console.log('     GET  /algorithms - List available algorithms');
    console.log('   Drones:');
    console.log('     GET  /api/drones/scan - Scan available drones');
    console.log('     POST /api/drones/bind - Bind drone to user');
    console.log('     POST /api/drones/unbind - Unbind drone');
    console.log('     GET  /api/drones/my-drone - Get user\'s drone');
    console.log('   Flight:');
    console.log('     POST /api/flight/plan - Plan flight path');
    console.log('     POST /api/flight/start - Start mission (auth required)');
    console.log('     POST /api/flight/pause - Pause mission (auth required)');
    console.log('     POST /api/flight/reset - Reset mission (auth required)');
    console.log('     GET  /api/flight/status - Get flight status (auth required)');
    console.log('   Telemetry:');
    console.log('     GET  /telemetry - Current telemetry data');
    console.log('     WebSocket /ws/telemetry - Real-time telemetry stream');
    console.log('   System:');
    console.log('     GET  /health - Health check');
    console.log('     GET  /metrics - Performance metrics');
    console.log('');
    console.log('🧠 DAA Algorithms:');
    console.log('   - A* Algorithm (with Haversine heuristic)');
    console.log('   - Dijkstra\'s Algorithm (guaranteed shortest path)');
    console.log('');
    console.log('✨ Server ready for drone pathfinding!');
    console.log('====================================================\n');

    // Start telemetry simulation
    telemetryManager.startSimulation();
});
