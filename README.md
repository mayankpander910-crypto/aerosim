# AeroSim

**Understand flight. Explore physics.**

AeroSim is a local, educational aircraft physics and flight-analysis studio. It combines a Python six-degree-of-freedom simulation engine with a Three.js engineering workstation. Aircraft motion is calculated by the backend; the browser renders received state and never advances the physics.

> **Educational use only.** AeroSim is not a certified flight training device, aerodynamic database, navigation tool, or source of operational aircraft data. The five supplied aircraft are synthetic configurations and must not be used for real-world flight planning or aircraft operation.

## Delivered capabilities

- Ten functional workspaces: Flight Deck, Aircraft Library, Aircraft Designer, Flight Simulator, Aerodynamics Lab, Environmental Lab, Flight Recorder, Performance Analysis, Experiments, and Settings.
- Five editable synthetic aircraft profiles, duplication, custom configurations, validation, and factory restoration.
- Fixed-step 6-DOF rigid-body simulation with quaternion attitude and RK4 integration.
- Lift, drag, side force, pitching/rolling/yawing moments, control surfaces, flaps, landing-gear drag, brakes, and simplified ground contact.
- Linear lift region, drag polar, critical angle of attack, post-stall lift decay, stall warning, and load-factor estimate.
- Propeller and jet thrust approximations, density lapse, fuel-flow estimate, and illustrative engine-temperature response.
- ISA-style atmosphere, manual density override, meteorological wind, deterministic turbulence/gusts, and airspeed/ground-speed separation.
- Three.js aircraft, terrain grid, runway, force vectors, five camera modes, and render interpolation between 20 Hz state updates.
- Live airspeed, attitude, altitude, vertical-speed, heading, turn/throttle instruments and 16 telemetry channels.
- SQLite persistence for aircraft, sessions, recordings, experiments, and settings.
- Recording start/stop, saved summaries, replay, pause, speed selection, timeline seek, and A/B recording comparison.
- A/B experiments using isolated physics instances and common initial conditions.
- Performance charts, ground track, CSV/JSON export, and multi-page PDF flight reports.
- Dedicated simulation worker thread, fixed physics time step, state validation, and safe WebSocket disconnection handling.
- Local Three.js, Chart.js, and Lucide assets; no CDN or internet connection is needed after installation.

## Technology

**Backend:** Python 3.11+, FastAPI, Uvicorn, WebSockets, NumPy, SciPy, Pydantic, SQLAlchemy, SQLite, Pandas.

**Frontend:** HTML5, CSS3, JavaScript, Three.js, Chart.js, Lucide icons.

**Verification:** Pytest, HTTPX, FastAPI TestClient, headless Chromium integration checks.

## Quick start on Windows

1. Extract `AeroSim.zip` to a normal writable folder, for example `C:\AeroSim`.
2. Install 64-bit **Python 3.11 or newer** from <https://www.python.org/downloads/>. During installation, enable **Add python.exe to PATH**.
3. Double-click `run.bat`.
4. The launcher creates `.venv`, installs dependencies, initializes SQLite, starts the server, and opens the application.
5. Use **http://127.0.0.1:8000**. Keep the console window open. Press **Ctrl+C** to stop.

The first launch requires internet access to install Python packages. Subsequent launches use the local environment. Do not move `.venv` between computers; delete it and run `run.bat` again if necessary.

### Linux / macOS

```bash
chmod +x run.sh
./run.sh
```

### Manual installation

```bash
cd AeroSim
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m app.data_seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>. Interactive OpenAPI documentation is at <http://127.0.0.1:8000/docs>.

## Keyboard controls

| Input | Action |
|---|---|
| W / S | Elevator toward nose-up / nose-down |
| A / D | Left / right aileron |
| Q / E | Left / right rudder |
| Arrow Up / Down | Increase / decrease throttle |
| F | Cycle flap setting |
| G | Toggle landing gear |
| C | Center flight controls and release brakes |
| Space | Pause / resume |
| R | Reset simulation |

Mouse sliders provide the same controls. Control sensitivity is configurable in Settings.

## Physics model documentation

### Coordinate conventions and state

- **Inertial frame:** North–East–Down (NED), in metres.
- **Body frame:** x forward, y right, z down, with origin at the aircraft centre of mass.
- **Attitude:** unit quaternion rotating body coordinates into NED. Euler angles are derived only for display.
- **Velocity and angular rate:** body-fixed `[u, v, w]` and `[p, q, r]`.
- **Position derivative:** `p_dot = R(q) · v_body`.
- **Translational equation:** `v_dot = F_body/m - ω × v_body`, where `F_body` includes aerodynamic, thrust, gravity, and simplified ground forces.
- **Rotational equation:** `I · ω_dot + ω × (I · ω) = M_body`, solved with the full configured inertia tensor including Ixz.

Integration uses classical fourth-order Runge–Kutta with a configurable fixed step (default 0.01 s). Quaternion normalization is applied after each step. Display interpolation does not feed back into the simulation. Increasing simulation speed performs more fixed steps per wall-clock second; it does not enlarge the integration step.

### Aerodynamics

For air-relative speed `V`, density `ρ`, wing area `S`, span `b`, and chord `c`:

```text
q̄ = 0.5 ρ V²
L  = q̄ S CL
D  = q̄ S CD
CD = CD0 + flap/gear increments + k CL²,  k = 1 / (π · AR · e)
```

Lift and drag are constructed in wind axes and transformed into body axes. Sideslip produces side force and yaw/roll coupling. Nondimensional rates `p·b/(2V)`, `q·c/(2V)`, and `r·b/(2V)` provide damping. Elevator, aileron, rudder, and flaps produce configurable moments.

The lift curve is linear up to the critical angle, clipped to the configured coefficient range, then blended into a finite post-stall decay. Stall speed is `sqrt(2 n m g / (ρ S CLmax))`. This is an educational approximation, not a prediction of departure, spin, buffet, hysteresis, or a specific aircraft's stall behavior.

### Atmosphere and wind

Density follows an ISA-like temperature/pressure profile up to the validated altitude range. Users may override density directly. Meteorological wind direction is the direction **from** which wind blows. Air-relative body velocity is:

```text
v_air_body = v_body − R(q)ᵀ · v_wind_NED
```

Therefore airspeed and ground speed differ correctly in wind. Turbulence is a repeatable smooth disturbance with optional gust envelopes, not a certified Dryden/von Kármán implementation.

### Propulsion and fuel

Propeller and jet models use configurable maximum static thrust, throttle, density lapse, and a simplified speed-dependent factor. Multi-engine thrust is divided equally for display. Fuel flow is an estimate. Engine temperature is illustrative and first-order. **Aircraft mass remains constant during a run; fuel burn does not currently reduce mass.** Propeller torque, P-factor, gyroscopic moment, engine-out asymmetry, compressibility, and detailed fuel scheduling are outside the model.

### Ground and flight envelope

Ground contact uses a spring/damper normal force, rolling resistance, and brake-dependent friction. It is not a landing-gear structural model and does not include detailed tire side force, suspension, or terrain collision geometry. The envelope view combines quasi-steady stall speed, load-factor scaling, and configured maximum operating speed. Structural, propulsion, compressibility, and high-altitude limits are simplified.

### Validity and numerical safeguards

- Intended for subsonic, predominantly attached-flow educational analysis.
- No compressibility, aeroelasticity, structural failure, icing, detailed stall/spin, or high-fidelity ground effect.
- State validation detects non-finite values, excessive velocity/altitude, and quaternion drift.
- The worker stops on numerical divergence and reports the error rather than silently continuing.
- Aerodynamic coefficients remain configurable so users can inspect and challenge model assumptions.

## Data and persistence

Runtime data is stored below `data/`:

- `database/aerosim.db`: SQLite database.
- `aircraft/`: five sample JSON configurations.
- `recordings/`: full recorded telemetry documents.
- `reports/`: generated PDF reports.

Deleting a recording removes its database row and JSON telemetry file. Default aircraft cannot be deleted, but can be duplicated and modified. Settings and custom profiles persist across restarts. Back up the `data` directory to preserve work.

## API summary

| Area | Endpoints |
|---|---|
| Health/dashboard | `GET /api/health`, `GET /api/dashboard` |
| Aircraft | `GET/POST /api/aircraft`, `GET/PUT/DELETE /api/aircraft/{id}`, duplicate, restore, envelope |
| Simulation | `/api/simulation/start`, `pause`, `resume`, `reset`, `state`, `controls`, `environment`, `settings` |
| Telemetry | `GET /api/telemetry`, `GET /api/telemetry/full` |
| Recorder | `/api/recordings`, `start`, `stop`, `status`, `/{id}`, CSV and JSON exports |
| Replay | `POST /api/simulation/replay/{recording_id}` |
| Experiments | `GET/POST /api/experiments`, `POST /api/experiments/run`, `GET /api/experiments/{id}` |
| Reports | `GET /api/reports/{recording_id}` |
| Settings | `GET/PUT /api/settings` |
| Real time | `WS /ws/flight` |

The complete request/response schema is available in FastAPI OpenAPI at `/docs`.

## Tests

Run from the AeroSim directory:

```bash
python -m pytest -q
```

Current verified result: **54 passed**. Tests cover atmospheric density, wind, lift/drag, drag polar, stall, engine thrust, coordinate transforms, translational/rotational equations, RK4 accuracy, control processing, fixed-step simulation, telemetry, aircraft persistence, flight-envelope generation, simulation endpoints, WebSocket communication, recording/replay, CSV/JSON/PDF export, experiments, and settings.

Headless Chromium integration checks also exercised all ten views, the Three.js viewport, live WebSocket state, controls, recording, charts, environment updates, and experiment execution without browser JavaScript errors.

## Project structure

```text
AeroSim/
  app/
    api/            FastAPI routers
    physics/        aerodynamics, atmosphere, engine, rigid body, integrator
    simulation/     fixed-step worker, state, controls, recorder
    services/       aircraft, telemetry, recording, experiments, reports
    database/       SQLAlchemy connection, models, repository
    schemas/        Pydantic validation
    utils/          quaternion and coordinate math
  frontend/
    templates/      application shell
    static/         CSS, JavaScript, local vendor libraries, assets
  data/             sample aircraft and persistent runtime data
  tests/            physics, integration, API, and persistence tests
  run.bat           Windows launcher
  run.sh            Linux/macOS launcher
  requirements.txt
```

## Troubleshooting

- **Python not found:** reinstall Python 3.11+ and enable PATH, or use the `py` launcher.
- **Port 8000 already in use:** stop the other process or run Uvicorn manually with `--port 8010`.
- **Dependency installation fails:** check internet/proxy settings, delete `.venv`, and rerun the launcher.
- **Blank 3D view:** use a current browser with WebGL enabled. The application itself does not require a CDN.
- **Database or saved data problem:** stop the server and back up/remove `data/database/aerosim.db`; the next launch recreates factory profiles. This does not delete recording JSON files, but their database entries will need to be recreated.

## License and safety

Source code and synthetic configurations are supplied for education and experimentation. Third-party libraries retain their respective licenses. No real-world aircraft performance, airworthiness, or training suitability is claimed.