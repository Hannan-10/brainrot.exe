# brainrot.exe

Webcam pose game. Pick a move, the camera opens, and you get **15 seconds**.
While you do the move correctly, its audio plays on repeat.

| # | Move | How to do it | Score |
|---|------|--------------|-------|
| 1 | **HUZ HUZ HUZ** | Cross your forearms into an X on your chest, open wide, cross again (one arm at a time works too) | crosses |
| 2 | **6-7** | One hand goes up while the other comes down, then switch | up/down switches |
| 3 | **GO SCUBA** | Left hand pinches your nose, right hand waves the aura toward your face | aura points (100 per second) |

## Web version (`web/`)

The browser version runs fully on the player's device: MediaPipe Pose runs in the browser
and the camera feed never leaves the page. It works on desktop and phones, and the guide
for each move is an animated stick figure.

Run it locally (the camera needs `localhost` or `https`):

```bash
cd web
python -m http.server 8000
# open http://localhost:8000
```

`web/` is a static site with no build step, so any static host can serve it (GitHub Pages,
Netlify, Cloudflare Pages). Move logic lives in `web/js/moves.js` and mirrors `brainrot/moves/*.py`.

## Desktop version (Python)

```bash
pip install -r requirements.txt
python main.py
```

Python 3.9–3.12. Stand back so your head, shoulders and hands are in view.

**Controls:** `1` `2` `3` or click to choose · `ESC` back to the menu · `R`/`SPACE` next player · `F` fullscreen · `Q` quit

Each move has a looping guide clip on its menu card and in the corner of the game screen.

## Structure

```
brainrot.exe/
├── main.py                  # entry point
├── requirements.txt
├── assets/
│   ├── audio/               # huz_huz_huz.mp3, six_seven.mp3, scuba.mp3
│   └── guides/              # sample clips shown as "DO THIS" guides
└── brainrot/
    ├── config.py            # timer, camera index, paths
    ├── app.py               # menu -> countdown -> 15 s round -> results
    ├── pose_tracker.py      # MediaPipe Pose wrapper + Body geometry helpers
    ├── audio.py             # loops audio while the move is active
    ├── ui/
    │   ├── theme.py         # colors + fonts
    │   ├── draw.py          # pygame drawing helpers
    │   ├── video.py         # looping guide clips
    │   └── screens.py       # menu, HUD, countdown, results
    └── moves/
        ├── base.py          # Move base class
        ├── huz.py
        ├── six_seven.py
        └── scuba.py
```

Detection thresholds are constants at the top of each `moves/*.py` file. Raise or lower them
if detection feels too strict or too loose.
