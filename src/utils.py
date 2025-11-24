"""
Utility functions for the traffic override system.
"""
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List


def visualize_lane_states(lanes_state, save_path=None):
    """
    Visualize current state of all lanes.
    
    Args:
        lanes_state: Dictionary of lane states
        save_path: Optional path to save figure
    """
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    fig.suptitle('Lane States at Intersection', fontsize=16)
    
    lanes = list(lanes_state.keys())
    
    # Plot 1: Waiting vehicles per lane
    ax1 = axes[0, 0]
    waiting_counts = [lanes_state[lane]['waiting_vehicles'] for lane in lanes]
    ax1.bar(range(len(lanes)), waiting_counts, color='red', alpha=0.7)
    ax1.set_xlabel('Lane')
    ax1.set_ylabel('Waiting Vehicles')
    ax1.set_title('Waiting Vehicles per Lane')
    ax1.set_xticks(range(len(lanes)))
    ax1.set_xticklabels([lane.split('_')[-1] for lane in lanes], rotation=45)
    
    # Plot 2: Total vehicles per lane
    ax2 = axes[0, 1]
    total_counts = [lanes_state[lane]['total_vehicles'] for lane in lanes]
    ax2.bar(range(len(lanes)), total_counts, color='blue', alpha=0.7)
    ax2.set_xlabel('Lane')
    ax2.set_ylabel('Total Vehicles')
    ax2.set_title('Total Vehicles per Lane')
    ax2.set_xticks(range(len(lanes)))
    ax2.set_xticklabels([lane.split('_')[-1] for lane in lanes], rotation=45)
    
    # Plot 3: Crossing vehicles
    ax3 = axes[1, 0]
    crossing_counts = [lanes_state[lane]['crossing_vehicles'] for lane in lanes]
    ax3.bar(range(len(lanes)), crossing_counts, color='green', alpha=0.7)
    ax3.set_xlabel('Lane')
    ax3.set_ylabel('Crossing Vehicles')
    ax3.set_title('Crossing Vehicles per Lane')
    ax3.set_xticks(range(len(lanes)))
    ax3.set_xticklabels([lane.split('_')[-1] for lane in lanes], rotation=45)
    
    # Plot 4: Summary statistics
    ax4 = axes[1, 1]
    ax4.axis('off')
    stats_text = f"""
    Summary Statistics:
    
    Total Lanes: {len(lanes)}
    Total Waiting: {sum(waiting_counts)}
    Total Vehicles: {sum(total_counts)}
    Total Crossing: {sum(crossing_counts)}
    
    Average Waiting: {np.mean(waiting_counts):.2f}
    Max Waiting: {max(waiting_counts) if waiting_counts else 0}
    """
    ax4.text(0.1, 0.5, stats_text, fontsize=12, verticalalignment='center',
             family='monospace')
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"Visualization saved to {save_path}")
    else:
        plt.show()
    
    plt.close()


def calculate_statistics(episode_rewards, override_counts, successful_overrides):
    """
    Calculate and print simulation statistics.
    
    Args:
        episode_rewards: List of episode rewards
        override_counts: List of override counts per episode
        successful_overrides: List of successful override counts
    """
    stats = {
        'total_episodes': len(episode_rewards),
        'avg_reward': np.mean(episode_rewards) if episode_rewards else 0,
        'total_overrides': sum(override_counts) if override_counts else 0,
        'total_successful': sum(successful_overrides) if successful_overrides else 0,
        'success_rate': (sum(successful_overrides) / max(1, sum(override_counts)) * 100) 
                        if override_counts else 0
    }
    
    print("\n" + "=" * 50)
    print("Simulation Statistics")
    print("=" * 50)
    print(f"Total Episodes: {stats['total_episodes']}")
    print(f"Average Reward: {stats['avg_reward']:.2f}")
    print(f"Total Overrides: {stats['total_overrides']}")
    print(f"Successful Overrides: {stats['total_successful']}")
    print(f"Success Rate: {stats['success_rate']:.2f}%")
    print("=" * 50)
    
    return stats


def normalize_state(state_vector):
    """
    Normalize state vector for better training.
    
    Args:
        state_vector: Raw state vector
        
    Returns:
        Normalized state vector
    """
    state = np.array(state_vector)
    
    # Normalize to [0, 1] range
    # Assuming state contains: waiting_count, total_count, priority, distance, has_vehicle
    # and global: total_waiting, total_vehicles, avg_priority
    
    # Normalize counts (assuming max 20 vehicles per lane)
    max_vehicles = 20.0
    state_normalized = state.copy()
    
    # Normalize vehicle counts
    for i in range(0, len(state) - 3, 5):  # Per-lane features
        if i < len(state):
            state_normalized[i] = min(state[i] / max_vehicles, 1.0)  # waiting
        if i + 1 < len(state):
            state_normalized[i + 1] = min(state[i + 1] / max_vehicles, 1.0)  # total
    
    # Normalize distance (assuming max 100m)
    for i in range(3, len(state) - 3, 5):  # distance feature
        if i < len(state):
            state_normalized[i] = min(state[i] / 100.0, 1.0)
    
    # Normalize priority (1-4 scale to 0-1)
    for i in range(2, len(state) - 3, 5):  # priority feature
        if i < len(state):
            state_normalized[i] = (state[i] - 1) / 3.0  # Map 1-4 to 0-1
    
    # Normalize global features
    if len(state) >= 3:
        state_normalized[-3] = min(state[-3] / (max_vehicles * len(state) // 5), 1.0)  # total_waiting
        state_normalized[-2] = min(state[-2] / (max_vehicles * len(state) // 5), 1.0)  # total_vehicles
        state_normalized[-1] = (state[-1] - 1) / 3.0  # avg_priority
    
    return state_normalized

