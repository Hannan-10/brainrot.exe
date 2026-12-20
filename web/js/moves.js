// The three meme moves. Ported 1:1 from brainrot/moves/*.py (same thresholds).

const STRICT_LEFT_HAND_SCUBA = false;   // false: either hand may hold the nose

class Move {
  constructor() { this.reset(); }
  reset() {
    this.score = 0;
    this.hint = "Step into the frame";
    this.lastHit = -1e9;
    this.popText = "";
    this.popTime = -1e9;
  }
  hit(now, pop = "") {
    this.lastHit = now;
    if (pop) { this.popText = pop; this.popTime = now; }
  }
  isActive(now) { return now - this.lastHit <= this.activeHold; }
  scoreText() { return String(this.score); }
  rank() {
    let title = this.ranks[0][1];
    for (const [min, name] of this.ranks) if (this.score >= min) title = name;
    return title;
  }
}

// ---------------------------------------------------------------- HUZ HUZ HUZ
// Forearms cross into an X on the chest (one arm or both), open wide, cross again.
const HUZ = {
  IN_ACROSS: -0.65,     // wrist closer to the centre than this = arm is crossing
  OUT_ACROSS: -1.0,     // wrist back out past its own shoulder = arm open again
  BAND_TOP: -0.75, BAND_BOTTOM: 0.5,   // chest band (torso lengths from shoulders)
  OUT_BELOW: 0.65,      // dropping the hand this low also re-opens the arm
  DEBOUNCE: 0.22,       // both arms crossing together = one HUZ
};

export class HuzHuzHuz extends Move {
  key = "1";
  id = "huz";
  title = "HUZ HUZ HUZ";
  tagline = "Cross your arms into an X";
  audio = "assets/audio/huz_huz_huz.mp3";
  image = "assets/images/huz_huz_huz.jpg";
  color = "#ff8c28";
  steps = ["Cross your forearms into an X on your chest", "Open them wide, then cross again", "One arm at a time works too"];
  scoreLabel = "HUZ";
  ranks = [[0, "NPC behaviour"], [6, "HUZ apprentice"], [12, "Certified HUZZER"], [20, "HUZ HUZ GOD"]];
  activeHold = 2.0;

  reset() { super.reset(); this.armIn = { right: false, left: false }; }

  update(body, now, dt, scoring = true) {
    if (!body) { this.hint = "Step into the frame"; return; }
    const sm = body.shoulderMid, t = body.torso;
    const top = sm[1] + HUZ.BAND_TOP * t, bottom = sm[1] + HUZ.BAND_BOTTOM * t, outY = sm[1] + HUZ.OUT_BELOW * t;

    for (const [side, sign] of [["right", 1], ["left", -1]]) {
      const name = `${side}_wrist`;
      if (!body.visible(name, 0.25)) continue;
      const w = body.p(name);
      const pos = body.across(w) * sign;   // -1 at own shoulder, rises toward the other side
      if (!this.armIn[side]) {
        if (pos > HUZ.IN_ACROSS && w[1] >= top && w[1] <= bottom) {
          this.armIn[side] = true;
          if (now - this.lastHit > HUZ.DEBOUNCE) {
            if (scoring) this.score += 1;
            this.hit(now, "HUZ!");
          } else {
            this.lastHit = now;
          }
        }
      } else if (pos < HUZ.OUT_ACROSS || w[1] > outY) {
        this.armIn[side] = false;
      }
    }

    if (this.isActive(now)) this.hint = "HUZ HUZ HUZ!";
    else if (this.armIn.left || this.armIn.right) this.hint = "Now open your arms wide";
    else this.hint = "Cross your arms into an X";
  }
}

// ---------------------------------------------------------------- 6-7
// One hand up while the other comes down, switch back and forth.
const SPLIT_IN = 0.18;

export class SixSeven extends Move {
  key = "2";
  id = "67";
  title = "6-7";
  tagline = "Alternate hands up and down";
  audio = "assets/audio/six_seven.mp3";
  image = "assets/images/six_seven.jpg";
  imagePos = "center 12%";
  color = "#28d2ff";
  steps = ["Both hands out in front, palms up", "ONE hand goes up while the OTHER comes down", "Switch back and forth: six... seven..."];
  scoreLabel = "BEATS";
  ranks = [[0, "NPC behaviour"], [8, "Kinda mid"], [16, "6-7 certified"], [26, "SIX SEVEN GOD"]];
  activeHold = 1.2;

  reset() { super.reset(); this.lastUp = null; this.popNext = "6"; }

  update(body, now, dt, scoring = true) {
    if (!body) { this.hint = "Step into the frame"; return; }
    if (!(body.visible("left_wrist", 0.2) && body.visible("right_wrist", 0.2))) { this.hint = "Show both hands"; return; }
    const lw = body.p("left_wrist"), rw = body.p("right_wrist"), hipY = body.hipY;
    if (lw[1] > hipY && rw[1] > hipY) { this.hint = "Raise your hands to chest height"; return; }

    const diff = (lw[1] - rw[1]) / body.torso;   // > 0: right hand is higher
    let up = null;
    if (diff > SPLIT_IN && rw[1] < hipY) up = "right";
    else if (diff < -SPLIT_IN && lw[1] < hipY) up = "left";

    if (up && up !== this.lastUp) {
      if (this.lastUp !== null) {   // the first raise just arms the counter
        if (scoring) this.score += 1;
        this.hit(now, this.popNext);
        this.popNext = this.popNext === "6" ? "7" : "6";
      }
      this.lastUp = up;
    }

    if (this.isActive(now)) this.hint = "SIX SEVEN!";
    else this.hint = `Now ${this.lastUp === "right" ? "LEFT" : "RIGHT"} hand up, other one down`;
  }
}

// ---------------------------------------------------------------- GO SCUBA
// One hand pinches the nose, the other wafts the aura toward the face.
const SCUBA = { NOSE_DIST: 0.55, WAFT_WINDOW: 0.8, WAFT_PATH: 0.45 };

export class Scuba extends Move {
  key = "3";
  id = "scuba";
  title = "GO SCUBA";
  tagline = "Hold your nose, farm the aura";
  audio = "assets/audio/scuba.mp3";
  image = "assets/images/scuba.jpg";
  color = "#ff50aa";
  steps = ["LEFT hand pinches your nose", "RIGHT hand up, waft the aura toward your face", "Keep it going to farm aura points"];
  scoreLabel = "AURA";
  ranks = [[0, "Zero aura"], [300, "Aura detected"], [700, "Aura farmer"], [1100, "AURA LORD"]];
  activeHold = 0.4;

  reset() { super.reset(); this.auraTime = 0; this.trail = []; this.trailSide = null; }

  noseDist(body, side) {
    const nose = body.p("nose");
    let best = 1e9;
    for (const part of ["wrist", "index", "thumb"]) {
      const name = `${side}_${part}`;
      if (body.visible(name, 0.3)) {
        const q = body.p(name);
        best = Math.min(best, Math.hypot(q[0] - nose[0], q[1] - nose[1]));
      }
    }
    return best / body.shoulderWidth;
  }

  update(body, now, dt, scoring = true) {
    if (!body || !body.visible("nose", 0.5)) { this.hint = "Step into the frame, face the camera"; return; }

    const noseSide = STRICT_LEFT_HAND_SCUBA ? "left"
      : (this.noseDist(body, "left") <= this.noseDist(body, "right") ? "left" : "right");
    const auraSide = noseSide === "left" ? "right" : "left";
    const onNose = this.noseDist(body, noseSide) < SCUBA.NOSE_DIST;

    const wname = `${auraSide}_wrist`;
    if (auraSide !== this.trailSide) { this.trail = []; this.trailSide = auraSide; }
    let raised = false;
    if (body.visible(wname, 0.3)) {
      const w = body.p(wname);
      raised = w[1] < body.hipY - 0.15 * body.torso;
      this.trail.push([now, w[0], w[1]]);
    }
    while (this.trail.length && now - this.trail[0][0] > SCUBA.WAFT_WINDOW) this.trail.shift();
    let path = 0;
    for (let i = 1; i < this.trail.length; i++) {
      path += Math.hypot(this.trail[i][1] - this.trail[i - 1][1], this.trail[i][2] - this.trail[i - 1][2]);
    }
    path /= body.shoulderWidth;
    const wafting = raised && path > SCUBA.WAFT_PATH;

    if (onNose && wafting) {
      const first = !this.isActive(now);
      this.hit(now, first ? "SCUBA!" : "");
      if (scoring) { this.auraTime += dt; this.score = Math.floor(this.auraTime * 100); }
      this.hint = "AURA FARMING!";
    } else if (!onNose) this.hint = `Pinch your nose with your ${noseSide.toUpperCase()} hand`;
    else if (!raised) this.hint = `Raise your ${auraSide.toUpperCase()} hand`;
    else this.hint = `Waft the aura with your ${auraSide.toUpperCase()} hand`;
  }
}

export const MOVES = [new HuzHuzHuz(), new SixSeven(), new Scuba()];
