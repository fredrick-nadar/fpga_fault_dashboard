FPGA Fault Dashboard
====================

A small Django + React project that simulates and visualizes FPGA TMR (triple modular redundancy) behavior and injected faults. It can either drive a real Icarus Verilog simulation (if installed) or run a built-in demo mode so you can try the UI locally without additional tools.

Quick feature overview
- Single-page React frontend (built into `frontend/build`) served by Django.
- WebSocket-powered live updates via Django Channels (Daphne ASGI server).
- Simulator engine that either runs Icarus Verilog (iverilog + vvp) or produces demo data if iverilog is not available.
- Buttons to START/STOP the sim, INJECT a fault, and HEAL the fault.

Files you should care about
- `backend/` - Django project and Channels configuration
  - `backend/asgi.py` – ASGI application + Channels routing
  - `backend/urls.py` – HTTP routes (serves the React `index.html` template)
  - `simulator/` – app with `consumers.py`, `engine.py`, `routing.py`
- `backend/frontend/` - React app source (TypeScript)
  - `src/App.tsx` – frontend logic and WebSocket client
  - `build/` – production bundle (after `npm run build`)

Prerequisites
- Python 3.10+ (project used Python 3.12 locally)
- A virtual environment for Python (recommended)
- Node.js + npm (to rebuild frontend if needed)
- Optional: Icarus Verilog (`iverilog` & `vvp`) if you want to run the real Verilog simulation

Recommended Python packages (example):
- Django
- channels
- daphne
- whitenoise
- corsheaders

Commands (PowerShell)

# create & activate venv (example)
python -m venv venv
venv\Scripts\Activate.ps1

# install Python deps (if you have a requirements file)
pip install -r requirements.txt
# or install minimally
pip install django channels daphne whitenoise corsheaders

# build frontend (if you change frontend code)
cd backend\frontend
npm install
npm run build

# collect static files into Django's STATIC_ROOT
cd ..\
python manage.py collectstatic --noinput

# start ASGI server (Daphne) — required for WebSockets
cd backend
# stop any `manage.py runserver` using the same port first
daphne -b 0.0.0.0 -p 8000 backend.asgi:application

Open: http://localhost:8000

Notes / Troubleshooting
- WebSocket path
  - The frontend connects to `ws://<host>/ws/sim/`. Daphne (ASGI) must be used — `manage.py runserver` will not handle production-style WebSockets reliably for this setup.
- If the WebSocket connects then immediately disconnects:
  - Check Daphne console for tracebacks.
  - If `iverilog` is not installed, the engine runs in a DEMO mode that simulates data. This allows UI testing without 3rd-party binaries.
- If you want real simulation data, install Icarus Verilog and ensure `iverilog` is on your PATH.
  - Windows: download and install from http://bleyer.org/icarus/
  - After installing, reopen your shell and verify: `iverilog -V`
- Static file errors (MIME / 404s)
  - Ensure `STATICFILES_DIRS` points to `frontend/build/static`, run `collectstatic`, and use Whitenoise middleware to serve static files with Daphne.

Developer tips
- Frontend development: use `npm start` inside `backend/frontend` for the React dev server during development, but remember you must rebuild and run `collectstatic` to serve a production build via Django.
- Logs and local simulation files are written to the platform temporary directory (see `simulator/engine.py`) and `backend/staticfiles`.

License & contribution
- No license specified. Add one if you plan to publish this repo.

If you want, I can:
- Add a `requirements.txt` and a lightweight `Makefile` / `ps1` script to automate the common steps.
- Create a `RELEASE.md` with instructions for packaging and deployment.

Enjoy!