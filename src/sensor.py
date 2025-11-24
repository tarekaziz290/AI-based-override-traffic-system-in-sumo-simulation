"""
Sensor system for measuring distances and detecting vehicles at intersections.
"""
import numpy as np
import traci


class IntersectionSensor:
    """Virtual sensor system to measure distances and detect vehicles."""
    
    def __init__(self, intersection_id, detection_range=100.0):
        """
        Initialize intersection sensor.
        
        Args:
            intersection_id: ID of the intersection/junction
            detection_range: Maximum detection range in meters
        """
        self.intersection_id = intersection_id
        self.detection_range = detection_range
        self.lane_ids = []
        
    def get_intersection_lanes(self):
        """Get all lanes connected to the intersection."""
        if not self.lane_ids:
            try:
                # Get all incoming edges
                incoming_edges = traci.junction.getIncomingEdges(self.intersection_id)
                # Get lanes from edges
                self.lane_ids = []
                for edge_id in incoming_edges:
                    try:
                        lane_count = traci.edge.getLaneNumber(edge_id)
                        for lane_idx in range(lane_count):
                            lane_id = f"{edge_id}_{lane_idx}"
                            self.lane_ids.append(lane_id)
                    except:
                        pass
            except Exception as e:
                print(f"Warning: Could not get lanes for junction {self.intersection_id}: {e}")
                # Fallback: get all edges and their lanes
                try:
                    all_edges = traci.edge.getIDList()
                    for edge_id in all_edges:
                        try:
                            lane_count = traci.edge.getLaneNumber(edge_id)
                            for lane_idx in range(lane_count):
                                lane_id = f"{edge_id}_{lane_idx}"
                                self.lane_ids.append(lane_id)
                        except:
                            pass
                except:
                    pass
        return self.lane_ids
    
    def get_vehicles_in_lane(self, lane_id):
        """Get all vehicles in a specific lane within detection range."""
        vehicles = []
        try:
            lane_vehicles = traci.lane.getLastStepVehicleIDs(lane_id)
            for veh_id in lane_vehicles:
                pos = traci.vehicle.getPosition(veh_id)
                lane_pos = traci.vehicle.getLanePosition(veh_id)
                # Check if vehicle is within detection range
                if lane_pos <= self.detection_range:
                    vehicles.append({
                        'id': veh_id,
                        'position': pos,
                        'lane_position': lane_pos,
                        'speed': traci.vehicle.getSpeed(veh_id),
                        'lane_id': lane_id
                    })
        except:
            pass
        return vehicles
    
    def get_distance_to_intersection(self, vehicle_id, lane_id):
        """Calculate distance from vehicle to intersection center."""
        try:
            lane_pos = traci.vehicle.getLanePosition(vehicle_id)
            lane_length = traci.lane.getLength(lane_id)
            distance = lane_length - lane_pos
            return max(0, distance)
        except:
            return float('inf')
    
    def get_safe_distance(self, vehicle_id, lane_id):
        """
        Calculate safe distance considering vehicle speed and reaction time.
        
        Args:
            vehicle_id: ID of the vehicle
            lane_id: Lane ID
            
        Returns:
            Safe distance in meters
        """
        try:
            speed = traci.vehicle.getSpeed(vehicle_id)  # m/s
            max_speed = traci.vehicle.getMaxSpeed(vehicle_id)
            
            # Reaction time (seconds)
            reaction_time = 1.5
            
            # Deceleration rate (m/s^2)
            deceleration = 3.0
            
            # Calculate stopping distance: v*t + v^2/(2*a)
            stopping_distance = (speed * reaction_time) + (speed ** 2) / (2 * deceleration)
            
            # Add safety margin
            safety_margin = 5.0
            
            safe_distance = stopping_distance + safety_margin
            
            return safe_distance
        except:
            return 20.0  # Default safe distance
    
    def get_crossing_vehicles(self, lane_id):
        """Get vehicles that are currently crossing the intersection."""
        crossing_vehicles = []
        try:
            vehicles = self.get_vehicles_in_lane(lane_id)
            for veh in vehicles:
                lane_pos = veh['lane_position']
                lane_length = traci.lane.getLength(lane_id)
                # If vehicle is past 80% of lane, consider it crossing
                if lane_pos > lane_length * 0.8:
                    crossing_vehicles.append(veh)
        except:
            pass
        return crossing_vehicles
    
    def get_lane_state(self, lane_id):
        """
        Get comprehensive state of a lane.
        
        Returns:
            Dictionary with lane state information
        """
        try:
            vehicles = self.get_vehicles_in_lane(lane_id)
            waiting_vehicles = [v for v in vehicles if v['speed'] < 0.5]
            crossing_vehicles = self.get_crossing_vehicles(lane_id)
            
            # Get first waiting vehicle
            first_vehicle = None
            if waiting_vehicles:
                first_vehicle = min(waiting_vehicles, key=lambda x: x['lane_position'])
            
            return {
                'lane_id': lane_id,
                'total_vehicles': len(vehicles),
                'waiting_vehicles': len(waiting_vehicles),
                'crossing_vehicles': len(crossing_vehicles),
                'first_vehicle': first_vehicle,
                'vehicles': vehicles
            }
        except:
            return {
                'lane_id': lane_id,
                'total_vehicles': 0,
                'waiting_vehicles': 0,
                'crossing_vehicles': 0,
                'first_vehicle': None,
                'vehicles': []
            }
    
    def get_all_lanes_state(self):
        """Get state of all lanes at the intersection."""
        lanes = self.get_intersection_lanes()
        states = {}
        for lane_id in lanes:
            states[lane_id] = self.get_lane_state(lane_id)
        return states

