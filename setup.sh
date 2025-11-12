#!/bin/bash

# Smart Delivery Drone Path Finder - Setup Script
# 10-Phase Development Workflow (2025 Edition)

echo "🚁 Smart Delivery Drone Path Finder - Setup Script"
echo "=================================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_header() {
    echo -e "${PURPLE}🔧 $1${NC}"
}

# Check if Node.js is installed
check_node() {
    if command -v node &> /dev/null; then
        NODE_VERSION=$(node --version)
        print_status "Node.js found: $NODE_VERSION"
    else
        print_error "Node.js is not installed. Please install Node.js 16+ from https://nodejs.org/"
        exit 1
    fi
}

# Check if Python is installed
check_python() {
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version)
        print_status "Python found: $PYTHON_VERSION"
    else
        print_error "Python 3.9+ is not installed. Please install Python from https://python.org/"
        exit 1
    fi
}

# Check if Firebase CLI is installed
check_firebase() {
    if command -v firebase &> /dev/null; then
        FIREBASE_VERSION=$(firebase --version)
        print_status "Firebase CLI found: $FIREBASE_VERSION"
    else
        print_warning "Firebase CLI not found. Installing..."
        npm install -g firebase-tools
        print_status "Firebase CLI installed"
    fi
}

# Setup backend
setup_backend() {
    print_header "Setting up Backend (Node.js + Express)"
    
    cd backend
    
    # Install dependencies
    print_info "Installing backend dependencies..."
    npm install
    
    if [ $? -eq 0 ]; then
        print_status "Backend dependencies installed"
    else
        print_error "Failed to install backend dependencies"
        exit 1
    fi
    
    # Create .env file if it doesn't exist
    if [ ! -f .env ]; then
        print_info "Creating backend .env file..."
        cp env.example .env
        print_warning "Please update backend/.env with your Firebase credentials"
    fi
    
    cd ..
}

# Setup frontend
setup_frontend() {
    print_header "Setting up Frontend (React + TypeScript)"
    
    cd frontend
    
    # Install dependencies
    print_info "Installing frontend dependencies..."
    npm install --legacy-peer-deps
    
    if [ $? -eq 0 ]; then
        print_status "Frontend dependencies installed"
    else
        print_error "Failed to install frontend dependencies"
        exit 1
    fi
    
    # Create .env file if it doesn't exist
    if [ ! -f .env ]; then
        print_info "Creating frontend .env file..."
        cp env.example .env
        print_warning "Please update frontend/.env with your Firebase credentials"
    fi
    
    cd ..
}

# Setup Firebase Functions
setup_functions() {
    print_header "Setting up Firebase Cloud Functions (Python + NetworkX)"
    
    cd functions
    
    # Create virtual environment
    print_info "Creating Python virtual environment..."
    python3 -m venv venv
    
    # Activate virtual environment
    print_info "Activating virtual environment..."
    source venv/bin/activate
    
    # Install dependencies
    print_info "Installing Python dependencies..."
    pip install -r requirements.txt
    
    if [ $? -eq 0 ]; then
        print_status "Firebase Functions dependencies installed"
    else
        print_error "Failed to install Firebase Functions dependencies"
        exit 1
    fi
    
    # Create .env file if it doesn't exist
    if [ ! -f .env ]; then
        print_info "Creating functions .env file..."
        cp env.example .env
        print_warning "Please update functions/.env with your Firebase credentials"
    fi
    
    deactivate
    cd ..
}

# Setup simulation
setup_simulation() {
    print_header "Setting up PX4 SITL Simulation"
    
    cd simulation
    
    # Create virtual environment
    print_info "Creating Python virtual environment..."
    python3 -m venv venv
    
    # Activate virtual environment
    print_info "Activating virtual environment..."
    source venv/bin/activate
    
    # Install dependencies
    print_info "Installing simulation dependencies..."
    pip install -r requirements.txt
    
    if [ $? -eq 0 ]; then
        print_status "Simulation dependencies installed"
    else
        print_error "Failed to install simulation dependencies"
        exit 1
    fi
    
    deactivate
    cd ..
}

# Main setup function
main() {
    echo -e "${CYAN}Starting setup process...${NC}"
    echo ""
    
    # Check prerequisites
    print_header "Checking Prerequisites"
    check_node
    check_python
    check_firebase
    echo ""
    
    # Setup components
    setup_backend
    echo ""
    setup_frontend
    echo ""
    setup_functions
    echo ""
    setup_simulation
    echo ""
    
    # Final instructions
    print_header "Setup Complete! 🎉"
    echo ""
    print_info "Next steps:"
    echo "1. Update environment files with your Firebase credentials:"
    echo "   - backend/.env"
    echo "   - frontend/.env"
    echo "   - functions/.env"
    echo ""
    echo "2. Start the development servers:"
    echo "   ./start-dev.sh"
    echo ""
    echo "3. Or start individual components:"
    echo "   Backend:    cd backend && npm start"
    echo "   Frontend:   cd frontend && npm start"
    echo "   Functions:  cd functions && firebase emulators:start --only functions"
    echo "   Simulation: cd simulation && python src/telemetry_websocket_server.py"
    echo ""
    print_status "Happy coding! 🚁✨"
}

# Run main function
main
