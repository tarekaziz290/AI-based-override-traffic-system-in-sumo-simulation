# Setting Up SUMO Network

This guide explains how to create the SUMO network for the traffic signal override system.

## Option 1: Using SUMO's netedit (Recommended)

1. **Install SUMO**: Download from https://www.eclipse.org/sumo/
2. **Open netedit**: Run `netedit` from command line
3. **Create 4-lane intersection**:
   - Create a 4-way intersection
   - Ensure each approach has 2 lanes (total 4 lanes per direction)
   - Add traffic lights at the intersection
   - Save as `sumo_config/intersection.net.xml`

## Option 2: Using netgenerate

Run the provided script:
```bash
python sumo_config/create_network.py
```

Then modify the network in netedit to add proper traffic lights.

## Option 3: Use Existing Network

If you have an existing SUMO network:
1. Copy your `.net.xml` file to `sumo_config/intersection.net.xml`
2. Update `intersection.sumocfg` to match your network structure
3. Update route files in `intersection.rou.xml`
4. Update traffic light configuration in `intersection.add.xml`

## Network Requirements

- **4-lane intersection**: Each approach should have 2 lanes
- **Traffic lights**: Must have a traffic light system (TLS) at the intersection
- **Junction ID**: The intersection junction should be identifiable (default: "intersection")
- **Lane naming**: Lanes should be named to indicate priority (highway, connector, regular, village)

## Lane Priority Configuration

After creating the network, update lane priorities in `main.py` or use the auto-detection based on lane names:
- Highway lanes: names containing "highway", "motorway", "expressway"
- Connecting highway: names containing "connector", "ramp", "link"
- Regular road: default
- Village road: names containing "village", "local", "residential"

## Testing the Network

1. Test the network in SUMO-GUI:
```bash
sumo-gui -c sumo_config/intersection.sumocfg
```

2. Verify:
   - Traffic lights are working
   - Vehicles can spawn and move
   - All lanes are properly connected

