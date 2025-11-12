#!/bin/bash

# Smart Delivery Drone Path Finder - Development Start Script
# Starts all components for development

echo "🚁 Starting Smart Delivery Drone Path Finder Development Environment"
echo "=================================================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_header() {
    echo -e "${PURPLE}🔧 $1${NC}"
}

# Function to start backend
start_backend() {
    print_header "Starting Backend Server (Port 8080)"
    cd backend
    npm start &
    BACKEND_PID=$!
    cd ..
    print_status "Backend started with PID: $BACKEND_PID"
}

# Function to start frontend
start_frontend() {
    print_header "Starting Frontend Server (Port 3000)"
    cd frontend
    npm start &
    FRONTEND_PID=$!
    cd ..
    print_status "Frontend started with PID: $FRONTEND_PID"
}

# Function to start Firebase Functions (local emulator)
start_functions() {
    print_header "Starting Firebase Functions Emulator"
    cd functions
    firebase emulators:start --only functions --port 5001 &
    FUNCTIONS_PID=$!
    cd ..
    print_status "Firebase Functions started with PID: $FUNCTIONS_PID"
}

# Function to start simulation server
start_simulation() {
    print_header "Starting PX4 SITL Simulation Server (Port 8765)"
    cd simulation
    source venv/bin/activate
    python src/telemetry_websocket_server.py &
    SIMULATION_PID=$!
    deactivate
    cd ..
    print_status "Simulation server started with PID: $SIMULATION_PID"
}

# Function to cleanup on exit
cleanup() {
    echo ""
    print_info "Shutting down development servers..."
    
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null
        print_status "Backend server stopped"
    fi
    
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null
        print_status "Frontend server stopped"
    fi
    
    if [ ! -z "$FUNCTIONS_PID" ]; then
        kill $FUNCTIONS_PID 2>/dev/null
        print_status "Firebase Functions stopped"
    fi
    
    if [ ! -z "$SIMULATION_PID" ]; then
        kill $SIMULATION_PID 2>/dev/null
        print_status "Simulation server stopped"
    fi
    
    echo ""
    print_status "All servers stopped. Goodbye! 👋"
    exit 0
}

# Set up signal handlers
trap cleanup SIGINT SIGTERM

# Check if required files exist
if [ ! -f "backend/package.json" ]; then
    echo "❌ Backend not found. Please run ./setup.sh first."
    exit 1
fi

if [ ! -f "frontend/package.json" ]; then
    echo "❌ Frontend not found. Please run ./setup.sh first."
    exit 1
fi

if [ ! -f "functions/requirements.txt" ]; then
    echo "❌ Firebase Functions not found. Please run ./setup.sh first."
    exit 1
fi

if [ ! -f "simulation/requirements.txt" ]; then
    echo "❌ Simulation not found. Please run ./setup.sh first."
    exit 1
fi

# Start all components
print_info "Starting all development servers..."
echo ""

start_backend
sleep 2

start_functions
sleep 2

start_simulation
sleep 2

start_frontend

echo ""
print_status "All servers started! 🎉"
echo ""
print_info "Access points:"
echo "  🌐 Frontend:     http://localhost:3000"
echo "  🔧 Backend:      http://localhost:8080"
echo "  ☁️  Functions:    http://localhost:5001"
echo "  🚁 Simulation:   ws://localhost:8765"
echo ""
print_info "Press Ctrl+C to stop all servers"
echo ""

# Wait for user interrupt
wait
