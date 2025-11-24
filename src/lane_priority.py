"""
Lane priority system for traffic signal override decisions.
"""
from enum import IntEnum


class LanePriority(IntEnum):
    """Lane priority levels (higher number = higher priority)."""
    VILLAGE_ROAD = 1
    REGULAR_ROAD = 2
    CONNECTING_HIGHWAY = 3
    HIGHWAY = 4


class LanePriorityManager:
    """Manages lane priorities and determines override order."""
    
    def __init__(self):
        """Initialize priority manager with default mappings."""
        self.lane_priorities = {}
        self.priority_keywords = {
            LanePriority.HIGHWAY: ['highway', 'motorway', 'expressway', 'freeway'],
            LanePriority.CONNECTING_HIGHWAY: ['connector', 'ramp', 'link', 'onramp', 'offramp'],
            LanePriority.REGULAR_ROAD: ['road', 'street', 'avenue', 'boulevard'],
            LanePriority.VILLAGE_ROAD: ['village', 'local', 'residential', 'lane']
        }
    
    def set_lane_priority(self, lane_id, priority):
        """
        Set priority for a specific lane.
        
        Args:
            lane_id: Lane ID
            priority: LanePriority enum value
        """
        self.lane_priorities[lane_id] = priority
    
    def get_lane_priority(self, lane_id):
        """
        Get priority for a lane.
        
        Args:
            lane_id: Lane ID
            
        Returns:
            LanePriority value
        """
        if lane_id in self.lane_priorities:
            return self.lane_priorities[lane_id]
        
        # Auto-detect based on lane name
        lane_id_lower = lane_id.lower()
        for priority, keywords in self.priority_keywords.items():
            if any(keyword in lane_id_lower for keyword in keywords):
                self.lane_priorities[lane_id] = priority
                return priority
        
        # Default to regular road
        default_priority = LanePriority.REGULAR_ROAD
        self.lane_priorities[lane_id] = default_priority
        return default_priority
    
    def compare_priorities(self, lane1_id, lane2_id):
        """
        Compare priorities of two lanes.
        
        Args:
            lane1_id: First lane ID
            lane2_id: Second lane ID
            
        Returns:
            -1 if lane1 < lane2, 0 if equal, 1 if lane1 > lane2
        """
        p1 = self.get_lane_priority(lane1_id)
        p2 = self.get_lane_priority(lane2_id)
        
        if p1 < p2:
            return -1
        elif p1 > p2:
            return 1
        else:
            return 0
    
    def get_priority_order(self, lane_ids):
        """
        Sort lanes by priority (highest first).
        
        Args:
            lane_ids: List of lane IDs
            
        Returns:
            Sorted list of lane IDs
        """
        return sorted(lane_ids, 
                     key=lambda x: self.get_lane_priority(x), 
                     reverse=True)
    
    def calculate_override_score(self, lane_id, waiting_count, other_lanes_empty):
        """
        Calculate override score for a lane.
        
        Args:
            lane_id: Lane ID
            waiting_count: Number of waiting vehicles
            other_lanes_empty: Boolean indicating if other lanes are empty
            
        Returns:
            Override score (higher = more likely to override)
        """
        priority = self.get_lane_priority(lane_id)
        base_score = priority.value * 10
        
        # Boost score if other lanes are empty
        if other_lanes_empty:
            base_score += 20
        
        # Boost score based on waiting vehicles (but not too much to avoid blocking)
        waiting_boost = min(waiting_count * 2, 10)
        base_score += waiting_boost
        
        return base_score
    
    def should_override(self, requesting_lane_id, other_lanes_state):
        """
        Determine if a lane should get override based on priority and state.
        
        Args:
            requesting_lane_id: Lane requesting override
            other_lanes_state: Dictionary of other lanes' states
            
        Returns:
            Boolean indicating if override should be granted
        """
        requesting_priority = self.get_lane_priority(requesting_lane_id)
        
        # Check if any higher priority lane has waiting vehicles
        for lane_id, state in other_lanes_state.items():
            if lane_id == requesting_lane_id:
                continue
            
            other_priority = self.get_lane_priority(lane_id)
            if other_priority > requesting_priority and state['waiting_vehicles'] > 0:
                return False
        
        return True

