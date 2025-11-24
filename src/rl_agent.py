"""
Reinforcement Learning agent for traffic signal override decisions.
"""
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque
import random


class DQNNetwork(nn.Module):
    """Deep Q-Network for traffic signal override decisions."""
    
    def __init__(self, state_dim, action_dim, hidden_dim=256):
        """
        Initialize DQN network.
        
        Args:
            state_dim: Dimension of state space
            action_dim: Dimension of action space (number of lanes)
            hidden_dim: Hidden layer dimension
        """
        super(DQNNetwork, self).__init__()
        
        self.fc1 = nn.Linear(state_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.fc3 = nn.Linear(hidden_dim, hidden_dim // 2)
        # Output: action_dim + 1 (no_action + one per lane)
        self.fc4 = nn.Linear(hidden_dim // 2, action_dim + 1)
        
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(0.2)
        
    def forward(self, x):
        """Forward pass."""
        x = self.relu(self.fc1(x))
        x = self.dropout(x)
        x = self.relu(self.fc2(x))
        x = self.dropout(x)
        x = self.relu(self.fc3(x))
        x = self.fc4(x)
        return x


class DQNAgent:
    """Deep Q-Network agent for traffic signal override."""
    
    def __init__(self, state_dim, action_dim, lr=0.001, gamma=0.95, 
                 epsilon=1.0, epsilon_min=0.01, epsilon_decay=0.995,
                 memory_size=10000, batch_size=64):
        """
        Initialize DQN agent.
        
        Args:
            state_dim: State space dimension
            action_dim: Action space dimension (number of lanes)
            lr: Learning rate
            gamma: Discount factor
            epsilon: Exploration rate
            epsilon_min: Minimum exploration rate
            epsilon_decay: Epsilon decay rate
            memory_size: Replay buffer size
            batch_size: Batch size for training
        """
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.lr = lr
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.batch_size = batch_size
        
        # Networks
        self.q_network = DQNNetwork(state_dim, action_dim)
        self.target_network = DQNNetwork(state_dim, action_dim)
        self.optimizer = optim.Adam(self.q_network.parameters(), lr=lr)
        
        # Initialize target network
        self.update_target_network()
        
        # Replay buffer
        self.memory = deque(maxlen=memory_size)
        
        # Training step counter
        self.train_step = 0
        self.update_target_freq = 100
    
    def update_target_network(self):
        """Update target network with Q-network weights."""
        self.target_network.load_state_dict(self.q_network.state_dict())
    
    def remember(self, state, action, reward, next_state, done):
        """Store experience in replay buffer."""
        self.memory.append((state, action, reward, next_state, done))
    
    def act(self, state, training=True):
        """
        Choose action using epsilon-greedy policy.
        
        Args:
            state: Current state
            training: Whether in training mode
            
        Returns:
            Action (lane index to override, or -1 for no override)
        """
        if training and np.random.random() <= self.epsilon:
            # Random action (including no override)
            return random.randint(-1, self.action_dim - 1)
        
        state_tensor = torch.FloatTensor(state).unsqueeze(0)
        q_values = self.q_network(state_tensor)
        
        # Q-network already outputs [no_action, lane0, lane1, ...]
        # So action index 0 = no action (-1), index 1+ = lane index (0+)
        action_idx = q_values.argmax().item()
        if action_idx == 0:
            action = -1  # No override
        else:
            action = action_idx - 1  # Lane index
        # Clamp to valid range
        action = max(-1, min(action, self.action_dim - 1))
        return action
    
    def replay(self):
        """Train on a batch of experiences."""
        if len(self.memory) < self.batch_size:
            return
        
        batch = random.sample(self.memory, self.batch_size)
        states, actions, rewards, next_states, dones = zip(*batch)
        
        states = torch.FloatTensor(np.array(states))
        actions = torch.LongTensor(np.array(actions))
        rewards = torch.FloatTensor(rewards)
        next_states = torch.FloatTensor(np.array(next_states))
        dones = torch.BoolTensor(dones)
        
        # Current Q values
        current_q_values = self.q_network(states)
        
        # Actions: -1 = no override, 0+ = override lane index
        # For Q-network: 0 = no override, 1+ = override lane
        # Adjust actions: -1 (no action) -> 0, 0+ (lane index) -> 1+
        # Q-network outputs: [no_action, lane0, lane1, ..., laneN-1]
        # So output size should be action_dim + 1
        adjusted_actions = actions + 1  # -1 -> 0, 0+ -> 1+
        # Clamp to valid range [0, action_dim] (inclusive)
        adjusted_actions = torch.clamp(adjusted_actions, 0, min(self.action_dim, current_q_values.shape[1] - 1))
        current_q = current_q_values.gather(1, adjusted_actions.unsqueeze(1)).squeeze(1)
        
        # Next Q values from target network
        # Network already outputs [no_action, lane0, lane1, ...]
        next_q_values = self.target_network(next_states)
        # Get max Q value (including no-action which is at index 0)
        next_q = next_q_values.max(1)[0]
        
        # Target Q values
        target_q = rewards + (self.gamma * next_q * ~dones)
        
        # Compute loss
        loss = nn.MSELoss()(current_q, target_q)
        
        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        
        # Update epsilon
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay
        
        # Update target network periodically
        self.train_step += 1
        if self.train_step % self.update_target_freq == 0:
            self.update_target_network()
        
        return loss.item()
    
    def save(self, filepath):
        """Save agent model."""
        torch.save({
            'q_network': self.q_network.state_dict(),
            'target_network': self.target_network.state_dict(),
            'optimizer': self.optimizer.state_dict(),
            'epsilon': self.epsilon
        }, filepath)
    
    def load(self, filepath):
        """Load agent model."""
        checkpoint = torch.load(filepath)
        self.q_network.load_state_dict(checkpoint['q_network'])
        self.target_network.load_state_dict(checkpoint['target_network'])
        self.optimizer.load_state_dict(checkpoint['optimizer'])
        self.epsilon = checkpoint.get('epsilon', self.epsilon_min)
        self.update_target_network()


def create_state_vector(lanes_state, priority_manager, safe_distances):
    """
    Create state vector for RL agent.
    
    Args:
        lanes_state: Dictionary of lane states from sensor
        priority_manager: LanePriorityManager instance
        safe_distances: Dictionary of safe distances per lane
        
    Returns:
        State vector as numpy array
    """
    state_features = []
    
    # Sort lanes by ID for consistent ordering
    sorted_lanes = sorted(lanes_state.keys())
    
    for lane_id in sorted_lanes:
        state = lanes_state[lane_id]
        priority = priority_manager.get_lane_priority(lane_id)
        safe_dist = safe_distances.get(lane_id, 20.0)
        
        # Features per lane: [waiting_count, total_count, priority, safe_distance, has_first_vehicle]
        # Priority is already an int (LanePriority enum value)
        priority_val = priority.value if hasattr(priority, 'value') else int(priority)
        features = [
            state['waiting_vehicles'],
            state['total_vehicles'],
            priority_val,
            safe_dist / 100.0,  # Normalize distance
            1.0 if state['first_vehicle'] else 0.0
        ]
        state_features.extend(features)
    
    # Add global features: [total_waiting, total_vehicles, avg_priority]
    total_waiting = sum(s['waiting_vehicles'] for s in lanes_state.values())
    total_vehicles = sum(s['total_vehicles'] for s in lanes_state.values())
    priorities = [priority_manager.get_lane_priority(lid) for lid in lanes_state.keys()]
    priority_values = [p.value if hasattr(p, 'value') else int(p) for p in priorities]
    avg_priority = np.mean(priority_values)
    
    state_features.extend([total_waiting, total_vehicles, avg_priority])
    
    return np.array(state_features, dtype=np.float32)

