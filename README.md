# SUMO Traffic Signal Override using RL and CNN

An intelligent traffic management system that uses Reinforcement Learning (RL) and Convolutional Neural Networks (CNN) to override traffic signals based on safe distance calculations and lane priority.

## Features

- **Smart Signal Override**: Automatically overrides red signals when other lanes are empty and safe distance is maintained
- **Safe Distance Calculation**: Uses CNN model with sensor data to calculate safe crossing distances
- **Lane Priority System**: Considers lane types (Highway > Connecting Highway > Regular Road > Village Road)
- **Crowdness Awareness**: Takes into account the number of waiting vehicles in each lane
- **Sensor-Based Detection**: Real-time distance measurement using virtual sensors

## Project Structure

```
.
├── sumo_config/          # SUMO network and configuration files
├── models/              # Trained RL and CNN models
├── src/
│   ├── rl_agent.py      # Reinforcement Learning agent
│   ├── cnn_model.py     # CNN for safe distance calculation
│   ├── sensor.py        # Sensor system for distance measurement
│   ├── traffic_override.py  # Traffic signal override logic
│   └── lane_priority.py # Lane priority management
├── main.py              # Main simulation script
└── requirements.txt     # Python dependencies

```

## Installation

1. Install SUMO: Download from https://www.eclipse.org/sumo/
2. Add SUMO to your system PATH
3. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

## How It Works

1. **Sensor System**: Continuously monitors vehicle positions and distances at intersections
2. **CNN Model**: Processes sensor data to calculate safe crossing distances
3. **RL Agent**: Makes decisions on whether to override traffic signals based on:
   - Safe distance calculations
   - Lane crowdness
   - Lane priority
   - Current traffic state
4. **Override Logic**: Temporarily changes signals to green when conditions are met
5. **Normal Operation**: Returns to regular traffic signal cycle after override

## Lane Priority

- **Highway**: Highest priority
- **Connecting Highway**: High priority
- **Regular Road**: Medium priority
- **Village Road**: Lowest priority

# AI-based-override-traffic-system-in-sumo-simulation
