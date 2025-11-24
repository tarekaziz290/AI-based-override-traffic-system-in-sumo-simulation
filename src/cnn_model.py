"""
CNN model for safe distance calculation using sensor data.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np


class SafeDistanceCNN(nn.Module):
    """
    Convolutional Neural Network for calculating safe crossing distances.
    Takes sensor data as input and outputs safe distance predictions.
    """
    
    def __init__(self, input_channels=4, hidden_dim=128):
        """
        Initialize CNN model.
        
        Args:
            input_channels: Number of input channels (vehicle count, speed, distance, priority)
            hidden_dim: Hidden dimension size
        """
        super(SafeDistanceCNN, self).__init__()
        
        # Convolutional layers for spatial feature extraction
        self.conv1 = nn.Conv1d(input_channels, 32, kernel_size=3, padding=1)
        self.conv2 = nn.Conv1d(32, 64, kernel_size=3, padding=1)
        self.conv3 = nn.Conv1d(64, 128, kernel_size=3, padding=1)
        
        # Pooling
        self.pool = nn.AdaptiveAvgPool1d(1)
        
        # Fully connected layers
        self.fc1 = nn.Linear(128, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim // 2)
        self.fc3 = nn.Linear(hidden_dim // 2, 1)  # Output: safe distance
        
        self.dropout = nn.Dropout(0.2)
        self.relu = nn.ReLU()
        
    def forward(self, x):
        """
        Forward pass.
        
        Args:
            x: Input tensor of shape (batch, channels, sequence_length)
            
        Returns:
            Safe distance prediction
        """
        # Convolutional layers
        x = self.relu(self.conv1(x))
        x = self.relu(self.conv2(x))
        x = self.relu(self.conv3(x))
        
        # Global pooling
        x = self.pool(x)
        x = x.squeeze(-1)  # Remove sequence dimension
        
        # Fully connected layers
        x = self.relu(self.fc1(x))
        x = self.dropout(x)
        x = self.relu(self.fc2(x))
        x = self.dropout(x)
        x = self.fc3(x)
        
        # Ensure positive distance
        x = F.relu(x) + 5.0  # Minimum safe distance of 5 meters
        
        return x
    
    def predict_safe_distance(self, sensor_data):
        """
        Predict safe distance from sensor data.
        
        Args:
            sensor_data: Dictionary or array with sensor readings
            
        Returns:
            Safe distance in meters
        """
        self.eval()
        with torch.no_grad():
            # Convert sensor data to tensor
            if isinstance(sensor_data, dict):
                # Extract features: [vehicle_count, avg_speed, min_distance, priority]
                features = np.array([
                    sensor_data.get('vehicle_count', 0),
                    sensor_data.get('avg_speed', 0),
                    sensor_data.get('min_distance', 100),
                    sensor_data.get('priority', 2)
                ])
            else:
                features = np.array(sensor_data)
            
            # Normalize features
            features = features.reshape(1, -1, 1)  # (batch, channels, sequence)
            features = torch.FloatTensor(features)
            
            # Predict
            distance = self.forward(features)
            return distance.item()
    
    def save_model(self, filepath):
        """Save model to file."""
        torch.save(self.state_dict(), filepath)
    
    def load_model(self, filepath):
        """Load model from file."""
        self.load_state_dict(torch.load(filepath))
        self.eval()


class SafeDistanceCalculator:
    """Wrapper class for safe distance calculation using CNN and rule-based methods."""
    
    def __init__(self, model_path=None):
        """
        Initialize calculator.
        
        Args:
            model_path: Path to trained CNN model (optional)
        """
        self.model = SafeDistanceCNN()
        if model_path:
            try:
                self.model.load_model(model_path)
            except:
                print("Warning: Could not load model, using default weights")
        self.use_cnn = model_path is not None
    
    def calculate_safe_distance(self, vehicle_data, lane_state):
        """
        Calculate safe distance using CNN or rule-based method.
        
        Args:
            vehicle_data: Vehicle information dictionary
            lane_state: Lane state from sensor
            
        Returns:
            Safe distance in meters
        """
        if self.use_cnn and vehicle_data:
            # Prepare sensor data for CNN
            sensor_data = {
                'vehicle_count': lane_state['total_vehicles'],
                'avg_speed': np.mean([v['speed'] for v in lane_state['vehicles']]) if lane_state['vehicles'] else 0,
                'min_distance': vehicle_data.get('lane_position', 100),
                'priority': 2  # Default priority
            }
            
            cnn_distance = self.model.predict_safe_distance(sensor_data)
            
            # Combine with rule-based calculation
            rule_distance = self._rule_based_distance(vehicle_data)
            
            # Weighted average (70% CNN, 30% rule-based)
            safe_distance = 0.7 * cnn_distance + 0.3 * rule_distance
        else:
            safe_distance = self._rule_based_distance(vehicle_data)
        
        return max(10.0, safe_distance)  # Minimum 10 meters
    
    def _rule_based_distance(self, vehicle_data):
        """Calculate safe distance using rule-based method."""
        if not vehicle_data:
            return 20.0
        
        speed = vehicle_data.get('speed', 0)
        reaction_time = 1.5
        deceleration = 3.0
        
        stopping_distance = (speed * reaction_time) + (speed ** 2) / (2 * deceleration)
        safety_margin = 5.0
        
        return stopping_distance + safety_margin

