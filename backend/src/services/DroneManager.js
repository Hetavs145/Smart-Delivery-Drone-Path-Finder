/**
 * Drone Manager Service
 * Manages drone instances and user bindings
 */

import { DroneFactory } from '../adapters/DroneFactory.js';

export class DroneManager {
    constructor() {
        this.drones = new Map(); // droneId -> adapter instance
        this.bindings = new Map(); // userId -> droneId
    }

    /**
     * Initialize simulated drones
     */
    initializeSimulatedDrones(count = 5) {
        console.log(`Initializing ${count} simulated drones...`);
        
        for (let i = 1; i <= count; i++) {
            const droneId = `sim-drone-${i}`;
            const drone = DroneFactory.createDrone(droneId, {
                name: `Simulator Drone ${i}`,
                type: 'QUADCOPTER',
                startLat: 19.0760 + (Math.random() - 0.5) * 0.01,
                startLon: 72.8777 + (Math.random() - 0.5) * 0.01
            });
            this.drones.set(droneId, drone);
        }
        
        console.log(`✅ Initialized ${count} simulated drones`);
    }

    /**
     * Scan for available (unbound) drones
     */
    async scanDrones() {
        const available = [];
        
        for (const [id, drone] of this.drones) {
            if (!this.isDroneBound(id)) {
                const info = drone.getInfo();
                const status = await drone.getStatus().catch(() => ({ connected: false }));
                
                available.push({
                    id,
                    ...info,
                    status: status.connected ? 'available' : 'offline'
                });
            }
        }
        
        return available;
    }

    /**
     * Bind drone to user
     */
    async bindDrone(userId, droneId) {
        // Check if user already has a bound drone
        if (this.bindings.has(userId)) {
            throw new Error('User already has a bound drone');
        }

        // Check if drone exists
        if (!this.drones.has(droneId)) {
            throw new Error('Drone not found');
        }

        // Check if drone is already bound
        if (this.isDroneBound(droneId)) {
            throw new Error('Drone is already bound to another user');
        }

        // Bind drone
        this.bindings.set(userId, droneId);
        console.log(`✅ Bound drone ${droneId} to user ${userId}`);
        
        return true;
    }

    /**
     * Unbind user's drone
     */
    async unbindDrone(userId) {
        if (!this.bindings.has(userId)) {
            throw new Error('No active drone binding found');
        }

        const droneId = this.bindings.get(userId);
        this.bindings.delete(userId);
        
        console.log(`✅ Unbound drone ${droneId} from user ${userId}`);
        return true;
    }

    /**
     * Get drone adapter for user
     */
    getDroneForUser(userId) {
        const droneId = this.bindings.get(userId);
        if (!droneId) return null;
        return this.drones.get(droneId);
    }

    /**
     * Get drone ID for user
     */
    getDroneIdForUser(userId) {
        return this.bindings.get(userId) || null;
    }

    /**
     * Check if drone is bound
     */
    isDroneBound(droneId) {
        return Array.from(this.bindings.values()).includes(droneId);
    }

    /**
     * Get drone by ID
     */
    getDroneById(droneId) {
        return this.drones.get(droneId);
    }

    /**
     * Get all drones
     */
    getAllDrones() {
        return Array.from(this.drones.entries()).map(([id, drone]) => ({
            id,
            ...drone.getInfo()
        }));
    }

    /**
     * Get binding info
     */
    getBindingInfo(userId) {
        const droneId = this.bindings.get(userId);
        if (!droneId) return null;

        const drone = this.drones.get(droneId);
        if (!drone) return null;

        return {
            droneId,
            ...drone.getInfo()
        };
    }
}

export default DroneManager;
