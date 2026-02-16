/********************************
 * BACKEND CONFIG
 ********************************/
const BACKEND_URL = "http://127.0.0.1:5000/command";

/********************************
 * DOM ELEMENTS
 ********************************/
const car = document.getElementById("car");
const road = document.getElementById("road");
const distanceEl = document.getElementById("distance");
const statusEl = document.getElementById("status");
const speedEl = document.getElementById("speed");
const speedFill = document.getElementById("speedFill");
const voiceStatusEl = document.getElementById("voiceStatus");
const voiceBtn = document.getElementById("voiceBtn");
const laneDots = document.querySelectorAll('.lane-dot');
const carShadow = document.querySelector('.car-shadow');

/********************************
 * GAME STATE
 ********************************/
const lanes = [160, 300, 440]; // CENTER X of each lane
const CAR_WIDTH = 50;
let currentLane = 1; // center lane


let speed = 0;
let maxSpeed = 12;
let isRunning = false;
let distance = 0;

/********************************
 * VOICE STATE
 ********************************/
let recognition = null;
let isListening = false;
let lastVoiceCommand = "";
let lastCommandTime = 0;

/********************************
 * UI UPDATE FUNCTIONS
 ********************************/
function updateUI() {
  // Update speed display
  speedEl.textContent = speed;
  
  // Update speed bar
  const speedPercent = (speed / maxSpeed) * 100;
  speedFill.style.width = `${speedPercent}%`;
  
  // Update lane indicator
  laneDots.forEach((dot, index) => {
    if (index === currentLane) {
      dot.classList.add('active');
    } else {
      dot.classList.remove('active');
    }
  });
  
  // Update status indicator
  const statusIndicator = document.querySelector('.stat-card:nth-child(3) .status-indicator');
  if (isRunning && speed > 0) {
    statusEl.textContent = "RUNNING";
    statusIndicator.className = "status-indicator running";
    statusIndicator.style.backgroundColor = "#4caf50";
  } else {
    statusEl.textContent = "STOPPED";
    statusIndicator.className = "status-indicator stopped";
    statusIndicator.style.backgroundColor = "#f44336";
  }
}

/********************************
 * BACKEND COMMUNICATION
 ********************************/
function sendCommand(text) {
  fetch(BACKEND_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text })
  })
    .then(res => res.json())
    .then(data => {
      if (data.status === "ACCEPTED") {
        executeIntent(data.intent);
      }
    })
    .catch(err => console.error("Backend error:", err));
}

/********************************
 * INTENT → ACTION
 ********************************/
function executeIntent(intent) {
  switch (intent) {
    case "FORWARD":
      moveForward();
      break;
    case "LEFT":
      turnLeft();
      break;
    case "RIGHT":
      turnRight();
      break;
    case "SLOW_DOWN":
      slowDown();
      break;
    case "EMERGENCY_STOP":
      emergencyStop();
      break;
  }
}

/********************************
 * GAME ACTIONS
 ********************************/
function startGame() {
  isRunning = true;
  statusEl.textContent = "RUNNING";
  road.style.animationPlayState = "running";
  updateUI();
}

function moveForward() {
  startGame();
  if (speed < maxSpeed) speed++;
  updateUI();
}

function slowDown() {
  if (speed > 0) speed--;
  updateUI();
}

function turnLeft() {
  if (!isRunning) return;
  if (currentLane > 0) {
    currentLane--;
    updateCarPosition();
    updateUI();
  }
}

function turnRight() {
  if (!isRunning) return;
  if (currentLane < lanes.length - 1) {
    currentLane++;
    updateCarPosition();
    updateUI();
  }
}

function updateCarPosition() {
  const centerX = lanes[currentLane];
  car.style.left = (centerX - CAR_WIDTH / 2) + "px";
}

function emergencyStop() {
  speed = 0;
  isRunning = false;
  road.style.animationPlayState = "paused";
  statusEl.textContent = "STOPPED";
  updateUI();
}

/********************************
 * GAME LOOP
 ********************************/
function updateGame() {
  if (isRunning && speed > 0) {
    distance += speed * 0.002;
    distanceEl.textContent = distance.toFixed(2);
    road.style.animationDuration = `${Math.max(0.3, 1 - speed * 0.05)}s`;
  }
  requestAnimationFrame(updateGame);
}

// Initialize car position
updateCarPosition();
updateUI();
updateGame();

/********************************
 * KEYBOARD CONTROL
 ********************************/
document.addEventListener("keydown", e => {
  switch (e.key) {
    case "ArrowUp":
      sendCommand("go forward");
      break;
    case "ArrowDown":
      sendCommand("slow down");
      break;
    case "ArrowLeft":
      sendCommand("turn left");
      break;
    case "ArrowRight":
      sendCommand("turn right");
      break;
    case " ":
      sendCommand("emergency stop");
      break;
  }
});

/********************************
 * VOICE CONTROL
 ********************************/
function startVoice() {
  console.log("Voice button clicked");
  if (!("webkitSpeechRecognition" in window)) {
    alert("Voice recognition not supported in this browser.");
    return;
  }

  if (isListening) {
    recognition.stop();
    isListening = false;
    voiceStatusEl.textContent = "OFF";
    voiceBtn.innerHTML = '<i class="fas fa-microphone"></i> VOICE COMMAND';
    voiceBtn.style.background = "linear-gradient(135deg, #9c27b0, #7b1fa2)";
    
    const voiceIndicator = document.querySelector('.stat-card:nth-child(4) .status-indicator');
    voiceIndicator.className = "status-indicator voice-off";
    voiceIndicator.style.backgroundColor = "#777";
    
    return;
  }

  recognition = new webkitSpeechRecognition();
  recognition.lang = "en-US";
  recognition.continuous = true;
  recognition.interimResults = false;

  recognition.onstart = () => {+
    console.log("🎤 Voice recognition started");
    isListening = true;
    voiceStatusEl.textContent = "ON";
    voiceBtn.innerHTML = '<i class="fas fa-microphone-slash"></i> STOP LISTENING';
    voiceBtn.style.background = "linear-gradient(135deg, #f44336, #c62828)";
    
    const voiceIndicator = document.querySelector('.stat-card:nth-child(4) .status-indicator');
    voiceIndicator.className = "status-indicator voice-on";
    voiceIndicator.style.backgroundColor = "#4caf50";
  };

recognition.onresult = (event) => {
  console.log("Raw event:", event);

  const last = event.results.length - 1;
  const transcript = event.results[last][0].transcript;

  console.log("✅ Voice heard:", transcript);

  sendCommand(transcript.toLowerCase());
};


  recognition.onend = () => {
    isListening = false;
    voiceStatusEl.textContent = "OFF";
    voiceBtn.innerHTML = '<i class="fas fa-microphone"></i> VOICE COMMAND';
    voiceBtn.style.background = "linear-gradient(135deg, #9c27b0, #7b1fa2)";
    
    const voiceIndicator = document.querySelector('.stat-card:nth-child(4) .status-indicator');
    if (voiceIndicator) {
      voiceIndicator.className = "status-indicator voice-off";
      voiceIndicator.style.backgroundColor = "#777";
    }
  };

  recognition.start();
}