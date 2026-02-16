import re
from typing import Optional
import json

# Multi-language intent patterns
INTENT_PATTERNS = {
    "en": {  # English
        "FORWARD": [
            r'\b(go|drive|move|accelerate|speed up|start)\s*(forward|ahead|straight)?\b',
            r'\bforward\b',
            r'\bstart\b',
            r'\baccelerate\b',
            r'\bspeed up\b',
            r'\bgo straight\b',
            r'\bdrive forward\b',
            r'\bproceed\b',
            r'\bmove forward\b'
        ],
        "LEFT": [
            r'\b(turn|go|move|switch|change)\s*left\b',
            r'\bleft\b',
            r'\bturn left\b',
            r'\bgo left\b',
            r'\bchange lane left\b',
            r'\bswitch left\b',
            r'\bmove left\b'
        ],
        "RIGHT": [
            r'\b(turn|go|move|switch|change)\s*right\b',
            r'\bright\b',
            r'\bturn right\b',
            r'\bgo right\b',
            r'\bchange lane right\b',
            r'\bswitch right\b',
            r'\bmove right\b'
        ],
        "SLOW_DOWN": [
            r'\b(slow|decelerate|reduce speed|brake|stop|halt)\s*(down)?\b',
            r'\bslow down\b',
            r'\bdecelerate\b',
            r'\breduce speed\b',
            r'\bapply brakes\b',
            r'\bbrake\b',
            r'\breduce\b',
            r'\bslow\b'
        ],
        "EMERGENCY_STOP": [
            r'\b(emergency\s*)?stop\b',
            r'\bhalt\b',
            r'\bstop (immediately|now|car)\b',
            r'\bemergency brake\b',
            r'\bstop the car\b',
            r'\bfull stop\b',
            r'\bcomplete stop\b',
            r'\bhit the brakes\b',
            r'\bbreak now\b'
        ],
        "RESUME": [
            r'\b(resume|continue|restart|carry on|proceed)\b',
            r'\bcontinue driving\b',
            r'\bresume driving\b',
            r'\bkeep going\b',
            r'\bproceed again\b'
        ]
    },
    "hi": {  # Hindi (transliterated)
        "FORWARD": [
            r'\b(aage|aaghe|seedhe|chalna|shuru)\b',
            r'\baage (jao|badho|chalo)\b',
            r'\bseedha (chalo|jao)\b',
            r'\bshuru karo\b',
            r'\bchalna shuru karo\b',
            r'\btez (chalo|jao)\b'
        ],
        "LEFT": [
            r'\b(baye|baaye|left|bayen)\b',
            r'\bbaye (mudna|mud|jao)\b',
            r'\bbayen (mudna|mud)\b',
            r'\bleft (mudna|turn)\b',
            r'\bbaye taraf (mudna|jao)\b'
        ],
        "RIGHT": [
            r'\b(dahine|daahine|right|dayen)\b',
            r'\bdahine (mudna|mud|jao)\b',
            r'\bdayen (mudna|mud)\b',
            r'\bright (mudna|turn)\b',
            r'\bdahine taraf (mudna|jao)\b'
        ],
        "SLOW_DOWN": [
            r'\b(dheeme|dhime|slow|ruk|brake)\b',
            r'\bdheeme (chalo|jao|karo)\b',
            r'\bslow (karo|hojao)\b',
            r'\bbreak (lagao|lagaye)\b',
            r'\bgaadi (dheemi|slow) karo\b',
            r'\brafa (dheeme|slow) karo\b'
        ],
        "EMERGENCY_STOP": [
            r'\b(emergency|jald|turant) (rukna|stop|break)\b',
            r'\bab (hi|hi ruk) jao\b',
            r'\bturant ruk jao\b',
            r'\bgaadi roko\b',
            r'\bjaldi se ruko\b',
            r'\bemergency break\b'
        ],
        "RESUME": [
            r'\b(firse|phir se|continue|jari) (karo|rakho)\b',
            r'\bchalu karo\b',
            r'\bphir se chalo\b',
            r'\bjari rakho\b',
            r'\bcontinue karo\b'
        ]
    }
}

# Priority order for intent matching
INTENT_PRIORITY = [
    "EMERGENCY_STOP",
    "SLOW_DOWN",
    "FORWARD",
    "LEFT",
    "RIGHT",
    "RESUME"
]

def get_intent(text: str, language: str = "en") -> str:
    """
    Detect intent from text command with multi-language support.
    Returns the detected intent or "UNKNOWN" if no match.
    """
    if not text or not isinstance(text, str):
        return "UNKNOWN"
    
    text = text.lower().strip()
    logger.debug(f"Processing text in {language}: '{text}'")
    
    # Get patterns for specified language, default to English if not found
    patterns = INTENT_PATTERNS.get(language, INTENT_PATTERNS["en"])
    
    matched_intents = []
    
    # Check each intent pattern
    for intent, pattern_list in patterns.items():
        for pattern in pattern_list:
            if re.search(pattern, text, re.IGNORECASE):
                matched_intents.append(intent)
                break  # No need to check other patterns for this intent
    
    # Handle multiple matches
    if not matched_intents:
        return "UNKNOWN"
    
    # Use priority if multiple intents matched
    if len(matched_intents) > 1:
        for priority_intent in INTENT_PRIORITY:
            if priority_intent in matched_intents:
                logger.debug(f"Multiple intents matched: {matched_intents}. Selected: {priority_intent}")
                return priority_intent
    
    selected_intent = matched_intents[0]
    logger.debug(f"Intent detected: {selected_intent}")
    return selected_intent

# Add logging for debugging
import logging
logger = logging.getLogger(__name__)

# Test function with multi-language support
def test_intent_detection():
    """Test the intent detection with sample commands in multiple languages"""
    test_cases = [
        ("go forward", "en", "FORWARD"),
        ("turn left", "en", "LEFT"),
        ("slow down", "en", "SLOW_DOWN"),
        ("emergency stop", "en", "EMERGENCY_STOP"),
        ("aage jao", "hi", "FORWARD"),
        ("baye mud", "hi", "LEFT"),
        ("dheeme chalo", "hi", "SLOW_DOWN"),
        ("turant ruk jao", "hi", "EMERGENCY_STOP"),
        ("unknown command", "en", "UNKNOWN")
    ]
    
    print("Testing multi-language intent detection:")
    for text, lang, expected in test_cases:
        result = get_intent(text, lang)
        status = "✓" if result == expected else "✗"
        print(f"  {status} [{lang}] '{text}' -> {result} (expected: {expected})")

if __name__ == "__main__":
    test_intent_detection()