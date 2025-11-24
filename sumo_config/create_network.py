"""
Script to create a basic 4-lane intersection network for SUMO.
Run this script to generate the network files.
"""
import subprocess
import os
import sys

def create_network():
    """Create SUMO network using netgenerate."""
    
    # Create a simple 4-way intersection
    # This creates a grid network with one intersection
    
    print("Creating SUMO network...")
    
    # Use netgenerate to create a simple grid
    cmd = [
        "netgenerate",
        "--grid",
        "--grid.x-number", "3",
        "--grid.y-number", "3",
        "--grid.length", "200",
        "--default.lanenumber", "2",  # 2 lanes per direction = 4 lanes total
        "--output-file", "intersection.net.xml"
    ]
    
    try:
        subprocess.run(cmd, check=True, cwd="sumo_config")
        print("Network created: sumo_config/intersection.net.xml")
    except subprocess.CalledProcessError as e:
        print(f"Error creating network: {e}")
        print("\nTrying alternative method...")
        create_network_manual()
    except FileNotFoundError:
        print("Error: netgenerate not found. Please install SUMO and add it to PATH.")
        print("\nCreating manual network definition...")
        create_network_manual()

def create_network_manual():
    """Create network manually using Python."""
    print("Creating manual network definition...")
    print("Note: You'll need to use SUMO's netedit to create a proper network.")
    print("Or use the provided .net.xml file if available.")
    
    # Create a basic .net.xml structure (simplified)
    # In practice, you should use SUMO's tools or netedit
    
    network_xml = """<?xml version="1.0" encoding="UTF-8"?>
<net version="1.9" junctionCornerDetail="5" limitTurnSpeed="5.50" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/net_file.xsd">
    <!-- This is a placeholder. Use SUMO's netedit or netgenerate to create actual network -->
    <location netOffset="0.00,0.00" convBoundary="0.00,0.00,1000.00,1000.00" origBoundary="-100.00,-100.00,100.00,100.00" projParameter="!"/>
    <edge id="edge0" from="junction0" to="junction1" priority="1" numLanes="2" speed="13.89">
        <lane id="edge0_0" index="0" speed="13.89" length="200.00" shape="0.00,0.00 200.00,0.00"/>
        <lane id="edge0_1" index="1" speed="13.89" length="200.00" shape="0.00,3.50 200.00,3.50"/>
    </edge>
</net>"""
    
    with open("sumo_config/intersection.net.xml", "w") as f:
        f.write(network_xml)
    
    print("Placeholder network file created.")
    print("Please use SUMO's netedit to create a proper 4-lane intersection:")

if __name__ == "__main__":
    os.makedirs("sumo_config", exist_ok=True)
    create_network()

