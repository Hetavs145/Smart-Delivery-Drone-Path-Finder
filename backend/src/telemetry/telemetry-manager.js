/**
 * Telemetry Manager for Drone Simulation
 * Simulates realistic drone telemetry data
 */

export class TelemetryManager {
    constructor() {
        this.telemetry = {
            lat: 19.0760,
            lon: 72.8777,
            altitude: 50.0,
            speed: 0.0,
            heading: 0.0,
            vertical_speed: 0.0,
            battery: 100,
            status: 'Idle',
            flight_time: 0,
            distance_traveled: 0,
            waypoint_index: 0,
            timestamp: Date.now(),
            sequence: 0
        };

        this.mission = {
            active: false,
            waypoints: [],
            currentWaypointIndex: 0
        };

        this.updateCount = 0;
        this.simulationInterval = null;
    }

    /**
     * Get current telemetry data
     */
    getCurrentTelemetry() {
        return { ...this.telemetry };
    }

    /**
     * Start mission with waypoints
     */
    startMission(waypoints) {
        this.mission.active = true;
        this.mission.waypoints = waypoints;
        this.mission.currentWaypointIndex = 0;
        
        if (waypoints.length > 0) {
            this.telemetry.lat = waypoints[0].latitude;
            this.telemetry.lon = waypoints[0].longitude;
        }

        this.telemetry.status = 'Flying';
        this.telemetry.battery = 100;
        this.telemetry.flight_time = 0;
        this.telemetry.distance_traveled = 0;
        
        console.log(`Mission started with ${waypoints.length} waypoints`);
    }

    /**
     * Stop mission
     */
    stopMission() {
        this.mission.active = false;
        this.telemetry.status = 'Idle';
        this.telemetry.speed = 0;
        console.log('Mission stopped');
    }

    /**
     * Start telemetry simulation
     */
    startSimulation() {
        if (this.simulationInterval) {
            clearInterval(this.simulationInterval);
        }

        this.simulationInterval = setInterval(() => {
            this.updateTelemetry();
        }, 1000); // Update every second

        console.log('Telemetry simulation started');
    }

    /**
     * Update telemetry data
     */
    updateTelemetry() {
        this.updateCount++;
        this.telemetry.sequence++;
        this.telemetry.timestamp = Date.now();

        // If mission is active, simulate movement
        if (this.mission.active && this.mission.waypoints.length > 0) {
            this.simulateMissionProgress();
        } else {
            // Idle state - small random variations
            this.telemetry.altitude += (Math.random() - 0.5) * 0.5;
            this.telemetry.altitude = Math.max(45, Math.min(55, this.telemetry.altitude));
        }

        // Update flight time
        if (this.telemetry.status === 'Flying') {
            this.telemetry.flight_time++;
        }

        // Update battery (drain based on speed and time)
        if (this.telemetry.status === 'Flying' && this.telemetry.battery > 0) {
            const drainRate = 0.1 + (this.telemetry.speed / 100); // Higher speed = more drain
            this.telemetry.battery = Math.max(0, this.telemetry.battery - drainRate);

            // Auto RTL at low battery
            if (this.telemetry.battery < 20 && this.telemetry.status !== 'Returning') {
                this.telemetry.status = 'Returning';
                console.log('Low battery - returning to base');
            }
        }
    }

    /**
     * Simulate mission progress
     */
    simulateMissionProgress() {
        const currentWaypoint = this.mission.waypoints[this.mission.currentWaypointIndex];
        
        if (!currentWaypoint) {
            this.stopMission();
            return;
        }

        const targetLat = currentWaypoint.latitude;
        const targetLon = currentWaypoint.longitude;
        const targetAlt = currentWaypoint.altitude || 50;

        // Calculate distance to target
        const distance = this.calculateDistance(
            this.telemetry.lat,
            this.telemetry.lon,
            targetLat,
            targetLon
        );

        // If close to waypoint, move to next
        if (distance < 0.0001) { // ~10 meters
            this.mission.currentWaypointIndex++;
            this.telemetry.waypoint_index = this.mission.currentWaypointIndex;

            if (this.mission.currentWaypointIndex >= this.mission.waypoints.length) {
                console.log('Mission complete!');
                this.stopMission();
                return;
            }

            console.log(`Reached waypoint ${this.mission.currentWaypointIndex}/${this.mission.waypoints.length}`);
            return;
        }

        // Move towards target
        const speed = 10; // m/s
        const stepSize = speed / 111320; // Convert to degrees (rough approximation)

        const latDiff = targetLat - this.telemetry.lat;
        const lonDiff = targetLon - this.telemetry.lon;
        const altDiff = targetAlt - this.telemetry.altitude;

        // Normalize direction
        const magnitude = Math.sqrt(latDiff * latDiff + lonDiff * lonDiff);
        
        if (magnitude > 0) {
            this.telemetry.lat += (latDiff / magnitude) * stepSize;
            this.telemetry.lon += (lonDiff / magnitude) * stepSize;
            this.telemetry.altitude += altDiff * 0.1; // Gradual altitude change
        }

        // Update speed and heading
        this.telemetry.speed = speed + (Math.random() - 0.5) * 2;
        this.telemetry.heading = Math.atan2(lonDiff, latDiff) * 180 / Math.PI;
        this.telemetry.heading = (this.telemetry.heading + 360) % 360;

        // Update vertical speed
        this.telemetry.vertical_speed = altDiff * 0.1;

        // Update distance traveled
        this.telemetry.distance_traveled += distance;

        // Add realistic variations
        this.telemetry.lat += (Math.random() - 0.5) * 0.00001;
        this.telemetry.lon += (Math.random() - 0.5) * 0.00001;
    }

    /**
     * Calculate distance between two coordinates (km)
     */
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

    /**
     * Get update count
     */
    getUpdateCount() {
        return this.updateCount;
    }

    /**
     * Stop simulation
     */
    stopSimulation() {
        if (this.simulationInterval) {
            clearInterval(this.simulationInterval);
            this.simulationInterval = null;
        }
        console.log('Telemetry simulation stopped');
    }
}
