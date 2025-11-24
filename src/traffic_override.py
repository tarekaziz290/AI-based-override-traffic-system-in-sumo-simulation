"""
Traffic signal override logic and management.
"""
import traci
import time
from typing import Dict, Optional


class TrafficSignalOverride:
    """Manages traffic signal overrides based on RL decisions."""
    
    def __init__(self, intersection_id, tls_id):
        """
        Initialize traffic signal override system.
        
        Args:
            intersection_id: Junction ID
            tls_id: Traffic light system ID
        """
        self.intersection_id = intersection_id
        self.tls_id = tls_id
        self.active_override = None  # (lane_id, start_time)
        self.override_duration = 30  # Maximum override duration in seconds
        self.original_program = None
        self.override_program = "override"
        self.override_history = []  # Track override events: [(start_time, end_time, lane_id, duration)]
        
    def get_current_phase(self):
        """Get current traffic light phase."""
        try:
            return traci.trafficlight.getPhase(self.tls_id)
        except:
            return None
    
    def get_phase_duration(self, phase):
        """Get duration of a specific phase."""
        try:
            program = traci.trafficlight.getCompleteRedYellowGreenDefinition(self.tls_id)
            if program and len(program) > 0:
                phases = program[0].phases
                if phase < len(phases):
                    return phases[phase].duration
        except:
            pass
        return 10.0  # Default duration
    
    def is_lane_green(self, lane_id):
        """Check if a lane currently has green signal."""
        try:
            # Get the link index for this lane
            links = traci.trafficlight.getControlledLinks(self.tls_id)
            current_phase = self.get_current_phase()
            
            if current_phase is None:
                return False
            
            # Check if any link from this lane is green in current phase
            for link_idx, link_list in enumerate(links):
                if link_list and len(link_list) > 0:
                    link_lane = link_list[0][0]  # Incoming lane
                    if link_lane == lane_id:
                        # Get state of this link in current phase
                        state = traci.trafficlight.getRedYellowGreenState(self.tls_id)
                        if link_idx < len(state):
                            return state[link_idx] == 'G' or state[link_idx] == 'g'
        except:
            pass
        return False
    
    def override_signal_for_lane(self, lane_id, duration=None):
        """
        Override traffic signal to green for a specific lane.
        
        Args:
            lane_id: Lane ID to override
            duration: Override duration in seconds (default: auto)
        """
        try:
            if duration is None:
                duration = self.override_duration
            
            # Save original program if not already saved
            if self.original_program is None:
                try:
                    self.original_program = traci.trafficlight.getProgram(self.tls_id)
                except:
                    self.original_program = "0"
            
            # Create override program with green for requested lane
            # This is simplified - in real implementation, you'd need to
            # properly configure the TLS program
            
            # For now, we'll use a simpler approach: set phase to green for the lane
            # Get controlled links
            links = traci.trafficlight.getControlledLinks(self.tls_id)
            
            # Find link index for this lane
            target_link_idx = None
            for link_idx, link_list in enumerate(links):
                if link_list and len(link_list) > 0:
                    link_lane = link_list[0][0]
                    if link_lane == lane_id:
                        target_link_idx = link_idx
                        break
            
            if target_link_idx is not None:
                # Set state to green for this link
                current_state = traci.trafficlight.getRedYellowGreenState(self.tls_id)
                new_state = list(current_state)
                
                # Set target link to green
                if target_link_idx < len(new_state):
                    new_state[target_link_idx] = 'G'
                    # Set other conflicting links to red
                    for i, state in enumerate(new_state):
                        if i != target_link_idx and state in ['G', 'g']:
                            new_state[i] = 'r'
                
                # Set the new state
                traci.trafficlight.setRedYellowGreenState(self.tls_id, ''.join(new_state))
                
                current_time = traci.simulation.getTime()
                self.active_override = (lane_id, current_time)
                print(f"[OVERRIDE START] Time: {current_time:.2f}s | Lane: {lane_id} | Signal changed to GREEN")
        except Exception as e:
            print(f"Error overriding signal: {e}")
    
    def check_override_completion(self, sensor):
        """
        Check if override should be ended (vehicle crossed or timeout).
        
        Args:
            sensor: IntersectionSensor instance
            
        Returns:
            Boolean indicating if override should end
        """
        if self.active_override is None:
            return False
        
        lane_id, start_time = self.active_override
        current_time = traci.simulation.getTime()
        
        # Check timeout
        if current_time - start_time > self.override_duration:
            return True
        
        # Check if vehicle has crossed
        lane_state = sensor.get_lane_state(lane_id)
        if lane_state['waiting_vehicles'] == 0:
            # Check if there are vehicles crossing
            crossing = sensor.get_crossing_vehicles(lane_id)
            if len(crossing) == 0:
                return True
        
        return False
    
    def end_override(self):
        """End current override and restore normal traffic signals."""
        if self.active_override is None:
            return
        
        try:
            lane_id, start_time = self.active_override
            current_time = traci.simulation.getTime()
            duration = current_time - start_time
            
            # Restore original program
            if self.original_program:
                traci.trafficlight.setProgram(self.tls_id, self.original_program)
            
            # Reset to normal phase cycle
            # The traffic light will automatically continue with its program
            
            # Record override history
            self.override_history.append((start_time, current_time, lane_id, duration))
            
            print(f"[OVERRIDE END] Time: {current_time:.2f}s | Lane: {lane_id} | Duration: {duration:.2f}s | Signal restored to NORMAL")
            
            self.active_override = None
            self.original_program = None
        except Exception as e:
            print(f"Error ending override: {e}")
    
    def get_override_statistics(self):
        """Get statistics about override events."""
        if not self.override_history:
            return {
                'total_overrides': 0,
                'total_duration': 0.0,
                'avg_duration': 0.0,
                'min_duration': 0.0,
                'max_duration': 0.0
            }
        
        durations = [event[3] for event in self.override_history]
        return {
            'total_overrides': len(self.override_history),
            'total_duration': sum(durations),
            'avg_duration': sum(durations) / len(durations),
            'min_duration': min(durations),
            'max_duration': max(durations),
            'history': self.override_history
        }
    
    def can_override(self, requesting_lane_id, all_lanes_state, safe_distance, priority_manager):
        """
        Check if override is safe and should be granted.
        
        Args:
            requesting_lane_id: Lane requesting override
            all_lanes_state: All lanes' states
            safe_distance: Safe distance for the requesting lane
            priority_manager: LanePriorityManager instance
            
        Returns:
            Boolean indicating if override can be granted
        """
        # Check if already overriding
        if self.active_override is not None:
            return False
        
        # Check if requesting lane has waiting vehicles
        requesting_state = all_lanes_state.get(requesting_lane_id)
        if not requesting_state or requesting_state['waiting_vehicles'] == 0:
            return False
        
        # Check if requesting lane already has green
        if self.is_lane_green(requesting_lane_id):
            return False
        
        # Check if other lanes are empty (or have no crossing vehicles)
        other_lanes_empty = True
        for lane_id, state in all_lanes_state.items():
            if lane_id == requesting_lane_id:
                continue
            if state['crossing_vehicles'] > 0:
                other_lanes_empty = False
                break
            # Also check if other lanes have waiting vehicles at intersection
            if state['waiting_vehicles'] > 0:
                # Check priority
                if not priority_manager.should_override(requesting_lane_id, all_lanes_state):
                    return False
        
        # Check safe distance
        first_vehicle = requesting_state.get('first_vehicle')
        if first_vehicle:
            distance_to_intersection = first_vehicle.get('lane_position', 100)
            if distance_to_intersection < safe_distance:
                return False
        
        return other_lanes_empty

