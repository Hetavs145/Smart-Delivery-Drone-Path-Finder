/**
 * Drone Routes
 * 
 * Endpoints for drone discovery, binding, and management
 */

import express from 'express';
import { authMiddleware } from '../middleware/auth.js';

const router = express.Router();

// Drone manager will be injected by main server
let droneManager = null;

export function setDroneManager(manager) {
    droneManager = manager;
}

/**
 * GET /api/drones/scan
 * Scan for available (unbound) drones
 */
router.get('/scan', async (req, res) => {
    try {
        if (!droneManager) {
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        const availableDrones = await droneManager.scanDrones();

        res.json({
            success: true,
            drones: availableDrones,
            count: availableDrones.length
        });
    } catch (error) {
        console.error('Scan drones error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to scan drones',
            details: process.env.NODE_ENV === 'development' ? error.message : undefined
        });
    }
});

/**
 * POST /api/drones/bind
 * Bind a drone to the authenticated user
 */
router.post('/bind', authMiddleware, async (req, res) => {
    try {
        console.log('🔍 Bind drone request received');
        console.log('Request body:', req.body);
        console.log('User from auth:', req.user);
        
        const { droneId } = req.body;
        const userId = req.user.uid;

        console.log('DroneId:', droneId);
        console.log('UserId:', userId);

        if (!droneId) {
            console.log('❌ No droneId provided');
            return res.status(400).json({
                success: false,
                error: 'droneId is required'
            });
        }

        if (!droneManager) {
            console.log('❌ Drone manager not available');
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        console.log('✅ Calling droneManager.bindDrone...');
        await droneManager.bindDrone(userId, droneId);
        console.log('✅ Drone bound successfully');

        res.json({
            success: true,
            message: 'Drone bound successfully',
            droneId
        });
    } catch (error) {
        console.error('❌ Bind drone error:', error);
        console.error('Error stack:', error.stack);
        
        if (error.message.includes('already bound')) {
            return res.status(409).json({
                success: false,
                error: error.message
            });
        }

        res.status(500).json({
            success: false,
            error: 'Failed to bind drone',
            details: process.env.NODE_ENV === 'development' ? error.message : undefined
        });
    }
});

/**
 * POST /api/drones/unbind
 * Unbind the user's drone
 */
router.post('/unbind', authMiddleware, async (req, res) => {
    try {
        const userId = req.user.uid;

        if (!droneManager) {
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        await droneManager.unbindDrone(userId);

        res.json({
            success: true,
            message: 'Drone unbound successfully'
        });
    } catch (error) {
        console.error('Unbind drone error:', error);

        if (error.message.includes('No active drone binding')) {
            return res.status(404).json({
                success: false,
                error: 'No active drone binding found'
            });
        }

        res.status(500).json({
            success: false,
            error: 'Failed to unbind drone'
        });
    }
});

/**
 * GET /api/drones/my-drone
 * Get the user's currently bound drone
 */
router.get('/my-drone', authMiddleware, async (req, res) => {
    try {
        const userId = req.user.uid;

        if (!droneManager) {
            return res.status(503).json({
                success: false,
                error: 'Drone manager not available'
            });
        }

        const binding = droneManager.getBindingInfo(userId);

        if (!binding) {
            return res.status(404).json({
                success: false,
                error: 'No drone bound'
            });
        }

        res.json({
            success: true,
            drone: {
                ...binding,
                status: 'Idle',
                battery: 100
            }
        });
    } catch (error) {
        console.error('Get my drone error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to get drone'
        });
    }
});

export default router;