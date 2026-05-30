# NOVA Vision Canvas

NOVA Vision Canvas is an ultra-futuristic, AI-powered spatial interaction and air-drawing system. By combining thread-safe optical capture (OpenCV), high-precision skeletal hand tracking (MediaPipe), and real-time GPU-accelerated drawing pipelines (Pygame), it recreates the experience of a sci-fi holographic user interface right in your terminal.

---

## Key Features

1. **Low-Latency Hand Tracking**: Wrapped MediaPipe Hands pipeline optimized with thread-isolated video capture and scale-independent coordinates.
2. **Exponential Moving Average (EMA) Smoothing**: Eliminates hand tremors and micro-shaking, keeping drawing lines and cursor hover selections stable.
3. **Cyberpunk UI & HUD**: Immersive dark-neon HUD featuring real-time diagnostic telemetry: FPS, gesture name, tracker confidence, active brush states, and a rolling log console of recent system events.
4. **Holographic Control Menu**: A floating translucent menu panel that glides elastically behind the hand. Includes buttons to change colors, select brushes, adjust sizes, undo, toggle AI, or clear.
5. **Tactile Hover-Dwell Selection**: Select menu items hands-free! Hovering the cursor over any button starts an animated progress ring. Holding it for 1.0 second completes the click, accompanied by particle explosions and audio beeps.
6. **Programmatic Synthesizer**: Self-contained sound engine that generates futuristic sound effects (sine sweeps, chimes, beeps) using pure math at launch—no assets download required.
7. **Warping Coordinate Grid**: A full-screen neon background grid that warps elastically under cursor grid ripples whenever drawing begins or a purge occurs.
8. **AI Shape Correction & Morphing**: When drawing completes, a geometric fitting engine identifies circles, rectangles, triangles, or straight lines and morphs the hand-drawn path into perfect mathematical shapes.
9. **Dual Save System**: Thumbs-up gesture exports both a full HUD screenshot and a transparent vector-like drawing PNG directly to the `exports/` folder.

---

## Gesture Controls Reference

| Gesture | Icon | Action Mode | Details |
| :--- | :---: | :--- | :--- |
| **Index Up** | ☝ | **Cursor Hover** | Moves the cursor ring. Hover over menu items to select them. |
| **Index + Middle Up** | ✌ | **Neon Drawing** | Draws lines on the screen with the selected brush type. |
| **Thumb + Index Pinch** | 🤏 | **Energy Erase** | Erases completed strokes within the cursor radius. Spawns red spark discharge. |
| **OK Sign (Pinch + 3 up)**| 👌 | **Holo Menu Toggle** | Opens or closes the floating holographic menu at the hand center. |
| **Thumbs Up** | 👍 | **Export Canvas** | Hold for 1.1s to save drawing PNG and HUD screenshot to `/exports`. |
| **Open Palm** | ✋ | **System Discharge** | Hold for 0.8s to wipe the canvas with a grid shockwave and particle blast. |

---

## Futuristic Brush Suite

- **Neon Brush**: Glowing core overlaying wide, additively blended light envelopes.
- **Laser Brush**: Intense narrow line with lightning discharge sparks firing from the trail.
- **Energy Brush**: Simulates electric plasma arcs by dividing segments and adding random perpendicular offsets.
- **Particle Brush**: Emits circles of fading energy along the drawing path.

---

## Installation & Setup

### Prerequisites
- Python 3.9, 3.10, or 3.11 (Recommended).
- Webcam connected.

### Install Dependencies
Navigate to the project root directory and install requirements:
```bash
pip install -r requirements.txt
```

### Launch System
Run the main script to start the application:
```bash
python main.py
```

---

## System Architecture

```
AR Drawing/
├── requirements.txt
├── README.md
├── main.py
├── assets/                    # Created automatically at start-up
│   ├── sounds/                # Programmatically synthesized wav files
│   └── fonts/                 # Google Font Orbitron-Medium.ttf
└── src/
    ├── __init__.py
    ├── camera.py              # Threaded webcam frame acquirer
    ├── tracker.py             # MediaPipe Hands + EMA smoothing
    ├── gesture.py             # Rule-based scale-independent gesture parser
    ├── canvas.py              # Brush drawings renderer & undo database
    ├── ai_enhancer.py         # Shape fitting (Line, Circle, Rect, Tri) & Morphing
    ├── ui.py                  # Cylindrical HUD layout & Hologram menu
    ├── effects.py             # Particle system, cursor rings, grid ripple mesh
    └── audio.py               # Sound synthesizer and Pygame audio mixer link
```
