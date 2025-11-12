/**
 * Drone Factory
 * 
 * Creates appropriate drone adapter based on DRONE_MODE environment variable.
 * This is the ONLY place that knows about different adapter types.
 * 
 * Usage:
 *   const drone = DroneFactory.createDrone('drone-001', config);
 * 
 * Switching modes:
 *   Set DRONE_MODE=SIMULATION for simulated drones
 *   Set DRONE_MODE=REAL for real hardware
 * 
 * NO OTHER CODE NEEDS TO CHANGE!
 */

import { SimulatedDroneAdapter } from './SimulatedDroneAdapter.js';
import { RealDroneAdapter } from './RealDroneAdapter.js';

export class DroneFactory {
    /**
     * Create a drone adapter based on configuration
     * 
     * @param {string} droneId - Unique drone identifier
     * @param {object} config - Drone configuration
     * @param {string} config.mode - Override DRONE_MODE (optional)
     * @returns {IDroneAdapter} Drone adapter instance
     */
    static createDrone(droneId, config = {}) {
        const mode = config.mode || process.env.DRONE_MODE || 'SIMULATION';

        console.log(`[DroneFactory] Creating drone ${droneId} in ${mode} mode`);

        switch (mode.toUpperCase()) {
            case 'SIMULATION':
            case 'SIM':
            case 'SITL':
                return new SimulatedDroneAdapter(droneId, config);

            case 'REAL':
            case 'HARDWARE':
            case 'PHYSICAL':
                return new RealDroneAdapter(droneId, config);

            default:
                console.warn(`[DroneFactory] Unknown mode: ${mode}, defaulting to SIMULATION`);
                return new SimulatedDroneAdapter(droneId, config);
        }
    }

    /**
     * Get current drone mode from environment
     * 
     * @returns {string} Current drone mode
     */
    static getCurrentMode() {
        return (process.env.DRONE_MODE || 'SIMULATION').toUpperCase();
    }

    /**
     * Check if currently in simulation mode
     * 
     * @returns {boolean} True if simulation mode
     */
    static isSimulationMode() {
        const mode = this.getCurrentMode();
        return ['SIMULATION', 'SIM', 'SITL'].includes(mode);
    }

    /**
     * Check if currently in real mode
     * 
     * @returns {boolean} True if real mode
     */
    static isRealMode() {
        const mode = this.getCurrentMode();
        return ['REAL', 'HARDWARE', 'PHYSICAL'].includes(mode);
    }

    /**
     * Get adapter capabilities
     * 
     * @returns {object} Capabilities of current adapter mode
     */
    static getCapabilities() {
        if (this.isSimulationMode()) {
            return {
                mode: 'SIMULATION',
                requiresHardware: false,
                supportsMockTelemetry: true,
                supportsCamera: true,
                supportsMAVLink: false,
                safetyChecks: 'MINIMAL'
            };
        } else {
            return {
                mode: 'REAL',
                requiresHardware: true,
                supportsMockTelemetry: false,
                supportsCamera: true,
                supportsMAVLink: true,
                safetyChecks: 'FULL'
            };
        }
    }
}

export default DroneFactory;
