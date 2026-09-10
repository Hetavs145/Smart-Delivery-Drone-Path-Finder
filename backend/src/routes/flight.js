/**
 * Flight Routes
 * Endpoints for mission planning and execution
 */

import express from 'express';
import { authMiddleware } from '../middleware/auth.js';
import { algorithms } from '../algorithms/pathfinding.js';

const router = express.Router();
let droneManager = null;

export function setDroneManager(manager) {
    droneManager = manager;
}

/**
 * POST /api/flight/plan
 * Compute optimal path using A* or Dijkstra
 */
router.post('/plan', async (req, res) => {
    try {
        const { start_lat, start_lon, end_lat, end_lon, algorithm, obstacles } = req.body;

        // Validate inputs
        if (!start_lat || !start_lon || !end_lat || !end_lon) {
            return res.status(400).json({
                success: false,
                error: 'Missing required parameters'
            });
        }

        const algorithmFunc = algorithms[algorithm || 'A*'];
        if (!algorithmFunc) {
            return res.status(400).json({
                success: false,
                error: `Unknown algorithm: ${algorithm}`
            });
        }

        console.log(`Planning flight using ${algorithm || 'A*'} from (${start_lat}, ${start_lon}) to (${end_lat}, ${end_lon})`);

        const result = algorithmFunc(
            { lat: start_lat, lon: start_lon },
            { lat: end_lat, lon: end_lon },
            Array.isArray(obstacles) ? obstacles : []
        );

        res.json(result);
    } catch (error) {
        console.error('Plan flight error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * POST /api/flight/start
 * Start drone mission with computed waypoints
 */
router.post('/start', authMiddleware, async (req, res) => {
    try {
        const { waypoints } = req.body;
        const userId = req.user.uid;

        if (!waypoints || !Array.isArray(waypoints) || waypoints.length === 0) {
            return res.status(400).json({
                success: false,
                error: 'Waypoints array is required'
            });
        }

        if (!droneManager) {
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        const drone = droneManager.getDroneForUser(userId);
        if (!drone) {
            return res.status(404).json({
                success: false,
                error: 'No drone bound to user'
            });
        }

        console.log(`Starting mission for user ${userId} with ${waypoints.length} waypoints`);

        await drone.connect();
        await drone.uploadWaypoints(waypoints);
        await drone.start();

        res.json({
            success: true,
            message: 'Mission started successfully',
            droneId: droneManager.getDroneIdForUser(userId),
            waypointCount: waypoints.length
        });
    } catch (error) {
        console.error('Start flight error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * POST /api/flight/pause
 * Pause current mission
 */
router.post('/pause', authMiddleware, async (req, res) => {
    try {
        const userId = req.user.uid;

        if (!droneManager) {
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        const drone = droneManager.getDroneForUser(userId);
        if (!drone) {
            return res.status(404).json({
                success: false,
                error: 'No drone bound'
            });
        }

        await drone.pause();

        res.json({
            success: true,
            message: 'Mission paused'
        });
    } catch (error) {
        console.error('Pause flight error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * POST /api/flight/reset
 * Reset mission and return to start
 */
router.post('/reset', authMiddleware, async (req, res) => {
    try {
        const userId = req.user.uid;

        if (!droneManager) {
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        const drone = droneManager.getDroneForUser(userId);
        if (!drone) {
            return res.status(404).json({
                success: false,
                error: 'No drone bound'
            });
        }

        await drone.reset();

        res.json({
            success: true,
            message: 'Mission reset'
        });
    } catch (error) {
        console.error('Reset flight error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * POST /api/flight/emergency-stop
 * Emergency stop for drone
 */
router.post('/emergency-stop', authMiddleware, async (req, res) => {
    try {
        const userId = req.user.uid;

        if (!droneManager) {
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        const drone = droneManager.getDroneForUser(userId);
        if (!drone) {
            return res.status(404).json({
                success: false,
                error: 'No drone bound'
            });
        }

        await drone.emergencyStop();

        res.json({
            success: true,
            message: 'Emergency stop activated'
        });
    } catch (error) {
        console.error('Emergency stop error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

/**
 * GET /api/flight/status
 * Get current flight status
 */
router.get('/status', authMiddleware, async (req, res) => {
    try {
        const userId = req.user.uid;

        if (!droneManager) {
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        const drone = droneManager.getDroneForUser(userId);
        if (!drone) {
            return res.status(404).json({
                success: false,
                error: 'No drone bound'
            });
        }

        const status = await drone.getStatus();

        res.json({
            success: true,
            status
        });
    } catch (error) {
        console.error('Get flight status error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

export default router;
