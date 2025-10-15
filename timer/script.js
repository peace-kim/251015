const clockElement = document.getElementById("clock");
const toggleButton = document.getElementById("toggle");

let timerId = null;
let isRunning = true;

function formatTime(date) {
  return date.toLocaleTimeString("ko-KR", {
    hour12: false,
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function updateClock() {
  clockElement.textContent = formatTime(new Date());
}

function startTimer() {
  updateClock();
  timerId = window.setInterval(updateClock, 1000);
}

function stopTimer() {
  if (timerId !== null) {
    window.clearInterval(timerId);
    timerId = null;
  }
}

toggleButton.addEventListener("click", () => {
  if (isRunning) {
    stopTimer();
    toggleButton.textContent = "시작";
  } else {
    startTimer();
    toggleButton.textContent = "멈춤";
  }

  isRunning = !isRunning;
});

document.addEventListener("visibilitychange", () => {
  if (document.hidden && timerId !== null) {
    stopTimer();
  } else if (!document.hidden && isRunning && timerId === null) {
    startTimer();
  }
});

startTimer();
