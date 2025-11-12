/**
 * Drone Abstraction Layer - Interface
 * 
 * This interface ensures both simulated and real drones
 * share identical API surfaces. No frontend or route changes
 * needed when switching between simulation and real hardware.
 */

export class IDroneAdapter {
    /**
     * Connect to drone
     * @returns {Promise<boolean>} Connection success
     */
    async connect() {
        throw new Error('connect() must be implemented');
    }

    /**
     * Disconnect from drone
     * @returns {Promise<boolean>} Disconnection success
     */
    async disconnect() {
        throw new Error('disconnect() must be implemented');
    }

    /**
     * Upload waypoints to drone
     * @param {Array} waypoints - Array of {latitude, longitude, altitude}
     * @returns {Promise<boolean>} Upload success
     */
    async uploadWaypoints(waypoints) {
        throw new Error('uploadWaypoints() must be implemented');
    }

    /**
     * Start mission execution
     * @returns {Promise<boolean>} Start success
     */
    async start() {
        throw new Error('start() must be implemented');
    }

    /**
     * Pause mission
     * @returns {Promise<boolean>} Pause success
     */
    async pause() {
        throw new Error('pause() must be implemented');
    }

    /**
     * Reset/stop mission and return to start
     * @returns {Promise<boolean>} Reset success
     */
    async reset() {
        throw new Error('reset() must be implemented');
    }

    /**
     * Register telemetry callback
     * @param {Function} callback - Called with telemetry data
     */
    onTelemetry(callback) {
        throw new Error('onTelemetry() must be implemented');
    }

    /**
     * Get current drone status
     * @returns {Promise<Object>} Drone status
     */
    async getStatus() {
        throw new Error('getStatus() must be implemented');
    }

    /**
     * Get drone info (name, type, capabilities)
     * @returns {Object} Drone information
     */
    getInfo() {
        throw new Error('getInfo() must be implemented');
    }

    /**
     * Emergency stop
     * @returns {Promise<boolean>} Stop success
     */
    async emergencyStop() {
        throw new Error('emergencyStop() must be implemented');
    }
}

/**
 * Standard Telemetry Schema
 * All adapters must emit telemetry in this format
 */
export const TelemetrySchema = {
    droneId: 'string',
    timestamp: 'number',
    position: {
        latitude: 'number',
        longitude: 'number',
        altitude: 'number'
    },
    orientation: {
        pitch: 'number',
        roll: 'number',
        yaw: 'number'
    },
    velocity: {
        vx: 'number',  // m/s
        vy: 'number',
        vz: 'number',
        speed: 'number'  // Total speed
    },
    battery: {
        percentage: 'number',
        voltage: 'number',
        current: 'number'
    },
    status: 'string',  // IDLE, ARMED, FLYING, PAUSED, RETURNING, ERROR
    heading: 'number',  // Compass heading (0-360)
    satellites: 'number',
    signalStrength: 'number',
    waypoint: {
        current: 'number',
        total: 'number'
    },
    flightTime: 'number',  // seconds
    distanceTraveled: 'number'  // meters
};

export default IDroneAdapter;
