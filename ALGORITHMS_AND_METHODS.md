# Python Methods and Algorithms Used in Traffic Signal Override Project

## Overview
This project implements an intelligent traffic management system using **Reinforcement Learning (RL)** and **Convolutional Neural Networks (CNN)** to override traffic signals based on safe distance calculations and lane priorities.

---

## 1. Core Algorithms

### 1.1 Deep Q-Network (DQN) - Reinforcement Learning
**Location**: `src/rl_agent.py`

**Algorithm**: Deep Q-Learning with Experience Replay and Target Network

**Key Components**:
- **Q-Network**: Deep neural network that approximates Q-values (action-value function)
- **Target Network**: Separate network for stable Q-value estimation
- **Experience Replay**: Stores past experiences in a replay buffer (deque with maxlen=10000)
- **Epsilon-Greedy Policy**: Balances exploration vs exploitation
  - Starts with ε=1.0 (100% exploration)
  - Decays to ε_min=0.01 (1% exploration)
  - Decay rate: 0.995 per training step

**Mathematical Formulation**:
```
Q(s,a) = r + γ * max(Q_target(s', a'))
Loss = MSE(Q_current(s,a), Q_target(s,a))
```

**Python Methods**:
- `DQNAgent.act()`: Epsilon-greedy action selection
- `DQNAgent.remember()`: Store experience tuple (state, action, reward, next_state, done)
- `DQNAgent.replay()`: Train on batch of experiences using Bellman equation
- `DQNAgent.update_target_network()`: Periodically sync target network (every 100 steps)

**Hyperparameters**:
- Learning rate: 0.001
- Discount factor (γ): 0.95
- Batch size: 64
- Memory size: 10,000 experiences
- Target network update frequency: 100 steps

---

### 1.2 Convolutional Neural Network (CNN) - Safe Distance Prediction
**Location**: `src/cnn_model.py`

**Architecture**: 1D CNN with Fully Connected Layers

**Network Structure**:
```
Input (4 channels) → Conv1D(32) → Conv1D(64) → Conv1D(128) 
→ AdaptiveAvgPool1d → FC(128) → FC(64) → FC(1) → Output
```

**Input Features**:
- Vehicle count
- Average speed
- Minimum distance
- Lane priority

**Python Methods**:
- `SafeDistanceCNN.forward()`: Forward pass through CNN
- `SafeDistanceCNN.predict_safe_distance()`: Inference method
- `SafeDistanceCalculator.calculate_safe_distance()`: Hybrid CNN + rule-based calculation

**Activation Functions**:
- ReLU for hidden layers
- ReLU + offset (min 5m) for output (ensures positive distance)

**Regularization**:
- Dropout: 0.2 (20% neurons dropped during training)

---

### 1.3 Rule-Based Safe Distance Calculation
**Location**: `src/cnn_model.py` (SafeDistanceCalculator._rule_based_distance)

**Algorithm**: Physics-based stopping distance calculation

**Formula**:
```
Stopping Distance = (v × t_reaction) + (v² / (2 × a_deceleration))
Safe Distance = Stopping Distance + Safety Margin
```

**Parameters**:
- Reaction time: 1.5 seconds
- Deceleration rate: 3.0 m/s²
- Safety margin: 5.0 meters

**Hybrid Approach**:
- 70% CNN prediction + 30% rule-based calculation
- Falls back to 100% rule-based if CNN model not available

---

## 2. Python Libraries and Frameworks

### 2.1 Deep Learning
- **PyTorch** (`torch`): Neural network framework
  - `nn.Module`: Base class for neural networks
  - `nn.Linear`: Fully connected layers
  - `nn.Conv1d`: 1D convolutional layers
  - `nn.ReLU`, `nn.Dropout`: Activation and regularization
  - `optim.Adam`: Adam optimizer for gradient descent
  - `nn.MSELoss`: Mean Squared Error loss function

### 2.2 Numerical Computing
- **NumPy** (`numpy`): Array operations and mathematical computations
  - Array creation and manipulation
  - Statistical functions (mean, sum, etc.)
  - Data type conversions

### 2.3 Traffic Simulation
- **TraCI** (Traffic Control Interface): SUMO's Python API
  - `traci.start()`: Initialize SUMO connection
  - `traci.simulationStep()`: Advance simulation
  - `traci.vehicle.*`: Vehicle information and control
  - `traci.lane.*`: Lane information
  - `traci.junction.*`: Junction information
  - `traci.trafficlight.*`: Traffic light control

### 2.4 Data Structures
- **collections.deque**: Efficient FIFO buffer for experience replay
- **enum.IntEnum**: Lane priority enumeration

---

## 3. Key Python Methods by Module

### 3.1 Main Simulation (`main.py`)

**Class**: `TrafficOverrideSimulation`

**Key Methods**:
- `__init__()`: Initialize all components (sensor, RL agent, CNN, override manager)
- `setup_lane_priorities()`: Configure lane priorities based on names
- `calculate_reward()`: Reward function for RL agent
  - +10.0: Successful override and vehicle crossing
  - -1.0: Override attempt denied
  - -2.0: Unnecessary override (lane already green)
  - -0.1 per waiting vehicle: Penalty for traffic congestion
- `run_step()`: Single simulation step
  1. Get lane states from sensors
  2. Calculate safe distances
  3. Create state vector
  4. RL agent selects action
  5. Execute override if conditions met
  6. Calculate reward
  7. Store experience and train
- `run_simulation()`: Main simulation loop (10,000 steps)

---

### 3.2 Sensor System (`src/sensor.py`)

**Class**: `IntersectionSensor`

**Key Methods**:
- `get_intersection_lanes()`: Get all lanes connected to intersection
- `get_vehicles_in_lane()`: Detect vehicles within detection range (100m)
- `get_distance_to_intersection()`: Calculate distance from vehicle to intersection
- `get_safe_distance()`: Calculate safe distance using physics formula
- `get_crossing_vehicles()`: Identify vehicles crossing intersection (>80% of lane)
- `get_lane_state()`: Comprehensive lane state dictionary
  - Total vehicles
  - Waiting vehicles (speed < 0.5 m/s)
  - Crossing vehicles
  - First waiting vehicle
- `get_all_lanes_state()`: Get states for all lanes

**Algorithms Used**:
- Distance calculation: Euclidean distance
- Vehicle filtering: Speed-based classification
- Position tracking: Lane position relative to intersection

---

### 3.3 Lane Priority System (`src/lane_priority.py`)

**Class**: `LanePriorityManager`

**Priority Levels** (IntEnum):
1. VILLAGE_ROAD = 1
2. REGULAR_ROAD = 2
3. CONNECTING_HIGHWAY = 3
4. HIGHWAY = 4

**Key Methods**:
- `set_lane_priority()`: Manually set lane priority
- `get_lane_priority()`: Get priority (auto-detects from lane name if not set)
- `compare_priorities()`: Compare two lane priorities
- `get_priority_order()`: Sort lanes by priority (highest first)
- `calculate_override_score()`: Scoring algorithm for override decisions
  - Base score = priority × 10
  - +20 if other lanes empty
  - +2 per waiting vehicle (max +10)
- `should_override()`: Decision logic based on priority hierarchy

**Algorithm**: Priority-based decision making with keyword matching

---

### 3.4 Traffic Override (`src/traffic_override.py`)

**Class**: `TrafficSignalOverride`

**Key Methods**:
- `is_lane_green()`: Check if lane currently has green signal
- `override_signal_for_lane()`: Override traffic signal to green
  - Finds link index for lane
  - Sets target link to green ('G')
  - Sets conflicting links to red ('r')
- `check_override_completion()`: Determine if override should end
  - Timeout check (max 30 seconds)
  - Vehicle crossing completion check
- `can_override()`: Safety and priority validation
  - Checks if other lanes are empty
  - Validates safe distance
  - Verifies priority conditions
- `end_override()`: Restore normal traffic signals
- `get_override_statistics()`: Statistics about override events

**Algorithm**: State machine for traffic signal control

---

### 3.5 State Vector Creation (`src/rl_agent.py`)

**Function**: `create_state_vector()`

**State Features** (per lane):
1. Waiting vehicle count
2. Total vehicle count
3. Lane priority (1-4)
4. Safe distance (normalized to 0-1)
5. Has first vehicle (binary: 0 or 1)

**Global Features**:
1. Total waiting vehicles
2. Total vehicles
3. Average priority

**State Dimension**: `(num_lanes × 5) + 3`

**Normalization**: Safe distances normalized by dividing by 100.0

---

## 4. Training Algorithm Flow

```
1. Initialize:
   - DQN networks (Q-network and target network)
   - Replay buffer (deque, maxlen=10000)
   - Epsilon = 1.0 (full exploration)

2. For each simulation step:
   a. Observe state (lane states, safe distances)
   b. Select action using epsilon-greedy:
      - Random (ε probability)
      - Q-network argmax (1-ε probability)
   c. Execute action (override or no-op)
   d. Observe reward and next state
   e. Store experience: (state, action, reward, next_state, done)
   f. If memory > batch_size:
      - Sample random batch
      - Compute Q-targets using target network
      - Update Q-network using MSE loss
      - Decay epsilon
      - Periodically update target network

3. Save models after training
```

---

## 5. Data Flow

```
SUMO Simulation
    ↓
TraCI API (vehicle/lane/junction data)
    ↓
IntersectionSensor (sensor readings)
    ↓
SafeDistanceCalculator (CNN + rule-based)
    ↓
State Vector Creation (feature engineering)
    ↓
DQN Agent (action selection)
    ↓
TrafficSignalOverride (signal control)
    ↓
SUMO Simulation (updated signals)
```

---

## 6. Key Algorithms Summary

| Algorithm | Purpose | Location |
|-----------|---------|----------|
| **Deep Q-Learning (DQN)** | Learn optimal override decisions | `src/rl_agent.py` |
| **Experience Replay** | Stabilize training with past experiences | `src/rl_agent.py` |
| **Epsilon-Greedy** | Balance exploration/exploitation | `src/rl_agent.py` |
| **1D CNN** | Predict safe crossing distances | `src/cnn_model.py` |
| **Physics-based Distance** | Rule-based safe distance calculation | `src/cnn_model.py` |
| **Priority Queue Logic** | Lane priority management | `src/lane_priority.py` |
| **State Machine** | Traffic signal override control | `src/traffic_override.py` |
| **Sensor Fusion** | Combine multiple sensor readings | `src/sensor.py` |

---

## 7. Optimization Techniques

1. **Gradient Descent**: Adam optimizer (adaptive learning rate)
2. **Regularization**: Dropout (0.2) to prevent overfitting
3. **Target Network**: Separate network for stable Q-value targets
4. **Experience Replay**: Random sampling from past experiences
5. **Epsilon Decay**: Gradual reduction of exploration
6. **Feature Normalization**: Safe distances normalized to [0,1]

---

## 8. Performance Metrics

The system tracks:
- **Total override attempts**: Number of override requests
- **Successful overrides**: Overrides that led to vehicle crossing
- **Override duration**: Time each override was active
- **Episode reward**: Cumulative reward per episode
- **Training loss**: MSE loss during Q-network training
- **Success rate**: Percentage of successful overrides

---

## 9. File Structure and Dependencies

```
main.py                    # Main simulation loop
src/
  ├── rl_agent.py          # DQN implementation
  ├── cnn_model.py         # CNN for safe distance
  ├── sensor.py            # Sensor system
  ├── lane_priority.py     # Priority management
  └── traffic_override.py  # Signal override logic
```

**External Dependencies**:
- SUMO (Traffic simulation)
- PyTorch (Deep learning)
- NumPy (Numerical computing)
- Python standard library (collections, enum, pathlib)

---

This project demonstrates a complete **Reinforcement Learning** pipeline with **Deep Learning** components for intelligent traffic management, combining **model-free RL** (DQN) with **supervised learning** (CNN) in a hybrid approach.

