# Smart Delivery Drone Path Finder - Simulation

🚁 **Autonomous Flight Simulation** for the Smart Delivery Drone Path Finder with realistic drone dynamics, MAVLink compatibility, and mission execution.

## Features

### 🎮 Autonomous Flight Control
- **Realistic Dynamics**: Speed, altitude, battery, and environmental factors
- **MAVLink Compatibility**: Ready for real UAV hardware integration
- **Mission Execution**: Automated waypoint navigation
- **Telemetry Simulation**: Real-time data generation and streaming

### 🛰 Mission Management
- **Path Planning**: Integration with backend pathfinding algorithms
- **Mission Upload**: Load and execute pre-planned missions
- **Obstacle Avoidance**: Dynamic obstacle handling
- **Mission Optimization**: Efficiency improvements

### 📊 Telemetry Simulation
- **Realistic Data**: GPS, battery, speed, altitude, heading
- **Environmental Factors**: Wind, temperature, humidity effects
- **Battery Management**: Power consumption modeling
- **Real-time Streaming**: WebSocket and HTTP API integration

### 🔧 Configuration & Control
- **Multiple Scenarios**: Normal, windy, hot, emergency conditions
- **Interactive Mode**: Real-time command and control
- **Logging**: Comprehensive simulation logging
- **Performance Monitoring**: Resource usage tracking

## Quick Start

### Prerequisites
- Python 3.8+
- Backend server running (optional)
- SITL simulator (optional)

### Installation

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run tests
./test_simulation.sh
```

### Basic Usage

```bash
# Start simulation
python3 run_simulation.py

# Interactive mode
python3 src/simulation_runner.py --interactive

# Load custom mission
python3 src/simulation_runner.py --mission missions/example_mission.json

# Telemetry only
python3 src/telemetry_simulator.py
```

## Architecture

### Core Components

#### FlightController (`src/flight_controller.py`)
- Main autonomous flight controller
- MAVLink vehicle communication
- Mission execution logic
- Real-time telemetry updates

#### MissionManager (`src/mission_manager.py`)
- Mission planning and coordination
- Backend API integration
- Mission file management
- Execution control

#### TelemetrySimulator (`src/telemetry_simulator.py`)
- Realistic telemetry data generation
- Environmental factor simulation
- Battery and power modeling
- Real-time data streaming

#### SimulationRunner (`src/simulation_runner.py`)
- Main simulation coordinator
- Interactive command interface
- Configuration management
- Component orchestration

## Configuration

### Simulation Config (`config/simulation_config.json`)

```json
{
  "connection_string": "tcp:127.0.0.1:5760",
  "backend_url": "http://localhost:8080",
  "websocket_url": "ws://localhost:8080/ws/telemetry",
  "update_rate": 1.0,
  "simulation_speed": 1.0,
  "start_lat": 19.0760,
  "start_lon": 72.8777,
  "start_alt": 50.0,
  "max_speed": 15.0,
  "min_speed": 5.0,
  "cruise_speed": 10.0,
  "battery_drain_rate": 0.1
}
```

### Mission Format (`missions/example_mission.json`)

```json
{
  "id": "example_mission_001",
  "name": "Mumbai Delivery Route",
  "waypoints": [
    {
      "latitude": 19.0760,
      "longitude": 72.8777,
      "altitude": 50.0,
      "speed": 10.0,
      "loiter_time": 0.0,
      "radius": 5.0
    }
  ],
  "algorithm": "A*",
  "status": "planned"
}
```

## Drone Dynamics

### Speed Control
- **Range**: 5-15 m/s (adjustable)
- **Acceleration**: 2 m/s²
- **Wind Effects**: Realistic wind resistance
- **Speed Variation**: ±10% for realism

### Altitude Management
- **Range**: 10-120 meters
- **Variation**: ±5 meters for realism
- **Climb Rate**: Gradual altitude changes
- **Safety Limits**: Configurable min/max altitudes

### Battery Simulation
- **Drain Rate**: Proportional to distance traveled
- **Environmental Factors**: Wind, temperature effects
- **Low Battery**: Automatic RTL at 20%
- **Power Management**: Realistic consumption modeling

### Environmental Factors
- **Wind**: Speed and direction effects
- **Temperature**: Battery and performance impact
- **Humidity**: Environmental realism
- **GPS Accuracy**: Signal strength simulation

## Mission Execution

### Mission Planning
```python
# Plan mission using backend API
mission = await mission_manager.plan_mission(
    start_lat=19.0760,
    start_lon=72.8777,
    end_lat=19.0820,
    end_lon=72.8820,
    algorithm="A*"
)
```

### Mission Execution
```python
# Execute mission
await mission_manager.execute_mission(flight_controller)

# Control mission
await mission_manager.pause_mission(flight_controller)
await mission_manager.resume_mission(flight_controller)
await mission_manager.abort_mission(flight_controller)
```

### Interactive Commands
- `status` - Show simulation status
- `pause` - Pause mission
- `resume` - Resume mission
- `rtl` - Return to launch
- `emergency` - Emergency stop
- `help` - Show commands

## MAVLink Integration

### Vehicle Connection
```python
# Connect to SITL or real vehicle
controller = AutonomousFlightController(config)
await controller.connect_to_vehicle()

# Set up callbacks
controller.add_telemetry_callback(callback_function)
```

### Mission Upload
```python
# Upload waypoints to vehicle
await controller.upload_mission(waypoints)

# Start mission
await controller.start_mission()
```

### Flight Control
```python
# Control flight modes
controller.set_mode(FlightMode.MISSION)
controller.set_mode(FlightMode.RETURN_TO_LAUNCH)
controller.set_mode(FlightMode.LANDING)
```

## Telemetry Data

### Real-time Updates
```python
# Telemetry data structure
telemetry = {
    "lat": 19.0760,
    "lon": 72.8777,
    "altitude": 50.0,
    "speed": 10.0,
    "heading": 45.0,
    "vertical_speed": 2.1,
    "battery": 86,
    "status": "Flying",
    "flight_time": 125.5,
    "distance_traveled": 1250.0,
    "waypoint_index": 3,
    "timestamp": 1703123456789,
    "sequence": 1234
}
```

### Environmental Data
```python
# Additional simulation data
{
    "gps_accuracy": 1.0,
    "signal_strength": 100,
    "temperature": 25.0,
    "humidity": 60.0,
    "wind_speed": 2.0,
    "wind_direction": 45.0
}
```

## Simulation Scenarios

### Normal Conditions
- Wind: 2 m/s
- Temperature: 25°C
- Humidity: 60%
- Battery drain: 0.1%/m

### Windy Conditions
- Wind: 8 m/s
- Temperature: 22°C
- Humidity: 70%
- Battery drain: 0.15%/m

### Hot Conditions
- Wind: 1 m/s
- Temperature: 35°C
- Humidity: 80%
- Battery drain: 0.12%/m

### Emergency Conditions
- Wind: 5 m/s
- Temperature: 28°C
- Humidity: 65%
- Battery drain: 0.2%/m

## Performance

### Telemetry Rate
- **Default**: 1 Hz (configurable 0.1-10 Hz)
- **Latency**: < 10ms
- **Data Size**: ~300 bytes per update

### Resource Usage
- **CPU**: < 5% (single core)
- **Memory**: < 50MB
- **Network**: < 1KB/s

### Scalability
- **Multiple Drones**: Supported
- **Concurrent Missions**: Up to 10
- **Real-time Updates**: 100+ Hz possible

## Integration

### Backend Integration
- **REST API**: Pathfinding and mission data
- **WebSocket**: Real-time telemetry streaming
- **Health Checks**: Connection monitoring

### Frontend Integration
- **Real-time Display**: Live telemetry updates
- **Mission Control**: Interactive mission management
- **Status Monitoring**: Comprehensive dashboard

### Hardware Integration
- **MAVLink**: Real UAV compatibility
- **SITL**: ArduPilot/PX4 simulation
- **Serial**: Direct hardware connection

## Development

### Running Tests
```bash
# Run all tests
./test_simulation.sh

# Test individual components
python3 -c "from src.flight_controller import AutonomousFlightController; print('OK')"
python3 -c "from src.mission_manager import MissionManager; print('OK')"
python3 -c "from src.telemetry_simulator import TelemetrySimulator; print('OK')"
```

### Debugging
```bash
# Enable debug logging
python3 src/simulation_runner.py --log-level DEBUG

# Run with verbose output
python3 run_simulation.py 2>&1 | tee simulation.log
```

### Custom Scenarios
```python
# Create custom simulation scenario
config = {
    "wind_speed": 5.0,
    "temperature": 30.0,
    "battery_drain_rate": 0.15
}
simulator = TelemetrySimulator(config)
```

## Troubleshooting

### Common Issues
1. **Backend Connection Failed**: Start backend server first
2. **SITL Connection Failed**: Check SITL is running on port 5760
3. **Mission Upload Failed**: Verify waypoint format
4. **Telemetry Not Updating**: Check WebSocket connection

### Debug Commands
```bash
# Check backend status
curl http://localhost:8080/health

# Test WebSocket
wscat -c ws://localhost:8080/ws/telemetry

# Check SITL
telnet 127.0.0.1 5760
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- GitHub Issues: [Report bugs and feature requests](https://github.com/smart-delivery/drone-pathfinder-simulation/issues)
- Documentation: [Full documentation](https://github.com/smart-delivery/drone-pathfinder-simulation/wiki)

---

**Built for realistic drone simulation and real hardware integration** 🚁✨
