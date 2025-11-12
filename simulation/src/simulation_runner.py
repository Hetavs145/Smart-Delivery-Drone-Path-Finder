#!/usr/bin/env python3
"""
Smart Delivery Drone Path Finder - Simulation Runner
Main entry point for autonomous flight simulation
"""

import asyncio
import argparse
import json
import time
import signal
import sys
from typing import Dict, Optional
from pathlib import Path

from loguru import logger
from flight_controller import AutonomousFlightController
from mission_manager import MissionManager, MissionPlanner
from telemetry_simulator import TelemetrySimulator


class SimulationRunner:
    """Main simulation runner that coordinates all components"""
    
    def __init__(self, config_file: str = "config/simulation_config.json"):
        self.config_file = config_file
        self.config = self._load_config()
        
        # Initialize components
        self.flight_controller = AutonomousFlightController(self.config)
        self.mission_manager = MissionManager(self.config.get('backend_url', 'http://localhost:8080'))
        self.mission_planner = MissionPlanner(self.config.get('backend_url', 'http://localhost:8080'))
        self.telemetry_simulator = TelemetrySimulator(self.config)
        
        # Simulation state
        self.is_running = False
        self.simulation_tasks = []
        
        # Set up signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        logger.info("Simulation runner initialized")
    
    def _load_config(self) -> Dict:
        """Load configuration from file"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            logger.info(f"Configuration loaded from {self.config_file}")
            return config
        except FileNotFoundError:
            logger.warning(f"Config file {self.config_file} not found, using defaults")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict:
        """Get default configuration"""
        return {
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
            "battery_drain_rate": 0.1,
            "log_level": "INFO"
        }
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop_simulation()
        sys.exit(0)
    
    async def start_simulation(self, mission_file: Optional[str] = None):
        """Start the complete simulation"""
        logger.info("Starting autonomous flight simulation")
        
        try:
            # Connect to vehicle
            if not await self.flight_controller.connect_to_vehicle():
                logger.error("Failed to connect to vehicle")
                return False
            
            # Connect to backend
            if not await self.flight_controller.connect_to_backend():
                logger.warning("Backend connection failed, continuing in simulation mode")
            
            # Load mission if provided
            if mission_file:
                await self._load_mission_from_file(mission_file)
            else:
                # Create a default mission
                await self._create_default_mission()
            
            # Set up telemetry callbacks
            self.flight_controller.add_telemetry_callback(self._on_telemetry_update)
            self.telemetry_simulator.add_telemetry_callback(self._on_telemetry_update)
            
            # Start simulation tasks
            self.is_running = True
            
            # Start flight controller
            flight_task = asyncio.create_task(self.flight_controller.start_simulation())
            self.simulation_tasks.append(flight_task)
            
            # Start telemetry simulator
            telemetry_task = asyncio.create_task(self.telemetry_simulator.start_simulation())
            self.simulation_tasks.append(telemetry_task)
            
            # Start mission execution
            if self.mission_manager.current_mission:
                await self.mission_manager.execute_mission(self.flight_controller)
            
            # Wait for tasks to complete
            await asyncio.gather(*self.simulation_tasks)
            
        except Exception as e:
            logger.error(f"Error in simulation: {e}")
            await self.stop_simulation()
    
    async def _load_mission_from_file(self, mission_file: str):
        """Load mission from file"""
        try:
            success = await self.mission_manager.load_mission_from_file(mission_file)
            if success:
                logger.info(f"Mission loaded from {mission_file}")
            else:
                logger.error(f"Failed to load mission from {mission_file}")
        except Exception as e:
            logger.error(f"Error loading mission: {e}")
    
    async def _create_default_mission(self):
        """Create a default mission for testing"""
        logger.info("Creating default mission")
        
        # Plan a simple mission
        mission = await self.mission_manager.plan_mission(
            start_lat=19.0760,
            start_lon=72.8777,
            end_lat=19.0820,
            end_lon=72.8820,
            algorithm="A*"
        )
        
        if mission:
            logger.info(f"Default mission created: {mission.name}")
        else:
            logger.error("Failed to create default mission")
    
    def _on_telemetry_update(self, telemetry):
        """Handle telemetry updates"""
        # This can be used for logging, monitoring, or other processing
        pass
    
    async def stop_simulation(self):
        """Stop the simulation"""
        logger.info("Stopping simulation")
        self.is_running = False
        
        # Stop all tasks
        for task in self.simulation_tasks:
            if not task.done():
                task.cancel()
        
        # Stop components
        self.telemetry_simulator.stop_simulation()
        
        # Disconnect from vehicle
        if self.flight_controller.vehicle:
            self.flight_controller.vehicle.close()
        
        logger.info("Simulation stopped")
    
    async def run_interactive_mode(self):
        """Run simulation in interactive mode with commands"""
        logger.info("Starting interactive simulation mode")
        
        # Start simulation in background
        simulation_task = asyncio.create_task(self.start_simulation())
        
        # Interactive command loop
        while self.is_running:
            try:
                command = input("\nSimulation> ").strip().lower()
                
                if command in ['quit', 'exit', 'q']:
                    break
                elif command == 'status':
                    await self._print_status()
                elif command == 'pause':
                    await self.mission_manager.pause_mission(self.flight_controller)
                elif command == 'resume':
                    await self.mission_manager.resume_mission(self.flight_controller)
                elif command == 'rtl':
                    await self.mission_manager.abort_mission(self.flight_controller)
                elif command == 'emergency':
                    await self.mission_manager.emergency_stop(self.flight_controller)
                elif command == 'help':
                    self._print_help()
                else:
                    print("Unknown command. Type 'help' for available commands.")
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Error in interactive mode: {e}")
        
        # Stop simulation
        await self.stop_simulation()
        simulation_task.cancel()
    
    async def _print_status(self):
        """Print current simulation status"""
        print("\n=== Simulation Status ===")
        
        # Flight controller status
        fc_status = self.flight_controller.get_status()
        print(f"Flight Controller: {fc_status['status']} ({fc_status['mode']})")
        print(f"Battery: {fc_status['battery']}%")
        print(f"Flight Time: {fc_status['flight_time']:.1f}s")
        print(f"Distance: {fc_status['distance_traveled']:.1f}m")
        
        # Mission status
        mission_status = self.mission_manager.get_mission_status()
        print(f"Mission: {mission_status.get('name', 'None')}")
        print(f"Status: {mission_status.get('status', 'None')}")
        print(f"Waypoints: {mission_status.get('current_waypoint', 0)}/{mission_status.get('total_waypoints', 0)}")
        
        # Telemetry simulator status
        sim_status = self.telemetry_simulator.get_status()
        print(f"Position: ({sim_status['position']['latitude']:.6f}, {sim_status['position']['longitude']:.6f})")
        print(f"Speed: {sim_status['speed']:.1f} m/s")
        print(f"Target Speed: {sim_status['target_speed']:.1f} m/s")
    
    def _print_help(self):
        """Print help information"""
        print("\n=== Available Commands ===")
        print("status     - Show simulation status")
        print("pause      - Pause mission")
        print("resume     - Resume mission")
        print("rtl        - Return to launch")
        print("emergency  - Emergency stop")
        print("help       - Show this help")
        print("quit/exit  - Exit simulation")


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Smart Delivery Drone Path Finder - Simulation Runner")
    parser.add_argument("--config", "-c", default="config/simulation_config.json",
                       help="Configuration file path")
    parser.add_argument("--mission", "-m", help="Mission file to load")
    parser.add_argument("--interactive", "-i", action="store_true",
                       help="Run in interactive mode")
    parser.add_argument("--log-level", default="INFO",
                       choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       help="Log level")
    
    args = parser.parse_args()
    
    # Configure logging
    logger.remove()
    logger.add(sys.stderr, level=args.log_level)
    logger.add("logs/simulation_{time}.log", rotation="1 day", retention="7 days", level=args.log_level)
    
    # Create simulation runner
    runner = SimulationRunner(args.config)
    
    try:
        if args.interactive:
            await runner.run_interactive_mode()
        else:
            await runner.start_simulation(args.mission)
    except KeyboardInterrupt:
        logger.info("Simulation interrupted by user")
    except Exception as e:
        logger.error(f"Simulation error: {e}")
    finally:
        await runner.stop_simulation()


if __name__ == "__main__":
    asyncio.run(main())
