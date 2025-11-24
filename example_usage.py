"""
Example usage of the traffic override system.
This script demonstrates how to use the system with custom configurations.
"""
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from main import TrafficOverrideSimulation


def example_basic_usage():
    """Basic usage example."""
    print("Example: Basic Usage")
    print("=" * 50)
    
    # Initialize simulation
    sumo_config = "sumo_config/intersection.sumocfg"
    simulation = TrafficOverrideSimulation(
        sumo_config_path=sumo_config,
        intersection_id="intersection",  # Update based on your network
        tls_id="intersection"  # Update based on your network
    )
    
    # Run simulation
    simulation.run_simulation(max_steps=5000)
    
    # Save trained models
    simulation.save_models("models/")


def example_custom_priorities():
    """Example with custom lane priorities."""
    print("Example: Custom Lane Priorities")
    print("=" * 50)
    
    simulation = TrafficOverrideSimulation(
        sumo_config_path="sumo_config/intersection.sumocfg",
        intersection_id="intersection",
        tls_id="intersection"
    )
    
    # Customize priorities after initialization
    # (You can modify setup_lane_priorities method or set directly)
    simulation.priority_manager.set_lane_priority("lane_0", 4)  # Highway
    simulation.priority_manager.set_lane_priority("lane_1", 3)  # Connecting highway
    simulation.priority_manager.set_lane_priority("lane_2", 2)  # Regular road
    simulation.priority_manager.set_lane_priority("lane_3", 1)  # Village road
    
    simulation.run_simulation(max_steps=5000)


def example_training_mode():
    """Example showing training vs evaluation mode."""
    print("Example: Training vs Evaluation Mode")
    print("=" * 50)
    
    simulation = TrafficOverrideSimulation(
        sumo_config_path="sumo_config/intersection.sumocfg",
        intersection_id="intersection",
        tls_id="intersection"
    )
    
    # Training mode (exploration)
    simulation.training = True
    simulation.rl_agent.epsilon = 1.0  # Start with full exploration
    print("Running in training mode...")
    simulation.run_simulation(max_steps=3000)
    
    # Evaluation mode (exploitation)
    simulation.training = False
    simulation.rl_agent.epsilon = 0.0  # No exploration
    print("Running in evaluation mode...")
    simulation.run_simulation(max_steps=2000)
    
    # Save models
    simulation.save_models("models/")


def example_load_pretrained():
    """Example of loading pretrained models."""
    print("Example: Loading Pretrained Models")
    print("=" * 50)
    
    simulation = TrafficOverrideSimulation(
        sumo_config_path="sumo_config/intersection.sumocfg",
        intersection_id="intersection",
        tls_id="intersection"
    )
    
    # Load pretrained RL agent
    try:
        simulation.rl_agent.load("models/rl_agent.pth")
        print("Loaded pretrained RL agent")
    except FileNotFoundError:
        print("No pretrained model found, starting fresh")
    
    # Load pretrained CNN model
    try:
        simulation.distance_calculator.model.load_model("models/cnn_model.pth")
        simulation.distance_calculator.use_cnn = True
        print("Loaded pretrained CNN model")
    except FileNotFoundError:
        print("No pretrained CNN model found, using rule-based")
    
    # Run with pretrained models
    simulation.training = False  # Evaluation mode
    simulation.run_simulation(max_steps=2000)


if __name__ == "__main__":
    print("Traffic Override System - Usage Examples")
    print("=" * 50)
    print("\nChoose an example to run:")
    print("1. Basic Usage")
    print("2. Custom Priorities")
    print("3. Training vs Evaluation")
    print("4. Load Pretrained Models")
    print("\nNote: Make sure SUMO network is set up before running!")
    print("See QUICKSTART.md for setup instructions.")
    
    # Uncomment to run a specific example:
    # example_basic_usage()
    # example_custom_priorities()
    # example_training_mode()
    # example_load_pretrained()

