# ♟️ ChessTok

> **TikTok-style Vertical Short-Form Chess Feed & Stockfish Engine Game Review**

ChessTok brings the addictive, immersive vertical scrolling experience of TikTok and Instagram Reels to chess games, puzzles, viral blunders, and grandmaster brilliancies!

---

## ⚡ Features

### 📱 TikTok / Reels Experience
- **Vertical Feed Navigation**: Swipe or scroll between viral games, tactical quizzes, immortal sacrifices, and famous blunders.
- **Interactive Action Bar**:
  - ❤️ **Like**: Animated heart with live like counters.
  - 💬 **Comments Drawer**: Slide-up drawer to read and post community comments.
  - 🔖 **Bookmark**: Save games to favorites.
  - ↗️ **Share**: Instant clipboard copy of the reel link.
  - 🔄 **Board Flip**: Flip orientation between White and Black.
  - 🎵 **Vinyl Audio**: Synthesized realistic chess sound effects (Move, Heavy Capture, Check, Castle, Brilliant chord, Blunder gong!).

### 🧠 Stockfish 19 Engine & Move Classification
- **Real-Time Evaluation**:
  - Live vertical **Evaluation Bar** showing win percentage and centipawn advantage (`+2.4`, `-3.8`, `M2`).
- **Chess.com-style Move Classifications**:
  - `!! Brilliant` (Tactical piece sacrifice maintaining winning edge)
  - `! Great Find` (Only winning move in a critical position)
  - `⭐ Best Move` (Top Stockfish engine line)
  - `✓ Excellent` (High-accuracy move)
  - `?! Inaccuracy` (Suboptimal position loss)
  - `? Mistake` (Giving away advantage)
  - `?? Blunder` (Critical turn or allowing mate)
  - `✕ Miss` (Missed tactical opportunity)
- **Game Review Summary**:
  - Accuracy percentages for White & Black (e.g. 94.2% vs 81.5%).
  - Move category count breakdown table.
  - Key Turning Points with 1-click jump to move.

### 🧩 "Guess the Move" Puzzle Mode
- Interactive chessboard supporting drag-and-drop or click-to-move.
- Instant feedback when finding the brilliant solution.

### 📥 Game Importer
Import one standard game at a time, up to 100,000 PGN characters and 600 plies.
One Stockfish worker handles up to four pending imports including the running game. The last 100 job results are kept in SQLite. Interrupted imports can be retried after restart.
- **Paste PGN**: Analyze any PGN string and generate a new ChessTok reel immediately.
- **Chess.com Integration**: Fetch recent archived games by username and review them.
- **Lichess Integration**: Fetch live user games directly into ChessTok.

---

## 🛠️ Tech Stack

### Backend (`be-chesstok`)
- **FastAPI**: Modern, asynchronous Python web framework.
- **Stockfish 19**: Precompiled UCI engine for Linux and Windows.
- **python-chess**: Move generation, PGN parsing, and board validation.
- **Pydantic v2**: High-speed schema validation.
- **pytest**: Automated testing suite.

### Frontend (`fe-chesstok`)
- **React 19 & TypeScript**: Responsive, component-driven UI.
- **Vite 6**: Fast build tool and dev server.
- **Tailwind CSS**: Modern dark-mode aesthetic with custom animations.
- **chess.js**: In-browser move validation and game tree handling.
- **Lucide Icons**: Crisp SVG iconography.
- **Web Audio API**: Native sound synthesis with no external MP3 dependencies.

---

## 🚀 Quick Start

### 1. Run Everything (One Command)
```bash
./start.sh
```

### 2. Or Run Services Manually:

#### Backend
```bash
cd be-chesstok
# Using Linux virtualenv
source .venv-linux/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation will be available at: [http://localhost:8000/docs](http://localhost:8000/docs)

#### Frontend
```bash
cd fe-chesstok
npm run dev
```
Open your browser at: [http://localhost:5173](http://localhost:5173)

---

## 🎮 Keyboard Shortcuts

| Key | Action |
| --- | --- |
| `↑` (Up Arrow) | Previous Reel |
| `↓` (Down Arrow) | Next Reel |
| `←` (Left Arrow) | Step Backward (Move -1) |
| `→` (Right Arrow) | Step Forward (Move +1) |
| `Space` | Play / Pause Auto-Replay |
| `F` | Flip Chessboard Orientation |

---

## 🧪 Testing

Run backend tests:
```bash
cd be-chesstok
PYTHONPATH=. .venv-linux/bin/pytest tests/ -v
```

For local checks, install `be-chesstok/requirements-dev.txt` in the backend virtual environment and run `npm ci` in `fe-chesstok`. Run `./check` from the repository root. Enable the same checks before commits with `git config core.hooksPath .githooks`.

After a build, run `npm run test:layout` in `fe-chesstok` with Chrome installed or set `CHROME_PATH` to a Chromium executable.
