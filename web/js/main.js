// brainrot.exe (web): menu -> camera countdown -> 15 s round -> results.
import { PoseTracker, SKELETON, LM } from "./pose.js";
import { MOVES } from "./moves.js";
import { drawGuide } from "./guides.js";

const SESSION_SECONDS = 15;
const COUNTDOWN_SECONDS = 3;
const GREEN = "#3ce88c";
const params = new URLSearchParams(location.search);
const TEST = params.has("test");   // ?test&move=0 : auto-start, for automated checks

const $ = (id) => document.getElementById(id);
const game = $("game"), video = $("video"), overlay = $("overlay");
const octx = overlay.getContext("2d");

let state = "menu";
let stateT = 0, lastT = 0;
let move = null;
let tracker = null, stream = null, body = null, lastVideoTime = -1;
let shownScore = null, shownPop = -1, shownCount = null;

// ------------------------------------------------------------------ audio
const tracks = new Map(MOVES.map((m) => {
  const a = new Audio(m.audio);
  a.loop = true; a.preload = "auto";
  return [m, a];
}));
let unlocked = false;
function unlockAudio() {   // must run inside a user gesture (mobile autoplay rules)
  if (unlocked) return;
  unlocked = true;
  for (const a of tracks.values()) {
    a.muted = true;
    a.play().then(() => { a.pause(); a.currentTime = 0; a.muted = false; }).catch(() => { a.muted = false; });
  }
}
function setAudio(active) {
  const a = tracks.get(move);
  if (active && a.paused) a.play().catch(() => {});
  else if (!active && !a.paused) a.pause();
  game.classList.toggle("playing-audio", !a.paused);
}
function stopAudio() {
  for (const a of tracks.values()) { a.pause(); a.currentTime = 0; }
  game.classList.remove("playing-audio");
}

// ------------------------------------------------------------------ model (preload in background)
const status = $("model-status");
let trackerReady, loadError = null;
function loadTracker() {   // re-callable: a failed load is retried on the next card click
  loadError = null;
  status.className = "status";
  trackerReady = PoseTracker.create((f) => {
    const msg = `Loading AI model… ${Math.round(f * 100)}%`;
    status.lastChild.textContent = msg;
    if (state === "loading" && !tracker) $("loading-text").textContent = msg;
  }).then((t) => {
    tracker = t;
    status.className = "status ready";
    status.lastChild.textContent = "AI model ready";
    return t;
  }).catch((e) => {
    console.error(e);
    loadError = e;
    status.className = "status failed";
    status.lastChild.textContent = "AI model failed to load (tap a card to retry)";
    throw e;
  });
  trackerReady.catch(() => {});
}
loadTracker();

// ------------------------------------------------------------------ menu
$("secs-label").textContent = SESSION_SECONDS;
const cards = MOVES.map((m, i) => {
  const b = document.createElement("button");
  b.className = "card";
  b.style.setProperty("--accent", m.color);
  b.innerHTML = `<div class="media"><canvas></canvas><img class="photo" src="${m.image}" style="object-position:${m.imagePos || 'center'}" alt="${m.title}"></div>
    <span class="strip"></span><h3>${m.title}</h3>
    <p>${m.tagline}</p><span class="play">TAP TO PLAY →</span><span class="key">${m.key}</span>`;
  b.addEventListener("click", () => select(i));
  $("cards").appendChild(b);
  return b;
});

// Menu cards show the real photos first, then switch to the animated stick figures.
const PHOTO_SECONDS = 10;
let photoTimer = 0;
function showPhotos() {
  const menu = $("menu");
  menu.classList.remove("skeletons");
  clearTimeout(photoTimer);
  photoTimer = setTimeout(() => menu.classList.add("skeletons"), PHOTO_SECONDS * 1000);
}
showPhotos();

function show(id) {
  for (const s of document.querySelectorAll(".screen")) s.classList.toggle("is-active", s.id === id);
  if (id === "menu") showPhotos();
}

function fitCanvas(c) {
  const r = c.getBoundingClientRect(), d = window.devicePixelRatio || 1;
  const w = Math.max(1, Math.round(r.width * d)), h = Math.max(1, Math.round(r.height * d));
  if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  return [w, h];
}

function fail(title, bodyText) {
  stopCamera();
  $("err-title").textContent = title;
  $("err-body").textContent = bodyText;
  state = "error";
  show("error");
}

// ------------------------------------------------------------------ flow
async function select(i) {
  if (state !== "menu") return;
  move = MOVES[i];
  unlockAudio();
  document.documentElement.style.setProperty("--accent", move.color);
  state = "loading";
  show("loading");

  $("loading-text").textContent = tracker ? "Opening camera…" : "Loading AI model…";
  if (loadError) loadTracker();
  try { await trackerReady; } catch (e) {
    return fail("AI model didn't load", `Check your internet connection and try again. (${e?.message || e})`);
  }

  $("loading-text").textContent = "Opening camera…";
  if (!navigator.mediaDevices?.getUserMedia) {
    return fail("Camera not available", "Your browser blocks the camera here. Open the site over https in Chrome, Edge, Safari or Firefox.");
  }
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false,
    });
  } catch (e) {
    if (e.name === "NotAllowedError") return fail("Camera blocked", "Allow camera access (camera icon in the address bar), then try again.");
    if (e.name === "NotFoundError" || e.name === "OverconstrainedError") return fail("No camera found", "Plug in a webcam and try again.");
    return fail("Camera error", e.message || String(e));
  }
  if (state !== "loading") return stopCamera();   // user backed out meanwhile
  video.srcObject = stream;
  try { await video.play(); } catch { /* muted inline video should always play */ }
  while (!video.videoWidth) await new Promise((r) => setTimeout(r, 30));

  $("hud-title").textContent = move.title;
  $("score-label").textContent = move.scoreLabel;
  $("steps").innerHTML = move.steps.map((s) => `<li>${s}</li>`).join("");
  show("game");
  startRound();
}

function startRound() {
  move.reset();
  stopAudio();
  body = null;
  shownScore = null; shownPop = move.popTime; shownCount = null;
  snapTaken = false; lastSnap = 0;
  game.classList.remove("ended", "active");
  $("results").classList.remove("show");
  $("countdown").classList.add("show");
  if (video.paused && video.srcObject) video.play().catch(() => {});
  state = "countdown";
  stateT = lastT = performance.now() / 1000;
}

// ------------------------------------------------------------------ results extras
const snapCanvas = $("res-snap"), sctx = snapCanvas.getContext("2d");
let snapTaken = false, lastSnap = 0;
const CAPTIONS = ["NPC spotted", "caught in 4K", "main character", "certified legend"];

/** Freeze the current camera frame (mirrored, like the live view) with the skeleton on top. */
function takeSnap() {
  const vw = video.videoWidth, vh = video.videoHeight;
  if (!vw || !vh) return;
  const W = snapCanvas.width, H = snapCanvas.height;
  const s = Math.max(W / vw, H / vh), ox = (W - vw * s) / 2, oy = (H - vh * s) / 2;
  sctx.save();
  sctx.translate(W, 0); sctx.scale(-1, 1);
  sctx.drawImage(video, ox, oy, vw * s, vh * s);
  sctx.restore();
  if (body) {
    const P = (n) => { const p = body.p(n); return [p[0] * s + ox, p[1] * s + oy]; };
    sctx.lineCap = "round"; sctx.lineWidth = 4;
    sctx.strokeStyle = move.color; sctx.shadowColor = move.color; sctx.shadowBlur = 12;
    sctx.beginPath();
    for (const [a, b] of SKELETON) {
      if (body.visible(a, 0.3) && body.visible(b, 0.3)) { sctx.moveTo(...P(a)); sctx.lineTo(...P(b)); }
    }
    sctx.stroke();
    sctx.shadowBlur = 0;
  }
  snapTaken = true;
}

function confetti() {
  const box = $("confetti");
  box.innerHTML = "";
  const colors = [move.color, "#ffd65a", "#ffffff", "#ff50aa", "#3ce88c"];
  for (let i = 0; i < 70; i++) {
    const c = document.createElement("i");
    c.style.left = `${Math.random() * 100}%`;
    c.style.background = colors[i % colors.length];
    c.style.setProperty("--dx", `${(Math.random() - 0.5) * 240}px`);
    c.style.setProperty("--rot", `${(Math.random() - 0.5) * 1440}deg`);
    c.style.animationDuration = `${2.4 + Math.random() * 2.2}s`;
    c.style.animationDelay = `${Math.random() * 0.9}s`;
    if (i % 3 === 0) { c.style.width = "8px"; c.style.height = "8px"; c.style.borderRadius = "50%"; }
    box.appendChild(c);
  }
}

function endRound() {
  stopAudio();
  state = "results";
  stateT = performance.now() / 1000;
  game.classList.remove("active");
  game.classList.add("ended");
  $("res-title").textContent = move.title;
  $("res-label").textContent = move.scoreLabel;
  $("res-rank").textContent = move.rank();
  $("res-score").textContent = "0";
  if (!snapTaken) takeSnap();
  const tier = move.ranks.reduce((t, [min], i) => (move.score >= min ? i : t), 0);
  $("res-caption").textContent = CAPTIONS[Math.min(tier, CAPTIONS.length - 1)];
  const bg = $("res-bg");
  bg.style.backgroundImage = `url("${move.image}")`;
  bg.style.backgroundPosition = move.imagePos || "center";
  if (move.score > 0) confetti(); else $("confetti").innerHTML = "";
  $("results").classList.add("show");
}

function stopCamera() {
  stopAudio();
  if (stream) for (const t of stream.getTracks()) t.stop();
  stream = null;
  video.srcObject = null;
}

function toMenu() {
  stopCamera();
  $("countdown").classList.remove("show");
  $("results").classList.remove("show");
  game.classList.remove("ended", "active");
  state = "menu";
  show("menu");
}

// ------------------------------------------------------------------ rendering helpers
function retrigger(el, cls) {
  el.classList.remove(cls);
  void el.offsetWidth;
  el.classList.add(cls);
}

function drawSkeleton(color) {
  const [cw, ch] = fitCanvas(overlay);
  octx.clearRect(0, 0, cw, ch);
  if (!body) return;
  const vw = video.videoWidth, vh = video.videoHeight;
  const s = Math.max(cw / vw, ch / vh), ox = (vw * s - cw) / 2, oy = (vh * s - ch) / 2;
  const P = (name) => { const p = body.p(name); return [p[0] * s - ox, p[1] * s - oy]; };
  const d = window.devicePixelRatio || 1;
  octx.lineCap = "round";
  octx.strokeStyle = color; octx.shadowColor = color; octx.shadowBlur = 18 * d; octx.lineWidth = 6 * d;
  octx.beginPath();
  for (const [a, b] of SKELETON) {
    if (body.visible(a, 0.3) && body.visible(b, 0.3)) { octx.moveTo(...P(a)); octx.lineTo(...P(b)); }
  }
  octx.stroke();
  octx.fillStyle = "#fff"; octx.shadowColor = color;
  for (const n of ["left_wrist", "right_wrist", "left_elbow", "right_elbow", "left_shoulder", "right_shoulder", "nose"]) {
    if (!body.visible(n, 0.3)) continue;
    const [x, y] = P(n);
    octx.beginPath(); octx.arc(x, y, 7 * d, 0, Math.PI * 2); octx.fill();
  }
  octx.shadowBlur = 0;
}

const ARC_LEN = 2 * Math.PI * 50;
function setTimer(remaining) {
  $("timer-arc").style.strokeDashoffset = ARC_LEN * (1 - remaining / SESSION_SECONDS);
  $("timer-num").textContent = Math.ceil(remaining);
  document.querySelector(".timer").classList.toggle("urgent", state === "play" && remaining < 4);
}

// ------------------------------------------------------------------ main loop
const guideCanvas = $("guide-canvas"), gctx = guideCanvas.getContext("2d");

function frame() {
  requestAnimationFrame(frame);
  const now = performance.now() / 1000;

  if (state === "menu") {
    cards.forEach((c, i) => {
      const cv = c.querySelector("canvas");
      const [w, h] = fitCanvas(cv);
      drawGuide(cv.getContext("2d"), MOVES[i].id, now + i * 0.37, w, h, MOVES[i].color);
    });
  }
  if (state !== "countdown" && state !== "play" && state !== "results") return;

  const [gw, gh] = fitCanvas(guideCanvas);
  drawGuide(gctx, move.id, now, gw, gh, move.color);

  if (state === "results") {
    const t = Math.min(1, (now - stateT) / 0.9);
    $("res-score").textContent = Math.round(move.score * (1 - (1 - t) ** 3));
    return;
  }

  if (video.readyState >= 2 && video.currentTime !== lastVideoTime) {
    lastVideoTime = video.currentTime;
    body = tracker.process(video);
  }
  const dt = now - lastT; lastT = now;
  const st = now - stateT;

  if (state === "countdown") {
    move.update(body, now, dt, false);
    const n = Math.max(1, COUNTDOWN_SECONDS - Math.floor(st));
    if (n !== shownCount) { shownCount = n; $("count-num").textContent = n; retrigger($("count-num"), "tick"); }
    setTimer(SESSION_SECONDS);
    if (st >= COUNTDOWN_SECONDS) {
      move.reset();
      shownPop = move.popTime;
      $("countdown").classList.remove("show");
      state = "play";
      stateT = now;
    }
  } else {
    const remaining = Math.max(0, SESSION_SECONDS - st);
    move.update(body, now, dt, true);
    const active = move.isActive(now);
    setAudio(active);
    if (active && now - lastSnap > 0.8) { lastSnap = now; takeSnap(); }
    game.classList.toggle("active", active);
    setTimer(remaining);
    if (move.popTime !== shownPop) {
      shownPop = move.popTime;
      $("pop").textContent = move.popText;
      retrigger($("pop"), "go");
    }
    if (remaining <= 0) endRound();
  }

  const txt = move.scoreText();
  if (txt !== shownScore) {
    if (shownScore !== null) retrigger($("score-num"), "bump");
    shownScore = txt;
    $("score-num").textContent = txt;
  }
  $("hint").textContent = move.hint;
  drawSkeleton(state === "play" && move.isActive(now) ? GREEN : move.color);
  if (TEST) document.body.dataset.debug = `${state} score=${move.score} active=${move.isActive(now)} body=${!!body}`;
}
requestAnimationFrame(frame);

// ------------------------------------------------------------------ input
$("again-btn").addEventListener("click", () => state === "results" && startRound());
$("menu-btn").addEventListener("click", toMenu);
$("err-btn").addEventListener("click", toMenu);
$("exit-btn").addEventListener("click", toMenu);

document.addEventListener("keydown", (e) => {
  const k = e.key.toLowerCase();
  if (k === "f") {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen?.().catch(() => {});
    return;
  }
  if (state === "menu") {
    const i = MOVES.findIndex((m) => m.key === k);
    if (i >= 0) select(i);
  } else if (state === "countdown" || state === "play") {
    if (k === "escape") toMenu();
  } else if (state === "results") {
    if (performance.now() / 1000 - stateT < 0.4) return;
    if (k === "r" || k === " " || k === "enter") { e.preventDefault(); startRound(); }
    else if (k === "m" || k === "escape") toMenu();
  } else if (state === "error") {
    toMenu();
  }
});

if (TEST) trackerReady.then(() => select(Number(params.get("move") || 0)));
