"""
Fixed Obstacle Management System
Handles static obstacles in the highway simulation
"""

import json
import random

class FixedObstacle:
    def __init__(self, lane, position_y, obstacle_type="rock", width=40, height=40):
        self.lane = lane
        self.position_y = position_y  # Position on the road (from top)
        self.obstacle_type = obstacle_type
        self.width = width
        self.height = height
        self.detected = False
        self.warning_issued = False
        
    def to_dict(self):
        return {
            "lane": self.lane,
            "position_y": self.position_y,
            "type": self.obstacle_type,
            "width": self.width,
            "height": self.height,
            "detected": self.detected,
            "warning_issued": self.warning_issued
        }

class ObstacleManager:
    def __init__(self):
        self.obstacles = []
        self.obstacle_types = ["rock", "divider", "barrier", "cone"]
        self.lane_positions = [160, 300, 440]  # Same as lanes in script.js
        self.obstacle_count = 0
        
    def generate_obstacles(self, count=3):
        """Generate fixed obstacles at random positions"""
        self.obstacles = []
        lane_positions = [0, 1, 2]  # Lane indices
        
        for _ in range(count):
            lane = random.choice(lane_positions)
            position_y = random.randint(-1500, -500)  # Start above visible area
            obstacle_type = random.choice(self.obstacle_types)
            
            obstacle = FixedObstacle(
                lane=lane,
                position_y=position_y,
                obstacle_type=obstacle_type
            )
            self.obstacles.append(obstacle)
            self.obstacle_count += 1
            
    def update_obstacles(self, road_position):
        """Update obstacle positions as road moves"""
        for obstacle in self.obstacles:
            # Move obstacles down with the road
            obstacle.position_y += road_position
            
            # If obstacle goes past bottom, reset it to top
            if obstacle.position_y > 800:
                obstacle.position_y = random.randint(-2000, -800)
                obstacle.lane = random.choice([0, 1, 2])
                obstacle.obstacle_type = random.choice(self.obstacle_types)
                obstacle.detected = False
                obstacle.warning_issued = False
    
    def check_collision(self, car_lane, car_y, car_width=50, car_height=120):
        """Check if car collides with any obstacle"""
        for obstacle in self.obstacles:
            if obstacle.lane == car_lane:
                # Check vertical overlap
                if (car_y < obstacle.position_y + obstacle.height and 
                    car_y + car_height > obstacle.position_y):
                    return obstacle
        return None
    
    def check_proximity(self, car_lane, car_y, warning_distance=200):
        """Check if obstacles are nearby and issue warnings"""
        warnings = []
        
        for obstacle in self.obstacles:
            distance = obstacle.position_y - car_y
            
            # Check if obstacle is in same lane and approaching
            if obstacle.lane == car_lane and 0 < distance < warning_distance:
                if not obstacle.warning_issued:
                    warnings.append({
                        "type": "warning",
                        "message": f"{obstacle.obstacle_type.upper()} ahead in lane {obstacle.lane + 1}",
                        "distance": int(distance),
                        "suggested_action": "Slow down or change lane",
                        "obstacle": obstacle
                    })
                    obstacle.warning_issued = True
                else:
                    warnings.append({
                        "type": "alert",
                        "message": f"APPROACHING {obstacle.obstacle_type.upper()}!",
                        "distance": int(distance),
                        "suggested_action": "Take action immediately!",
                        "obstacle": obstacle
                    })
                    
        return warnings
    
    def get_obstacles_in_range(self, min_y, max_y):
        """Get obstacles within visible range"""
        visible_obstacles = []
        for obstacle in self.obstacles:
            if min_y <= obstacle.position_y <= max_y:
                visible_obstacles.append(obstacle)
        return visible_obstacles
    
    def clear_warnings(self):
        """Clear all warning flags"""
        for obstacle in self.obstacles:
            obstacle.warning_issued = False

# Singleton instance
obstacle_manager = ObstacleManager()

def init_obstacles(count=4):
    """Initialize obstacles for the simulation"""
    obstacle_manager.generate_obstacles(count)
    return obstacle_manager.obstacles