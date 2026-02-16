from typing import Tuple, List

# Safety rules matrix: (current_state, intent) -> is_safe
SAFETY_RULES = {
    # STOPPED state
    ("STOPPED", "FORWARD"): True,
    ("STOPPED", "LEFT"): False,
    ("STOPPED", "RIGHT"): False,
    ("STOPPED", "SLOW_DOWN"): False,
    ("STOPPED", "EMERGENCY_STOP"): True,
    ("STOPPED", "RESUME"): False,
    ("STOPPED", "CRASH"): False,
    
    # RUNNING state
    ("RUNNING", "FORWARD"): True,
    ("RUNNING", "LEFT"): True,
    ("RUNNING", "RIGHT"): True,
    ("RUNNING", "SLOW_DOWN"): True,
    ("RUNNING", "EMERGENCY_STOP"): True,
    ("RUNNING", "RESUME"): False,  # Already running
    ("RUNNING", "CRASH"): True,
    
    # CRASHED state
    ("CRASHED", "FORWARD"): False,
    ("CRASHED", "LEFT"): False,
    ("CRASHED", "RIGHT"): False,
    ("CRASHED", "SLOW_DOWN"): False,
    ("CRASHED", "EMERGENCY_STOP"): False,
    ("CRASHED", "RESUME"): True,  # Can resume after crash
    ("CRASHED", "CRASH"): False,  # Already crashed
    
    # PAUSED state (if implemented)
    ("PAUSED", "FORWARD"): True,
    ("PAUSED", "LEFT"): False,
    ("PAUSED", "RIGHT"): False,
    ("PAUSED", "SLOW_DOWN"): False,
    ("PAUSED", "EMERGENCY_STOP"): True,
    ("PAUSED", "RESUME"): True,
    ("PAUSED", "CRASH"): False,
}

# Additional safety constraints
MAX_SPEED_FOR_LANE_CHANGE = 8  # Don't allow lane changes at very high speeds
SAFE_COMMANDS_AFTER_CRASH = ["RESUME", "EMERGENCY_STOP"]

def is_safe(intent: str, current_state: str, speed: int = 0) -> Tuple[bool, str]:
    """
    Check if a command is safe to execute in the current game state.
    Returns (is_safe, reason)
    """
    # Default to safe if rule not found
    default_safe = True
    
    # Check basic safety rules
    rule_key = (current_state, intent)
    is_basic_safe = SAFETY_RULES.get(rule_key, default_safe)
    
    if not is_basic_safe:
        return False, f"Command '{intent}' is not allowed in state '{current_state}'"
    
    # Additional safety checks based on intent
    if intent in ["LEFT", "RIGHT"]:
        if speed > MAX_SPEED_FOR_LANE_CHANGE:
            return False, f"Lane changes not allowed at speed {speed} (max: {MAX_SPEED_FOR_CRASH})"
    
    if current_state == "CRASHED" and intent not in SAFE_COMMANDS_AFTER_CRASH:
        return False, f"Only {', '.join(SAFE_COMMANDS_AFTER_CRASH)} commands allowed after crash"
    
    # Check for emergency stop at zero speed
    if intent == "EMERGENCY_STOP" and speed == 0 and current_state == "STOPPED":
        return True, "Already stopped"
    
    return True, "Command is safe"

def validate_speed_change(current_speed: int, target_speed: int, max_speed: int = 12) -> bool:
    """Validate if speed change is reasonable"""
    if target_speed < 0 or target_speed > max_speed:
        return False
    
    # Limit acceleration/deceleration rate
    speed_change = abs(target_speed - current_speed)
    if speed_change > 3:  # Max 3 units change at once
        return False
    
    return True

def can_resume_from_crash(crash_severity: str = "MINOR") -> bool:
    """Check if resuming from crash is allowed based on severity"""
    crash_severities_allowed = ["MINOR", "MODERATE"]
    return crash_severity in crash_severities_allowed

# Test function
def test_safety_rules():
    """Test safety rules with various scenarios"""
    test_cases = [
        ("STOPPED", "FORWARD", True),
        ("STOPPED", "LEFT", False),
        ("RUNNING", "LEFT", True),
        ("RUNNING", "EMERGENCY_STOP", True),
        ("CRASHED", "FORWARD", False),
        ("CRASHED", "RESUME", True),
    ]
    
    print("Testing safety rules:")
    for state, intent, expected in test_cases:
        safe, reason = is_safe(intent, state)
        status = "✓" if safe == expected else "✗"
        print(f"  {status} State: {state}, Intent: {intent}, Safe: {safe}, Reason: {reason}")

if __name__ == "__main__":
    test_safety_rules()