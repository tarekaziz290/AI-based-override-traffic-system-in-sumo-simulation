"""
Main simulation script for SUMO Traffic Signal Override using RL and CNN.
"""
import os
import sys
import traci
import numpy as np
import time
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from src.sensor import IntersectionSensor
from src.lane_priority import LanePriorityManager
from src.cnn_model import SafeDistanceCalculator
from src.rl_agent import DQNAgent, create_state_vector
from src.traffic_override import TrafficSignalOverride


class TrafficOverrideSimulation:
    """Main simulation class for traffic signal override system."""
    
    def __init__(self, sumo_config_path, intersection_id="intersection", tls_id="intersection"):
        """
        Initialize simulation.
        
        Args:
            sumo_config_path: Path to SUMO configuration file
            intersection_id: ID of the intersection junction
            tls_id: Traffic light system ID
        """
        self.sumo_config_path = sumo_config_path
        self.intersection_id = intersection_id
        self.tls_id = tls_id
        
        # Initialize components
        self.sensor = IntersectionSensor(intersection_id)
        self.priority_manager = LanePriorityManager()
        self.distance_calculator = SafeDistanceCalculator()
        self.override_manager = TrafficSignalOverride(intersection_id, tls_id)
        
        # Initialize RL agent
        # State dimension: (num_lanes * 5 features) + 3 global features
        # We'll update this after getting lane count
        self.num_lanes = 4  # Default, will be updated
        state_dim = self.num_lanes * 5 + 3
        action_dim = self.num_lanes
        self.rl_agent = DQNAgent(state_dim, action_dim)
        
        # Training parameters
        self.training = True
        self.episode_reward = 0
        self.episode_steps = 0
        
        # Statistics
        self.total_overrides = 0
        self.successful_overrides = 0
        
    def setup_lane_priorities(self):
        """Setup lane priorities based on lane names."""
        lanes = self.sensor.get_intersection_lanes()
        self.num_lanes = len(lanes)
        
        # Update RL agent state dimension
        state_dim = self.num_lanes * 5 + 3
        action_dim = self.num_lanes
        self.rl_agent = DQNAgent(state_dim, action_dim)
        
        # Set priorities (example - adjust based on your network)
        for i, lane_id in enumerate(lanes):
            # Example priority assignment - modify based on your network
            if 'highway' in lane_id.lower() or 'motorway' in lane_id.lower():
                self.priority_manager.set_lane_priority(lane_id, 4)  # Highway
            elif 'connector' in lane_id.lower() or 'ramp' in lane_id.lower():
                self.priority_manager.set_lane_priority(lane_id, 3)  # Connecting highway
            elif 'village' in lane_id.lower() or 'local' in lane_id.lower():
                self.priority_manager.set_lane_priority(lane_id, 1)  # Village road
            else:
                self.priority_manager.set_lane_priority(lane_id, 2)  # Regular road
        
        print(f"Initialized {self.num_lanes} lanes with priorities")
    
    def calculate_reward(self, lanes_state, action, override_granted, vehicle_crossed):
        """
        Calculate reward for RL agent.
        
        Args:
            lanes_state: Current lanes state
            action: Action taken (lane index or -1 for no override)
            override_granted: Whether override was granted
            vehicle_crossed: Whether vehicle successfully crossed
        
        Returns:
            Reward value
        """
        reward = 0.0
        
        # Reward for successful override and crossing
        if override_granted and vehicle_crossed:
            reward += 10.0
            self.successful_overrides += 1
        
        # Small penalty for override attempt that wasn't granted
        if action >= 0 and not override_granted:
            reward -= 1.0
        
        # Penalty for unnecessary override (when lane already green)
        if action >= 0:
            lanes = sorted(lanes_state.keys())
            if action < len(lanes):
                lane_id = lanes[action]
                if self.override_manager.is_lane_green(lane_id):
                    reward -= 2.0
        
        # Reward for reducing waiting time
        total_waiting = sum(s['waiting_vehicles'] for s in lanes_state.values())
        reward -= total_waiting * 0.1  # Small penalty for waiting vehicles
        
        return reward
    
    def run_step(self, step):
        """
        Run one simulation step.
        
        Args:
            step: Current simulation step
        """
        # Get current state
        lanes_state = self.sensor.get_all_lanes_state()
        
        # Calculate safe distances for each lane
        safe_distances = {}
        for lane_id, state in lanes_state.items():
            first_vehicle = state.get('first_vehicle')
            if first_vehicle:
                safe_dist = self.distance_calculator.calculate_safe_distance(
                    first_vehicle, state
                )
            else:
                safe_dist = 20.0  # Default
            safe_distances[lane_id] = safe_dist
        
        # Create state vector
        state_vector = create_state_vector(lanes_state, self.priority_manager, safe_distances)
        
        # RL agent decides action
        action = self.rl_agent.act(state_vector, training=self.training)
        
        # Execute action
        override_granted = False
        vehicle_crossed = False
        
        if action >= 0:  # Override requested
            lanes = sorted(lanes_state.keys())
            if action < len(lanes):
                requesting_lane_id = lanes[action]
                
                # Check if override can be granted
                if self.override_manager.can_override(
                    requesting_lane_id,
                    lanes_state,
                    safe_distances.get(requesting_lane_id, 20.0),
                    self.priority_manager
                ):
                    self.override_manager.override_signal_for_lane(requesting_lane_id)
                    override_granted = True
                    self.total_overrides += 1
        
        # Check if override should end
        if self.override_manager.active_override:
            if self.override_manager.check_override_completion(self.sensor):
                # Check if vehicle crossed
                lane_id, _ = self.override_manager.active_override
                lane_state = self.sensor.get_lane_state(lane_id)
                if lane_state['waiting_vehicles'] == 0:
                    vehicle_crossed = True
                
                self.override_manager.end_override()
        
        # Calculate reward
        reward = self.calculate_reward(lanes_state, action, override_granted, vehicle_crossed)
        self.episode_reward += reward
        self.episode_steps += 1
        
        # Get next state for RL training
        next_lanes_state = self.sensor.get_all_lanes_state()
        next_safe_distances = {}
        for lane_id, state in next_lanes_state.items():
            first_vehicle = state.get('first_vehicle')
            if first_vehicle:
                safe_dist = self.distance_calculator.calculate_safe_distance(
                    first_vehicle, state
                )
            else:
                safe_dist = 20.0
            next_safe_distances[lane_id] = safe_dist
        
        next_state_vector = create_state_vector(
            next_lanes_state, self.priority_manager, next_safe_distances
        )
        
        # Store experience and train
        done = False  # You can set this based on episode end condition
        self.rl_agent.remember(state_vector, action, reward, next_state_vector, done)
        
        if self.training and len(self.rl_agent.memory) > self.rl_agent.batch_size:
            loss = self.rl_agent.replay()
            if step % 100 == 0:
                print(f"Step {step}: Loss={loss:.4f}, Reward={reward:.2f}, Epsilon={self.rl_agent.epsilon:.3f}")
    
    def run_simulation(self, max_steps=10000):
        """
        Run the simulation.
        
        Args:
            max_steps: Maximum number of simulation steps
        """
        print("Starting SUMO simulation...")
        
        # Start SUMO
        sumo_binary = "sumo"  # Use "sumo" for headless mode, "sumo-gui" for GUI
        sumo_cmd = [sumo_binary, "-c", self.sumo_config_path, "--no-warnings"]
        
        traci.start(sumo_cmd)
        
        try:
            # Setup
            self.setup_lane_priorities()
            
            print(f"Simulation running for {max_steps} steps...")
            
            # Run simulation
            step = 0
            while step < max_steps:
                traci.simulationStep()
                self.run_step(step)
                step += 1
                
                if step % 1000 == 0:
                    override_stats = self.override_manager.get_override_statistics()
                    current_time = traci.simulation.getTime()
                    print(f"\n[Progress] Step {step}/{max_steps} | Time: {current_time:.2f}s")
                    print(f"  Override attempts: {self.total_overrides} | Successful: {self.successful_overrides}")
                    print(f"  Total override events: {override_stats['total_overrides']} | Total override time: {override_stats['total_duration']:.2f}s")
                    print(f"  Episode Reward: {self.episode_reward:.2f}")
            
            print("\n" + "=" * 60)
            print("Simulation completed!")
            print("=" * 60)
            print(f"Total override attempts: {self.total_overrides}")
            print(f"Successful overrides: {self.successful_overrides}")
            print(f"Success rate: {self.successful_overrides/max(1, self.total_overrides)*100:.2f}%")
            
            # Print override timing statistics
            override_stats = self.override_manager.get_override_statistics()
            print("\n" + "-" * 60)
            print("OVERRIDE TIMING STATISTICS")
            print("-" * 60)
            print(f"Total override events: {override_stats['total_overrides']}")
            if override_stats['total_overrides'] > 0:
                print(f"Total override time: {override_stats['total_duration']:.2f}s")
                print(f"Average override duration: {override_stats['avg_duration']:.2f}s")
                print(f"Minimum override duration: {override_stats['min_duration']:.2f}s")
                print(f"Maximum override duration: {override_stats['max_duration']:.2f}s")
                print("\nOverride Event History:")
                print("-" * 60)
                for i, (start_time, end_time, lane_id, duration) in enumerate(override_stats['history'], 1):
                    print(f"  Event {i}: Lane {lane_id}")
                    print(f"    Start: {start_time:.2f}s | End: {end_time:.2f}s | Duration: {duration:.2f}s")
            print("=" * 60)
            
        finally:
            traci.close()
    
    def save_models(self, model_dir="models"):
        """Save trained models."""
        os.makedirs(model_dir, exist_ok=True)
        self.rl_agent.save(f"{model_dir}/rl_agent.pth")
        self.distance_calculator.model.save_model(f"{model_dir}/cnn_model.pth")
        print(f"Models saved to {model_dir}/")


def create_sumo_config():
    """Create a basic SUMO configuration for testing."""
    # This is a placeholder - you'll need to create actual SUMO network files
    # or use an existing SUMO network
    print("Note: You need to provide a SUMO configuration file (.sumocfg)")
    print("The config should point to a .net.xml file with a 4-lane intersection")


if __name__ == "__main__":
    # Check if SUMO config is provided
    if len(sys.argv) > 1:
        sumo_config = sys.argv[1]
    else:
        # Default config path (you'll need to create this)
        sumo_config = "sumo_config/intersection.sumocfg"
        if not os.path.exists(sumo_config):
            print("Error: SUMO configuration file not found!")
            print("Usage: python main.py <path_to_sumo_config.sumocfg>")
            print("\nYou need to create a SUMO network with a 4-lane intersection.")
            print("You can use SUMO's netedit tool to create the network.")
            sys.exit(1)
    
    # Create and run simulation
    # Use A1 as the intersection (center of grid) - adjust if needed
    simulation = TrafficOverrideSimulation(
        sumo_config, 
        intersection_id="A1",  # Center junction
        tls_id="A1"  # Traffic light system ID
    )
    simulation.run_simulation(max_steps=10000)
    
    # Save models
    simulation.save_models()

