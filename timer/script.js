const elements = {
  title: document.getElementById("title"),
  dayPeriod: document.getElementById("dayPeriod"),
  hours: document.getElementById("hours"),
  minutes: document.getElementById("minutes"),
  seconds: document.getElementById("seconds"),
  milliseconds: document.getElementById("milliseconds"),
  timezoneLabel: document.getElementById("timezoneLabel"),
  timeDisplay: document.getElementById("timeDisplay"),
  toggleButton: document.getElementById("toggle"),
  languageButton: document.getElementById("languageToggle"),
  mapHeading: document.getElementById("mapHeading"),
};

const cityButtons = Array.from(document.querySelectorAll(".city-marker"));

const cities = cityButtons.map((button) => ({
  button,
  timezone: button.dataset.timezone,
  names: {
    ko: button.dataset.nameKo || button.textContent.trim(),
    en: button.dataset.nameEn || button.textContent.trim(),
  },
  nameElement: button.querySelector(".city-name"),
  phaseElement: button.querySelector(".city-phase"),
}));

const locales = {
  ko: "ko-KR",
  en: "en-US",
};

const translations = {
  ko: {
    title: "세계 타격 타이머",
    pause: "멈춤",
    resume: "시작",
    languageButton: "English",
    languageAria: "언어 전환",
    mapHeading: "세계 지도",
    timezoneLabel: (name, phase) => `${name} 기준 · ${phase}`,
    phases: {
      day: "낮",
      night: "밤",
    },
  },
  en: {
    title: "Impact World Timer",
    pause: "Pause",
    resume: "Start",
    languageButton: "한국어",
    languageAria: "Switch language",
    mapHeading: "World map",
    timezoneLabel: (name, phase) => `${name} · ${phase}`,
    phases: {
      day: "Day",
      night: "Night",
    },
  },
};

const impactTimers = {
  second: null,
  minute: null,
};

const formatterCache = new Map();

let currentLanguage = document.documentElement.lang === "en" ? "en" : "ko";
let selectedCity = null;
let isRunning = true;
let animationFrameId = null;
let lastSecond = null;
let lastMinute = null;

cities.forEach((city) => {
  const isActive = city.button.classList.contains("is-active");
  city.button.setAttribute("aria-pressed", isActive ? "true" : "false");
  if (isActive && !selectedCity) {
    selectedCity = city;
  }
});

if (!selectedCity && cities.length > 0) {
  selectedCity = cities[0];
  selectedCity.button.classList.add("is-active");
  selectedCity.button.setAttribute("aria-pressed", "true");
}

function getFormatter(locale, timeZone, hour12) {
  const key = `${locale}|${timeZone}|${hour12 ? "12" : "24"}`;
  if (!formatterCache.has(key)) {
    formatterCache.set(
      key,
      new Intl.DateTimeFormat(locale, {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12,
        timeZone,
      }),
    );
  }
  return formatterCache.get(key);
}

function getTimeParts(date, timeZone, language) {
  const locale = locales[language] || locales.en;
  const parts = {
    hour: "00",
    minute: "00",
    second: "00",
    dayPeriod: "",
    hour24: 0,
  };

  const formatter12 = getFormatter(locale, timeZone, true);
  formatter12.formatToParts(date).forEach((part) => {
    if (part.type === "hour" || part.type === "minute" || part.type === "second") {
      parts[part.type] = part.value;
    }
    if (part.type === "dayPeriod") {
      parts.dayPeriod = part.value.trim();
    }
  });

  const formatter24 = getFormatter(locale, timeZone, false);
  const hour24Part = formatter24
    .formatToParts(date)
    .find((detail) => detail.type === "hour");
  if (hour24Part) {
    parts.hour24 = Number(hour24Part.value.trim());
  }

  return parts;
}

function formatDayPeriod(value, language) {
  if (!value) {
    return "--";
  }
  if (language === "en") {
    return value.toUpperCase();
  }
  return value;
}

function updateToggleLabel() {
  const copy = translations[currentLanguage];
  elements.toggleButton.textContent = isRunning ? copy.pause : copy.resume;
  elements.toggleButton.setAttribute("aria-pressed", isRunning ? "true" : "false");
}

function updateCityLabels() {
  cities.forEach((city) => {
    if (city.nameElement) {
      city.nameElement.textContent = city.names[currentLanguage];
    }
  });
}

function updateCitiesPhase(date, { force = false } = {}) {
  const copy = translations[currentLanguage];
  cities.forEach((city) => {
    const timeParts = getTimeParts(date, city.timezone, currentLanguage);
    const isDay = timeParts.hour24 >= 6 && timeParts.hour24 < 18;
    const phaseKey = isDay ? "day" : "night";
    const phaseText = copy.phases[phaseKey];

    city.button.classList.toggle("is-night", !isDay);

    if (city.phaseElement && (force || city.phaseElement.textContent !== phaseText)) {
      city.phaseElement.textContent = phaseText;
    }

    city.button.setAttribute(
      "aria-label",
      `${city.names[currentLanguage]} - ${phaseText}`,
    );
  });
}

function triggerImpact(type) {
  const className = type === "minute" ? "impact-minute" : "impact-second";
  if (impactTimers[type]) {
    window.clearTimeout(impactTimers[type]);
  }
  elements.timeDisplay.classList.remove(className);
  // Force reflow so the animation can retrigger reliably.
  void elements.timeDisplay.offsetWidth;
  elements.timeDisplay.classList.add(className);
  const duration = type === "minute" ? 600 : 420;
  impactTimers[type] = window.setTimeout(() => {
    elements.timeDisplay.classList.remove(className);
    impactTimers[type] = null;
  }, duration);
}

function renderTime({ forceCityPhaseUpdate = false, suppressImpact = false } = {}) {
  if (!selectedCity) {
    return;
  }

  const now = new Date();
  const parts = getTimeParts(now, selectedCity.timezone, currentLanguage);
  const prevSecond = lastSecond;
  const prevMinute = lastMinute;

  elements.dayPeriod.textContent = formatDayPeriod(parts.dayPeriod, currentLanguage);
  elements.hours.textContent = parts.hour;
  elements.minutes.textContent = parts.minute;
  elements.seconds.textContent = parts.second;
  elements.milliseconds.textContent = `.${String(now.getMilliseconds()).padStart(3, "0")}`;

  const phaseKey = parts.hour24 >= 6 && parts.hour24 < 18 ? "day" : "night";
  const phaseLabel = translations[currentLanguage].phases[phaseKey];
  elements.timezoneLabel.textContent = translations[currentLanguage].timezoneLabel(
    selectedCity.names[currentLanguage],
    phaseLabel,
  );

  if (!suppressImpact) {
    if (prevMinute !== null && parts.minute !== prevMinute) {
      triggerImpact("minute");
    }
    if (prevSecond !== null && parts.second !== prevSecond) {
      triggerImpact("second");
    }
  }

  if (forceCityPhaseUpdate || prevSecond !== parts.second) {
    updateCitiesPhase(now, { force: forceCityPhaseUpdate });
  }

  lastMinute = parts.minute;
  lastSecond = parts.second;
}

function setLanguage(lang) {
  currentLanguage = lang;
  const copy = translations[currentLanguage];

  document.documentElement.lang = currentLanguage;
  document.title = copy.title;
  elements.title.textContent = copy.title;
  elements.languageButton.textContent = copy.languageButton;
  elements.languageButton.setAttribute("aria-label", copy.languageAria);
  elements.mapHeading.textContent = copy.mapHeading;

  updateToggleLabel();
  updateCityLabels();
  renderTime({ forceCityPhaseUpdate: true, suppressImpact: true });
}

function setSelectedCity(city) {
  if (!city || city === selectedCity) {
    return;
  }

  if (selectedCity) {
    selectedCity.button.classList.remove("is-active");
    selectedCity.button.setAttribute("aria-pressed", "false");
  }

  selectedCity = city;
  selectedCity.button.classList.add("is-active");
  selectedCity.button.setAttribute("aria-pressed", "true");

  // Reset last known values to avoid immediate double impact animation.
  lastSecond = null;
  lastMinute = null;
  renderTime({ forceCityPhaseUpdate: true, suppressImpact: true });
}

function scheduleTick() {
  if (!isRunning) {
    return;
  }
  cancelAnimationFrame(animationFrameId);
  animationFrameId = requestAnimationFrame(tick);
}

function tick() {
  if (!isRunning) {
    return;
  }
  renderTime();
  animationFrameId = requestAnimationFrame(tick);
}

function startTimer() {
  if (isRunning) {
    return;
  }
  isRunning = true;
  updateToggleLabel();
  lastSecond = null;
  lastMinute = null;
  renderTime({ forceCityPhaseUpdate: true, suppressImpact: true });
  scheduleTick();
}

function stopTimer() {
  if (!isRunning) {
    return;
  }
  isRunning = false;
  updateToggleLabel();
  cancelAnimationFrame(animationFrameId);
  animationFrameId = null;
}

elements.toggleButton.addEventListener("click", () => {
  if (isRunning) {
    stopTimer();
  } else {
    startTimer();
  }
});

elements.languageButton.addEventListener("click", () => {
  const nextLanguage = currentLanguage === "ko" ? "en" : "ko";
  setLanguage(nextLanguage);
});

cities.forEach((city) => {
  city.button.addEventListener("click", () => {
    setSelectedCity(city);
  });
});

document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    cancelAnimationFrame(animationFrameId);
    animationFrameId = null;
  } else if (isRunning && animationFrameId === null) {
    lastSecond = null;
    lastMinute = null;
    renderTime({ forceCityPhaseUpdate: true, suppressImpact: true });
    scheduleTick();
  }
});

setLanguage(currentLanguage);
scheduleTick();
