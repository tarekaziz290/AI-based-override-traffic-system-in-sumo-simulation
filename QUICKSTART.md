# Quick Start Guide

## Prerequisites

1. **Python 3.8+** installed
2. **SUMO** installed and added to system PATH
   - Download from: https://www.eclipse.org/sumo/
   - Verify installation: `sumo --version`

## Installation Steps

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Verify Setup

```bash
python test_simulation.py
```

This will check:
- Python dependencies
- SUMO installation
- Project files

### 3. Create SUMO Network

You have three options:

#### Option A: Use SUMO's netedit (Recommended)
1. Open `netedit` from command line
2. Create a 4-way intersection with 2 lanes per approach
3. Add traffic lights
4. Save as `sumo_config/intersection.net.xml`

#### Option B: Use netgenerate
```bash
cd sumo_config
python create_network.py
```

#### Option C: Use existing network
- Copy your `.net.xml` file to `sumo_config/intersection.net.xml`
- Update configuration files accordingly

### 4. Update Configuration Files

Edit these files based on your network:
- `sumo_config/intersection.sumocfg` - Main SUMO config
- `sumo_config/intersection.rou.xml` - Vehicle routes
- `sumo_config/intersection.add.xml` - Traffic light configuration

### 5. Configure Lane Priorities

In `main.py`, update the `setup_lane_priorities()` method to match your lane naming:
- Highway lanes: names with "highway", "motorway"
- Connecting highway: names with "connector", "ramp"
- Regular road: default
- Village road: names with "village", "local"

### 6. Run Simulation

```bash
python main.py sumo_config/intersection.sumocfg
```

Or if using default path:
```bash
python main.py
```

## How It Works

1. **Sensor System**: Monitors vehicles at intersection
2. **CNN Model**: Calculates safe crossing distances
3. **RL Agent**: Decides when to override signals
4. **Override Logic**: Temporarily changes signals when:
   - A lane has red signal with waiting cars
   - Other lanes are empty
   - Safe distance is maintained
   - Priority conditions are met

## Training the Models

The system trains automatically during simulation:
- **RL Agent**: Learns optimal override decisions
- **CNN Model**: Can be pre-trained or learns during simulation

To save trained models:
```python
simulation.save_models("models/")
```

## Troubleshooting

### SUMO not found
- Ensure SUMO is installed
- Add SUMO to system PATH
- On Windows: Add SUMO bin directory to PATH

### Network errors
- Verify network file exists
- Check junction and traffic light IDs match
- Use SUMO-GUI to test network: `sumo-gui -c sumo_config/intersection.sumocfg`

### Import errors
- Install all dependencies: `pip install -r requirements.txt`
- Ensure Python 3.8+ is used

## Next Steps

- Adjust RL hyperparameters in `src/rl_agent.py`
- Modify CNN architecture in `src/cnn_model.py`
- Tune safe distance calculations in `src/sensor.py`
- Customize reward function in `main.py`

