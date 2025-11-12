#!/usr/bin/env python3
"""
Smart Delivery Drone Path Finder - Simulation Launcher
Easy-to-use launcher for the autonomous flight simulation
"""

import asyncio
import sys
import os
import argparse
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from simulation_runner import SimulationRunner


def print_banner():
    """Print simulation banner"""
    print("""
🚁 Smart Delivery Drone Path Finder - Simulation Launcher
========================================================

Phase 4: Autonomous Flight Simulation (Execution Layer)
- Realistic drone dynamics simulation
- MAVLink compatibility for real hardware
- Mission planning and execution
- Real-time telemetry streaming
- Environmental factors simulation

Starting simulation...
""")


async def main():
    """Main launcher function"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Drone Simulation Launcher')
    parser.add_argument('--mission', type=str, help='Path to mission file')
    parser.add_argument('--interactive', action='store_true', help='Run in interactive mode')
    parser.add_argument('--config', type=str, default='config/simulation_config.json', 
                        help='Path to configuration file')
    args = parser.parse_args()
    
    print_banner()
    
    # Check if logs directory exists
    if not os.path.exists('logs'):
        os.makedirs('logs')
        print("✅ Created logs directory")
    
    # Check if backend is running
    try:
        import requests
        response = requests.get("http://localhost:8080/health", timeout=5)
        if response.status_code == 200:
            print("✅ Backend server is running")
            backend_available = True
        else:
            print("⚠️  Backend server responded with error")
            backend_available = False
    except Exception:
        print("❌ Backend server is not running")
        print("   Please start the backend server first:")
        print("   cd ../backend-cpp && npm run dev")
        backend_available = False
        print()
        print("   Continuing in simulation-only mode...")
        
    # Create simulation runner
    try:
        runner = SimulationRunner(args.config)
        
        # Start simulation
        if args.interactive:
            print("Starting interactive simulation mode...")
            await runner.start_interactive_mode()
        elif args.mission:
            print(f"Loading mission from {args.mission}...")
            await runner.start_simulation(args.mission)
        else:
            print("Starting default simulation...")
            await runner.start_simulation()
            
        print("✅ Simulation started successfully")
    except Exception as e:
        print(f"❌ Error starting simulation: {e}")
        return False
        
    return True


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Simulation interrupted by user")
    except Exception as e:
        print(f"❌ Simulation error: {e}")
    finally:
        print("🏁 Simulation ended")
