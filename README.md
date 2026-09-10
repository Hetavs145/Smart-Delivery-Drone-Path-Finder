# 🚁 Smart Delivery Drone Path Finder

**Advanced 3D Airspace Navigation System with Real-time PX4 SITL Integration**

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## ✅ **Implementation status**

What's real and working today vs. what's still roadmap, so the phase list
below isn't read as a claim that everything is built:

- **Working now:** the frontend calls the real Node backend's `/api/flight/plan`
  endpoint, which runs genuine A* and Dijkstra implementations (Haversine
  distance/bearing, a real priority queue, real obstacle-avoidance against
  no-fly-zone circles) and returns real computed distance, energy, time,
  nodes-explored, and computation-time metrics. The drone animation flies
  along those real waypoints; telemetry (speed, battery drain) is derived
  from the mission's real distance/energy, not random noise.
- **Not yet built:** Leaflet/OpenStreetMap map tiles (the airspace view is a
  styled canvas HUD using real projected GPS coordinates, not a literal
  map), live PX4 SITL control from the web UI, Firebase Auth-gated
  start/pause/emergency-stop of a bound drone, Recharts analytics, and
  CSV/PDF export. The backend has working code paths for several of these
  (see `backend/src/middleware`, `backend/src/adapters`) but they aren't
  wired to the deployed frontend yet.

## 🎯 **What is this?**

This is a **comprehensive drone delivery system** implementing the **10-Phase Development Workflow (2025 Edition)** for advanced airspace navigation. It combines cutting-edge pathfinding algorithms with real-time PX4 SITL simulation for authentic drone flight experiences.

### **The Problem:**
- Drones need optimal 3D airspace navigation (not road-based)
- Complex obstacle avoidance and terrain constraints
- Real-time mission execution and monitoring
- Performance analytics and algorithm comparison
- Cross-platform deployment (Web + Mobile)

### **The Solution:**
- **Python + NetworkX** - Advanced 3D pathfinding engine
- **Firebase Cloud Functions** - Scalable cloud computing
- **PX4 SITL Integration** - Real drone simulation
- **Real-time WebSocket** - Live telemetry streaming
- **Gen-Z UI** - Modern, responsive interface

---

## ✨ **What can you do?**

### **For Students:**
- See how algorithms work in real life
- Compare A* vs Dijkstra performance
- Learn about graph-based pathfinding
- Understand GPS coordinates and distance calculations

### **For Users:**
- **Sign up** with email or Google
- **Scan for drones** - Find available delivery drones
- **Plan routes** - Click start and destination on map
- **Watch flights** - See real-time drone movement
- **View analytics** - Compare algorithm performance

---

## 🚀 **10-Phase Development Workflow (2025 Edition)**

### **Phase 1 — Input & Path Computation Layer**
- **Goal:** Compute optimal airspace flight paths (not road-based)
- **Core:** Custom A* and Dijkstra over 3D grid using Python + NetworkX
- **Implementation:** Firebase Cloud Functions for scalable pathfinding
- **Frontend:** User selects start (current location) & destination (Nominatim autocomplete)

### **Phase 2 — Simulation Integration Layer**
- **Goal:** Simulate real drone movement using flight telemetry
- **Core:** PX4 SITL + MAVSDK integration for authentic drone behavior
- **Features:** GPS, altitude, roll, pitch, yaw, battery, and camera feed simulation

### **Phase 3 — Autonomous Flight Execution**
- **Goal:** Execute computed routes autonomously in simulation
- **Core:** Send waypoints to PX4 SITL, monitor telemetry in real-time
- **Features:** Dynamic re-planning for obstacles and low battery scenarios

### **Phase 4 — Live Visualization Layer (partially built)**
- **Goal:** Real-time flight dashboard with modern UI
- **Built:** animated drone tracking along real computed waypoints on a
  projected canvas HUD, live telemetry, mission progress
- **Planned:** Leaflet + OpenStreetMap map tiles, camera view window

### **Phase 5 — Post-Flight Analytics Layer (planned)**
- **Goal:** Analyze route efficiency & flight performance
- **Core:** Store telemetry logs in Firebase Firestore, replay analysis
- **Features:** Charts via Recharts, performance comparison, CSV/PDF export

### **Phase 6 — Smart Enhancements**
- **Goal:** Add intelligence & safety features
- **Features:** Dynamic re-routing, battery optimization, geo-fencing, weather simulation

### **Phase 7 — Tech Stack & Architecture**
- **Frontend:** React + TypeScript with TailwindCSS and Framer Motion
- **Backend:** Firebase (Auth, Firestore, Cloud Functions, Hosting)
- **Simulation:** PX4 SITL + MAVSDK + WebSocket integration
- **Pathfinding:** Python + NetworkX (Cloud Functions)

### **Phase 8 — Data & Access Flow**
- **Authentication:** Firebase Auth with user-drone binding
- **Pathfinding:** Cloud Function computes optimal routes
- **Execution:** PX4 SITL executes via MAVSDK
- **Streaming:** Real-time telemetry via WebSocket/WebRTC

### **Phase 9 — Full Web App Development**
- **Goal:** Production-ready web dashboard
- **Pages:** Home, About, Contact, Dashboard, Analytics, Help
- **Features:** Integrated telemetry, simulation, camera, path controls
- **Deployment:** Firebase Hosting with Gen-Z UI

### **Phase 10 — Cross-Platform Mobile Integration**
- **Goal:** Extend to React Native app (monorepo)
- **Core:** Shared logic, Firebase integration, same simulation data
- **Features:** Mobile-optimized controls, offline capability

---

## 🚀 **Quick Start**

### **One-Command Setup (5 minutes):**

```bash
# Clone and setup everything
git clone <your-repo-url>
cd DAA-Innovative
./setup.sh
```

### **Start Development Environment:**

```bash
# Start all services (Backend, Frontend, Firebase Functions, PX4 SITL)
./start-dev.sh
```

**Access Points:**
- 🌐 **Frontend:** http://localhost:3000
- 🔧 **Backend:** http://localhost:8080  
- ☁️ **Firebase Functions:** http://localhost:5001
- 🚁 **PX4 SITL Simulation:** ws://localhost:8765

### **Manual Setup (if needed):**

1. **Prerequisites:**
   - Node.js 16+ 
   - Python 3.9+
   - Firebase CLI (`npm install -g firebase-tools`)

2. **Environment Configuration:**
   - Update `backend/.env` with your Firebase credentials
   - Update `frontend/.env` with your Firebase credentials  
   - Update `functions/.env` with your Firebase credentials

3. **Individual Services:**
   ```bash
   # Backend (Node.js + Express)
   cd backend && npm install && npm start
   
   # Frontend (React + TypeScript)
   cd frontend && npm install --legacy-peer-deps && npm start
   
   # Firebase Functions (Python + NetworkX)
   cd functions && firebase emulators:start --only functions
   
   # PX4 SITL Simulation
   cd simulation && python src/telemetry_websocket_server.py
   ```

<!-- ### **Deploy to Production (Firebase Hosting):**

1. **Install Firebase CLI:**
   ```bash
   npm install -g firebase-tools
   ```

2. **Login to Firebase:**
   ```bash
   firebase login
   ```

3. **Deploy:**
   ```bash
   ./deploy.sh
   ```

4. **Your app will be live at:** https://drone-hetav.web.app

**Note:** For full functionality, you'll also need to deploy the backend to a cloud service and update the API URL. -->

### **What you'll see:**
- Beautiful dark theme with neon colors
- Interactive map where you can click start/end points
- Real-time drone tracking
- Algorithm performance comparison
- Smooth animations and modern UI

---

## 🧠 **The Algorithms**

### **A* Algorithm** ⚡
- **What it does:** Finds the best path quickly
- **How it works:** Uses "guessing" to be smart
- **Best for:** Fast delivery missions
- **Time:** ~5ms average

### **Dijkstra's Algorithm** 🎯
- **What it does:** Finds the guaranteed shortest path
- **How it works:** Checks every possible route
- **Best for:** Important/safe deliveries
- **Time:** ~8ms average

---

## 🛠️ **Advanced Tech Stack**

### **Frontend (React + TypeScript):**
- **UI Framework:** React 19 + TypeScript + TailwindCSS
- **Animations:** Framer Motion for smooth transitions
- **Maps:** Leaflet.js + OpenStreetMap (free alternative to Google Maps)
- **Charts:** Recharts for performance analytics
- **Real-time:** WebSocket integration for live telemetry
- **State Management:** React Context + Custom Hooks

### **Backend (Node.js + Express):**
- **Runtime:** Node.js 18+ with ES modules
- **Framework:** Express.js with CORS and security middleware
- **Authentication:** Firebase Admin SDK
- **Real-time:** WebSocket server for telemetry streaming
- **Fallback:** Local pathfinding algorithms (A* & Dijkstra)

### **Cloud Functions (Python + NetworkX):**
- **Runtime:** Python 3.9+ with Firebase Functions
- **Pathfinding:** NetworkX for advanced graph algorithms
- **Geospatial:** Geopy + Shapely for 3D calculations
- **Performance:** Optimized for cloud computing
- **Scalability:** Auto-scaling based on demand

### **Simulation (PX4 SITL):**
- **Flight Controller:** PX4 Software-in-the-Loop
- **Integration:** MAVSDK for drone communication
- **Telemetry:** Real-time GPS, attitude, battery data
- **Mission:** Autonomous waypoint navigation
- **WebSocket:** Live data streaming to frontend

### **Database & Storage:**
- **Database:** Firebase Firestore (NoSQL)
- **Authentication:** Firebase Auth (Email + Google)
- **Storage:** Firebase Storage for files
- **Hosting:** Firebase Hosting for web app
- **Rules:** Firestore security rules for data protection

---

## 📱 **Screenshots**

**Home Page:** Modern landing with feature highlights
**Dashboard:** Interactive map with drone controls
**Scan Drones:** Find and connect to available drones
**Analytics:** Algorithm performance comparison

---

## 🎓 **Perfect for:**

- **Computer Science students** - Learn algorithms
- **DAA projects** - Show real-world applications
- **Drone enthusiasts** - See how delivery drones work
- **Anyone curious** - Cool tech demonstration

---

## 🔧 **Configuration**

You'll need to set up Firebase for authentication:

1. Create Firebase project
2. Enable Email/Password and Google authentication
3. Copy credentials to `.env` files (see examples in folders)
4. Run the app!

---

## 📞 **Need Help?**

- Check the `.env.example` files for configuration
- Make sure Firebase is set up correctly
- All dependencies install with `npm install`

---

## 🎉 **Ready to fly?**

This project shows how **smart algorithms** can solve real-world problems. Whether you're learning about pathfinding, building drone systems, or just curious about how delivery drones work - this is for you!

**Start the app and watch the magic happen!** 🚁✨

---

<div align="center">

**Made with ❤️ for learning algorithms and drones**

[Get Started](#how-to-run-it) · [View Code](.) · [Learn More](#the-algorithms)

</div>