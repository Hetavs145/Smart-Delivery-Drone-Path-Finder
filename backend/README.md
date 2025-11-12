# Smart Delivery Drone Path Finder - Node.js Backend

🚁 **DAA Project**: Design and Analysis of Algorithms  
**Core Focus**: A* and Dijkstra's Algorithm Implementation

## 🎯 Overview

This backend implements **graph-based pathfinding algorithms** for drone navigation:
- **A* Algorithm** with Haversine distance heuristic
- **Dijkstra's Algorithm** for guaranteed shortest path

## 🧠 Algorithmic Core

### A* Algorithm
- **Time Complexity**: O((V + E) log V)
- **Space Complexity**: O(V)
- **Heuristic**: Haversine distance (great-circle distance)
- **Advantages**: Faster with good heuristic, optimal pathfinding

### Dijkstra's Algorithm
- **Time Complexity**: O((V + E) log V)
- **Space Complexity**: O(V)
- **Heuristic**: None (explores uniformly)
- **Advantages**: Guaranteed shortest path, no heuristic needed

## 🚀 Quick Start

### Installation
```bash
cd backend-node
npm install
```

### Run Server
```bash
npm start
# or for development with auto-reload
npm run dev
```

### Test Algorithms
```bash
npm test
```

## 📡 API Endpoints

### Pathfinding

#### Compute Path (Core Algorithm)
```http
POST /compute-path
Content-Type: application/json

{
  "start_lat": 19.0760,
  "start_lon": 72.8777,
  "end_lat": 19.0820,
  "end_lon": 72.8820,
  "algorithm": "A*"  // or "Dijkstra"
}
```

Response:
```json
{
  "success": true,
  "waypoints": [
    {"latitude": 19.0760, "longitude": 72.8777, "altitude": 50},
    ...
  ],
  "algorithm_used": "A*",
  "nodes_explored": 42,
  "computation_time": 15,
  "total_distance": 0.67,
  "total_time": 67,
  "total_energy": 10.05,
  "eta": 67
}
```

#### Get Available Algorithms
```http
GET /algorithms
```

### Telemetry

#### Get Current Telemetry
```http
GET /telemetry
```

Response:
```json
{
  "success": true,
  "data": {
    "lat": 19.0760,
    "lon": 72.8777,
    "altitude": 50.0,
    "speed": 10.0,
    "heading": 45.0,
    "battery": 86,
    "status": "Flying",
    "timestamp": 1703123456789
  }
}
```

#### WebSocket Telemetry Stream
```javascript
const ws = new WebSocket('ws://localhost:8080/ws/telemetry');

ws.onmessage = (event) => {
  const telemetry = JSON.parse(event.data);
  console.log('Telemetry:', telemetry);
};
```

### Mission Control

#### Start Mission
```http
POST /mission/start
Content-Type: application/json

{
  "waypoints": [
    {"latitude": 19.0760, "longitude": 72.8777, "altitude": 50},
    {"latitude": 19.0820, "longitude": 72.8820, "altitude": 60}
  ]
}
```

#### Stop Mission
```http
POST /mission/stop
```

### System

#### Health Check
```http
GET /health
```

#### Metrics
```http
GET /metrics
```

## 🔬 Algorithm Details

### Graph Representation
```
Nodes: GPS waypoints (lat, lon, altitude)
Edges: Routes with distance weights
Weight: Haversine distance in kilometers
```

### A* Heuristic Function
```javascript
h(n) = Haversine_Distance(current_node, goal_node)
```

### Priority Queue
Custom implementation for efficient node exploration:
```javascript
f(n) = g(n) + h(n)
// g(n) = actual cost from start
// h(n) = heuristic cost to goal
```

## 📊 Performance Metrics

The backend logs:
- **Nodes Explored**: Number of graph nodes examined
- **Computation Time**: Algorithm execution time (ms)
- **Path Distance**: Total route distance (km)
- **Path Time**: Estimated flight time (seconds)
- **Energy Cost**: Estimated energy consumption (Wh)

## 🔧 Configuration

Edit `src/server.js`:
```javascript
const PORT = process.env.PORT || 8080;
const TELEMETRY_UPDATE_RATE = 1000; // ms
const DRONE_SPEED = 10; // m/s
```

## 🧪 Testing

### Manual API Test
```bash
curl -X POST http://localhost:8080/compute-path \
  -H "Content-Type: application/json" \
  -d '{
    "start_lat": 19.0760,
    "start_lon": 72.8777,
    "end_lat": 19.0820,
    "end_lon": 72.8820,
    "algorithm": "A*"
  }'
```

### WebSocket Test
```bash
npm install -g wscat
wscat -c ws://localhost:8080/ws/telemetry
```

## 📁 Project Structure

```
backend-node/
├── src/
│   ├── server.js              # Main Express server
│   ├── algorithms/
│   │   └── pathfinding.js     # A* and Dijkstra implementations
│   ├── telemetry/
│   │   └── telemetry-manager.js  # Telemetry simulation
│   └── utils/
│       └── gps-utils.js       # GPS calculations (Haversine)
├── package.json
└── README.md
```

## 🎓 DAA Concepts Demonstrated

1. **Graph Algorithms**: A* and Dijkstra's shortest path
2. **Heuristic Functions**: Haversine distance for A*
3. **Priority Queues**: Efficient node selection
4. **Time/Space Complexity**: O((V+E) log V) analysis
5. **Greedy Best-First Search**: A* optimization
6. **Dynamic Programming**: Path reconstruction

## 🚁 Integration with Simulation

The backend integrates with:
- **Python Simulation** (`/simulation/`) via REST API
- **React Frontend** (`/frontend-react/`) via REST + WebSocket
- **Real Drones** (future) via MAVLink compatibility

## ⚡ Features

- ✅ **A* Algorithm** with optimized heuristic
- ✅ **Dijkstra's Algorithm** for guaranteed shortest path
- ✅ **Real-time Telemetry** via WebSocket
- ✅ **Mission Management** with waypoint execution
- ✅ **Performance Metrics** for algorithm analysis
- ✅ **CORS Enabled** for frontend integration
- ✅ **Health Monitoring** and system metrics

## 🔄 Future Enhancements

- Firebase/Firestore integration for data persistence
- Advanced obstacles and no-fly zones
- Dynamic path re-planning
- Multi-drone coordination
- Weather-aware pathfinding

## 📝 License

MIT License - DAA Project

---

**Built for realistic drone pathfinding with focus on algorithmic efficiency** 🚁✨
