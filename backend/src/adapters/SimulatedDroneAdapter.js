/**
 * Simulated Drone Adapter
 * 
 * Implements IDroneAdapter for simulated drones (SITL/Gazebo/AirSim)
 * Provides realistic telemetry without requiring physical hardware
 */

import { IDroneAdapter } from './IDroneAdapter.js';

export class SimulatedDroneAdapter extends IDroneAdapter {
    constructor(droneId, config = {}) {
        super();
        this.droneId = droneId;
        this.config = {
            name: config.name || `Sim-Drone-${droneId}`,
            type: config.type || 'QUADCOPTER',
            updateRate: config.updateRate || 1000, // ms
            speed: config.speed || 10, // m/s
            ...config
        };

        this.state = {
            connected: false,
            armed: false,
            flying: false,
            paused: false,
            waypoints: [],
            currentWaypointIndex: 0,
            position: {
                latitude: config.startLat || 19.0760,
                longitude: config.startLon || 72.8777,
                altitude: config.startAlt || 0
            },
            battery: 100,
            flightTime: 0,
            distanceTraveled: 0
        };

        this.telemetryCallbacks = [];
        this.telemetryInterval = null;
        this.missionInterval = null;
    }

    async connect() {
        console.log(`[${this.droneId}] Connecting to simulated drone...`);
        
        // Simulate connection delay
        await this.delay(500);
        
        this.state.connected = true;
        console.log(`[${this.droneId}] Connected successfully`);
        
        // Start telemetry broadcast
        this.startTelemetryBroadcast();
        
        return true;
    }

    async disconnect() {
        console.log(`[${this.droneId}] Disconnecting...`);
        
        this.stopTelemetryBroadcast();
        this.stopMission();
        
        this.state.connected = false;
        this.state.armed = false;
        this.state.flying = false;
        
        return true;
    }

    async uploadWaypoints(waypoints) {
        if (!this.state.connected) {
            throw new Error('Drone not connected');
        }

        console.log(`[${this.droneId}] Uploading ${waypoints.length} waypoints`);
        
        this.state.waypoints = waypoints.map(wp => ({
            latitude: wp.latitude,
            longitude: wp.longitude,
            altitude: wp.altitude || 50
        }));
        
        this.state.currentWaypointIndex = 0;
        
        await this.delay(200);
        
        console.log(`[${this.droneId}] Waypoints uploaded successfully`);
        return true;
    }

    async start() {
        if (!this.state.connected) {
            throw new Error('Drone not connected');
        }

        if (this.state.waypoints.length === 0) {
            throw new Error('No waypoints uploaded');
        }

        console.log(`[${this.droneId}] Starting mission`);
        
        this.state.armed = true;
        this.state.flying = true;
        this.state.paused = false;
        
        // Set initial position to first waypoint
        if (this.state.currentWaypointIndex === 0) {
            this.state.position = { ...this.state.waypoints[0] };
        }
        
        this.startMission();
        
        return true;
    }

    async pause() {
        if (!this.state.flying) {
            return false;
        }

        console.log(`[${this.droneId}] Pausing mission`);
        
        this.state.paused = true;
        this.stopMission();
        
        return true;
    }

    async reset() {
        console.log(`[${this.droneId}] Resetting mission`);
        
        this.stopMission();
        
        this.state.armed = false;
        this.state.flying = false;
        this.state.paused = false;
        this.state.currentWaypointIndex = 0;
        this.state.flightTime = 0;
        this.state.distanceTraveled = 0;
        this.state.battery = 100;
        
        // Return to start position
        if (this.state.waypoints.length > 0) {
            this.state.position = { ...this.state.waypoints[0] };
        }
        
        return true;
    }

    onTelemetry(callback) {
        this.telemetryCallbacks.push(callback);
    }

    async getStatus() {
        return {
            connected: this.state.connected,
            armed: this.state.armed,
            flying: this.state.flying,
            paused: this.state.paused,
            waypointCount: this.state.waypoints.length,
            currentWaypoint: this.state.currentWaypointIndex,
            battery: this.state.battery,
            position: this.state.position
        };
    }

    getInfo() {
        return {
            id: this.droneId,
            name: this.config.name,
            type: this.config.type,
            mode: 'SIMULATION',
            capabilities: {
                maxSpeed: 15,
                maxAltitude: 120,
                batteryCapacity: 5000,
                camera: true,
                gps: true
            }
        };
    }

    async emergencyStop() {
        console.log(`[${this.droneId}] EMERGENCY STOP`);
        
        this.stopMission();
        
        this.state.flying = false;
        this.state.armed = false;
        
        return true;
    }

    // Internal methods

    startTelemetryBroadcast() {
        if (this.telemetryInterval) {
            clearInterval(this.telemetryInterval);
        }

        this.telemetryInterval = setInterval(() => {
            const telemetry = this.generateTelemetry();
            this.emitTelemetry(telemetry);
        }, this.config.updateRate);
    }

    stopTelemetryBroadcast() {
        if (this.telemetryInterval) {
            clearInterval(this.telemetryInterval);
            this.telemetryInterval = null;
        }
    }

    startMission() {
        if (this.missionInterval) {
            clearInterval(this.missionInterval);
        }

        this.missionInterval = setInterval(() => {
            this.updateMissionProgress();
        }, this.config.updateRate);
    }

    stopMission() {
        if (this.missionInterval) {
            clearInterval(this.missionInterval);
            this.missionInterval = null;
        }
    }

    updateMissionProgress() {
        if (!this.state.flying || this.state.paused) {
            return;
        }

        const targetWaypoint = this.state.waypoints[this.state.currentWaypointIndex];
        
        if (!targetWaypoint) {
            // Mission complete
            console.log(`[${this.droneId}] Mission complete`);
            this.state.flying = false;
            this.stopMission();
            return;
        }

        // Calculate distance to target
        const distance = this.calculateDistance(
            this.state.position.latitude,
            this.state.position.longitude,
            targetWaypoint.latitude,
            targetWaypoint.longitude
        );

        // If close to waypoint, move to next
        if (distance < 0.00001) { // ~1 meter
            this.state.currentWaypointIndex++;
            console.log(`[${this.droneId}] Reached waypoint ${this.state.currentWaypointIndex}/${this.state.waypoints.length}`);
            return;
        }

        // Move towards target
        const stepSize = this.config.speed / 111320; // Convert m/s to degrees
        const latDiff = targetWaypoint.latitude - this.state.position.latitude;
        const lonDiff = targetWaypoint.longitude - this.state.position.longitude;
        const altDiff = targetWaypoint.altitude - this.state.position.altitude;

        const magnitude = Math.sqrt(latDiff * latDiff + lonDiff * lonDiff);
        
        if (magnitude > 0) {
            this.state.position.latitude += (latDiff / magnitude) * stepSize;
            this.state.position.longitude += (lonDiff / magnitude) * stepSize;
            this.state.position.altitude += altDiff * 0.1;
        }

        // Update flight time and battery
        this.state.flightTime += this.config.updateRate / 1000;
        this.state.battery = Math.max(0, this.state.battery - 0.1);
        this.state.distanceTraveled += distance * 111320; // Convert to meters

        // Add realistic variations
        this.state.position.latitude += (Math.random() - 0.5) * 0.00001;
        this.state.position.longitude += (Math.random() - 0.5) * 0.00001;
    }

    generateTelemetry() {
        const status = this.getStatusString();
        
        return {
            droneId: this.droneId,
            timestamp: Date.now(),
            position: {
                latitude: this.state.position.latitude,
                longitude: this.state.position.longitude,
                altitude: this.state.position.altitude
            },
            orientation: {
                pitch: (Math.random() - 0.5) * 5,
                roll: (Math.random() - 0.5) * 5,
                yaw: Math.random() * 360
            },
            velocity: {
                vx: this.state.flying ? (Math.random() - 0.5) * 2 : 0,
                vy: this.state.flying ? (Math.random() - 0.5) * 2 : 0,
                vz: this.state.flying ? (Math.random() - 0.5) * 1 : 0,
                speed: this.state.flying ? this.config.speed + (Math.random() - 0.5) * 2 : 0
            },
            battery: {
                percentage: this.state.battery,
                voltage: (this.state.battery / 100) * 12.6,
                current: this.state.flying ? 15 + Math.random() * 5 : 0.1
            },
            status: status,
            heading: Math.random() * 360,
            satellites: 12 + Math.floor(Math.random() * 4),
            signalStrength: 85 + Math.floor(Math.random() * 15),
            waypoint: {
                current: this.state.currentWaypointIndex,
                total: this.state.waypoints.length
            },
            flightTime: this.state.flightTime,
            distanceTraveled: this.state.distanceTraveled
        };
    }

    getStatusString() {
        if (!this.state.connected) return 'DISCONNECTED';
        if (!this.state.armed) return 'IDLE';
        if (this.state.paused) return 'PAUSED';
        if (this.state.flying) return 'FLYING';
        if (this.state.armed) return 'ARMED';
        return 'IDLE';
    }

    emitTelemetry(telemetry) {
        this.telemetryCallbacks.forEach(callback => {
            try {
                callback(telemetry);
            } catch (error) {
                console.error(`[${this.droneId}] Telemetry callback error:`, error);
            }
        });
    }

    calculateDistance(lat1, lon1, lat2, lon2) {
        const R = 6371; // Earth's radius in km
        const dLat = (lat2 - lat1) * Math.PI / 180;
        const dLon = (lon2 - lon1) * Math.PI / 180;

        const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
                  Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
                  Math.sin(dLon / 2) * Math.sin(dLon / 2);

        const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
        return R * c;
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

export default SimulatedDroneAdapter;
