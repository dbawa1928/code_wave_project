from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
from datetime import datetime
import threading
import time
import sqlite3
import os
import json

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Database setup for storing command history
def init_db():
    conn = sqlite3.connect('voice_commands.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS voice_commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            command_text TEXT NOT NULL,
            intent TEXT NOT NULL,
            language TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            success BOOLEAN DEFAULT TRUE,
            response_data TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS command_stats (
            language TEXT PRIMARY KEY,
            count INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def save_voice_command(command_text, intent, language, success=True, response_data=None):
    conn = sqlite3.connect('voice_commands.db')
    c = conn.cursor()
    c.execute('''
        INSERT INTO voice_commands (command_text, intent, language, success, response_data)
        VALUES (?, ?, ?, ?, ?)
    ''', (command_text, intent, language, success, json.dumps(response_data) if response_data else None))
    
    # Update language stats
    c.execute('''
        INSERT OR REPLACE INTO command_stats (language, count)
        VALUES (?, COALESCE((SELECT count FROM command_stats WHERE language = ?), 0) + 1)
    ''', (language, language))
    
    conn.commit()
    conn.close()

def get_command_history(limit=50):
    conn = sqlite3.connect('voice_commands.db')
    c = conn.cursor()
    c.execute('''
        SELECT command_text, intent, language, timestamp, success
        FROM voice_commands
        ORDER BY timestamp DESC
        LIMIT ?
    ''', (limit,))
    results = c.fetchall()
    conn.close()
    return results

# Import enhanced intent detection with multi-language support
try:
    from intent import get_intent
    logger.info("Loaded enhanced intent detection module")
except ImportError:
    logger.warning("Could not import intent.py, using basic intent detection")
    def get_intent(text):
        text = text.lower().strip()
        if any(word in text for word in ["go", "forward", "start", "accelerate", "speed up"]):
            return "FORWARD"
        elif any(word in text for word in ["left", "turn left"]):
            return "LEFT"
        elif any(word in text for word in ["right", "turn right"]):
            return "RIGHT"
        elif any(word in text for word in ["slow", "slow down", "decelerate", "brake"]):
            return "SLOW_DOWN"
        elif any(word in text for word in ["stop", "emergency", "halt", "brake hard"]):
            return "EMERGENCY_STOP"
        else:
            return "UNKNOWN"

# Import safety module
try:
    from safety import is_safe
    logger.info("Loaded safety module")
except ImportError:
    logger.warning("Could not import safety.py, using basic safety check")
    def is_safe(intent, current_state, speed=0):
        # Basic safety rules
        if current_state == "STOPPED" and intent in ["LEFT", "RIGHT", "SLOW_DOWN"]:
            return False, "Command not allowed in STOPPED state"
        return True, "Command is safe"

# Enhanced system state management with obstacle awareness
class SystemState:
    def __init__(self):
        self.status = "STANDBY"
        self.speed = 0
        self.distance = 0.0
        self.lane = 1
        self.target_lane = 1  # For smooth lane changing
        self.lane_changing = False
        self.lane_change_progress = 0.0
        self.last_command = None
        self.last_command_time = None
        self.command_history = []
        self.voice_enabled = False
        self.start_time = None
        self.crash_count = 0
        self.obstacle_detected = False
        self.obstacle_type = None
        self.obstacle_lane = None
        self.obstacle_distance = 0
        self.suggested_actions = []
        self.sounds_enabled = True
        
    def update_state(self, intent, obstacle_data=None):
        old_status = self.status
        
        if intent == "FORWARD":
            self.status = "OPERATIONAL"
            if self.start_time is None:
                self.start_time = datetime.now()
        elif intent == "EMERGENCY_STOP":
            self.status = "EMERGENCY_STOP"
        elif intent == "CRASH":
            self.status = "CRASHED"
            self.crash_count += 1
        elif intent == "OBSTACLE_DETECTED" and obstacle_data:
            self.obstacle_detected = True
            self.obstacle_type = obstacle_data.get("type")
            self.obstacle_lane = obstacle_data.get("lane")
            self.obstacle_distance = obstacle_data.get("distance", 0)
            self.suggested_actions = obstacle_data.get("suggestions", [])
            self.status = "OBSTACLE_ALERT"
            logger.info(f"Obstacle alert: {self.obstacle_type} in lane {self.obstacle_lane}")
        elif intent == "OBSTACLE_CLEARED":
            self.obstacle_detected = False
            self.obstacle_type = None
            self.obstacle_lane = None
            self.obstacle_distance = 0
            self.suggested_actions = []
            if old_status == "OBSTACLE_ALERT":
                self.status = "OPERATIONAL"
                
        if old_status != self.status:
            logger.info(f"State changed: {old_status}->{self.status}")
    
    def update_lane_changing(self):
        """Update smooth lane change progress"""
        if self.lane_changing:
            self.lane_change_progress += 0.1  # Adjust for smoothness
            if self.lane_change_progress >= 1.0:
                self.lane = self.target_lane
                self.lane_changing = False
                self.lane_change_progress = 0.0
    
    def start_lane_change(self, target_lane):
        """Start smooth lane change"""
        if not self.lane_changing and target_lane in [0, 1, 2]:
            self.target_lane = target_lane
            self.lane_changing = True
            self.lane_change_progress = 0.0
    
    def get_current_position(self, lanes):
        """Calculate current car position during lane change"""
        if self.lane_changing:
            start_x = lanes[self.lane]
            end_x = lanes[self.target_lane]
            current_x = start_x + (end_x - start_x) * self.lane_change_progress
            return current_x
        return lanes[self.lane]
    
    def get_state_dict(self):
        return {
            "status": self.status,
            "speed": self.speed,
            "distance": self.distance,
            "lane": self.lane,
            "target_lane": self.target_lane,
            "lane_changing": self.lane_changing,
            "lane_change_progress": self.lane_change_progress,
            "voice_enabled": self.voice_enabled,
            "crash_count": self.crash_count,
            "obstacle_detected": self.obstacle_detected,
            "obstacle_type": self.obstacle_type,
            "obstacle_lane": self.obstacle_lane,
            "obstacle_distance": self.obstacle_distance,
            "suggested_actions": self.suggested_actions,
            "sounds_enabled": self.sounds_enabled,
            "uptime": (datetime.now() - self.start_time).total_seconds() if self.start_time else 0,
            "last_command": self.last_command,
            "last_command_time": self.last_command_time,
            "command_count": len(self.command_history)
        }

# Global system state
system_state = SystemState()

# Rate limiting
class RateLimiter:
    def __init__(self, max_requests=10, time_window=60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = []
        self.lock = threading.Lock()
        
    def is_allowed(self):
        with self.lock:
            now = time.time()
            self.requests = [req_time for req_time in self.requests 
                           if now - req_time < self.time_window]
            
            if len(self.requests) < self.max_requests:
                self.requests.append(now)
                return True
            return False

rate_limiter = RateLimiter(max_requests=30, time_window=60)

@app.route("/")
def home():
    return jsonify({
        "message": "Speak2Act Autonomous Vehicle Control API",
        "version": "3.0.0",
        "features": ["voice_control", "multi_language", "smooth_lane_change", "sound_effects", "command_history"],
        "languages_supported": ["en", "hi"],
        "system_state": system_state.get_state_dict()
    })

@app.route("/command", methods=["POST"])
def handle_command():
    global system_state
    
    if not rate_limiter.is_allowed():
        return jsonify({
            "status": "REJECTED",
            "error": "Rate limit exceeded"
        }), 429
    
    if not request.is_json:
        return jsonify({
            "status": "REJECTED",
            "error": "Request must be JSON"
        }), 400
    
    data = request.get_json()
    text = data.get("text", "").strip()
    language = data.get("language", "en")  # Default to English
    
    if not text:
        return jsonify({
            "status": "REJECTED",
            "error": "Command text is empty"
        }), 400
    
    logger.info(f"Received command in {language}: '{text}'")
    
    try:
        # Use language-specific intent detection
        intent = get_intent(text, language)
        logger.info(f"Detected intent: {intent}")
        
        # Safety check
        safe, reason = is_safe(intent, system_state.status, system_state.speed)
        
        if not safe:
            save_voice_command(text, intent, language, False, {"error": reason})
            return jsonify({
                "status": "REJECTED",
                "intent": intent,
                "state": system_state.status,
                "message": reason
            })
        
        # Update state
        system_state.update_state(intent)
        
        # Handle lane change with smooth transition
        if intent == "LEFT" and system_state.lane > 0:
            system_state.start_lane_change(system_state.lane - 1)
        elif intent == "RIGHT" and system_state.lane < 2:
            system_state.start_lane_change(system_state.lane + 1)
        
        # Log command
        system_state.last_command = text
        system_state.last_command_time = datetime.now().isoformat()
        system_state.command_history.append({
            "command": text,
            "intent": intent,
            "language": language,
            "timestamp": system_state.last_command_time
        })
        
        # Save to database
        save_voice_command(text, intent, language, True, system_state.get_state_dict())
        
        response = {
            "status": "ACCEPTED",
            "intent": intent,
            "state": system_state.status,
            "lane_changing": system_state.lane_changing,
            "target_lane": system_state.target_lane,
            "language": language,
            "sound_effect": get_sound_effect(intent),
            "timestamp": datetime.now().isoformat()
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error processing command: {str(e)}")
        save_voice_command(text, "UNKNOWN", language, False, {"error": str(e)})
        return jsonify({
            "status": "ERROR",
            "error": str(e)
        }), 500

def get_sound_effect(intent):
    """Return appropriate sound effect for intent"""
    sound_map = {
        "FORWARD": "engine_accelerate.mp3",
        "LEFT": "turn_left.mp3",
        "RIGHT": "turn_right.mp3",
        "SLOW_DOWN": "brake.mp3",
        "EMERGENCY_STOP": "emergency_brake.mp3",
        "RESUME": "engine_start.mp3"
    }
    return sound_map.get(intent, "default.mp3")

@app.route("/history", methods=["GET"])
def get_command_history():
    """Get voice command history"""
    limit = request.args.get("limit", 50, type=int)
    history = get_command_history(limit)
    
    formatted_history = []
    for cmd in history:
        formatted_history.append({
            "command": cmd[0],
            "intent": cmd[1],
            "language": cmd[2],
            "timestamp": cmd[3],
            "success": bool(cmd[4])
        })
    
    return jsonify({
        "status": "SUCCESS",
        "count": len(formatted_history),
        "history": formatted_history
    })

@app.route("/history/stats", methods=["GET"])
def get_command_stats():
    """Get command statistics by language"""
    conn = sqlite3.connect('voice_commands.db')
    c = conn.cursor()
    c.execute('SELECT language, count FROM command_stats ORDER BY count DESC')
    stats = c.fetchall()
    conn.close()
    
    return jsonify({
        "status": "SUCCESS",
        "stats": [{"language": s[0], "count": s[1]} for s in stats]
    })

@app.route("/sounds/toggle", methods=["POST"])
def toggle_sounds():
    """Toggle sound effects on/off"""
    system_state.sounds_enabled = not system_state.sounds_enabled
    return jsonify({
        "status": "SUCCESS",
        "sounds_enabled": system_state.sounds_enabled,
        "message": f"Sounds {'enabled' if system_state.sounds_enabled else 'disabled'}"
    })

if __name__ == "__main__":
    host = "0.0.0.0"
    port = 5000
    debug = True
    
    logger.info(f"Starting Speak2Act backend v3.0 on {host}:{port}")
    logger.info("Features: Multi-language + Smooth Lane Change + Sound Effects + Command History")
    app.run(host=host, port=port, debug=debug, threaded=True)