import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from app.config import REPORT_DIR

class ReportService:
    def __init__(self, recording_service):
        self.recordings = recording_service

    def generate_pdf(self, recording_id):
        data = self.recordings.get(recording_id)
        frames = data["frames"]
        if not frames:
            raise ValueError("Recording has no frames")
        path = REPORT_DIR / f"aerosim_report_{recording_id}.pdf"
        t = [f["time"] for f in frames]
        alt = [f["position"]["altitude"] for f in frames]
        speed = [f.get("airspeed", 0) for f in frames]
        vs = [f.get("vertical_speed", 0) for f in frames]
        aoa = [f.get("angle_of_attack", 0) for f in frames]
        lift = [f.get("lift", 0)/1000 for f in frames]
        drag = [f.get("drag", 0)/1000 for f in frames]
        throttle = [f["controls"]["throttle"]*100 for f in frames]
        aircraft = data.get("aircraft") or {}
        env = frames[0].get("environment", {})
        summary = data["summary"]
        with PdfPages(path) as pdf:
            fig = plt.figure(figsize=(11.69, 8.27))
            fig.patch.set_facecolor("#101316")
            fig.text(0.07, 0.90, "AEROSIM", color="#65B9C7", fontsize=26, family="monospace", weight="bold")
            fig.text(0.07, 0.84, "Flight Physics Report", color="#E8ECEE", fontsize=20)
            fig.text(0.07, 0.79, data["name"], color="#929DA3", fontsize=13)
            lines = [
                f"Aircraft: {data['aircraft_name']}    Recording ID: {recording_id}",
                f"Duration: {summary.get('duration', 0):.1f} s    Samples: {data['sample_count']}    Interval: {data['sample_interval']:.2f} s",
                f"Distance: {summary.get('distance', 0)/1000:.2f} km    Max altitude: {summary.get('max_altitude', 0):.1f} m",
                f"Max airspeed: {summary.get('max_airspeed', 0):.1f} m/s    Max load factor: {summary.get('max_load_factor', 0):.2f} g",
                "", "AIRCRAFT CONFIGURATION",
                f"Mass {aircraft.get('mass', 0):.1f} kg    Wing area {aircraft.get('wing_area', 0):.2f} m²    Span {aircraft.get('wingspan', 0):.2f} m",
                f"Engine {aircraft.get('engine_type')} × {aircraft.get('engine_count')}    Max thrust {aircraft.get('max_thrust', 0):.0f} N",
                "", "ENVIRONMENT AT RECORDING START",
                f"Wind {env.get('wind_speed', 0):.1f} m/s from {env.get('wind_direction', 0):.0f}°    Temperature {env.get('temperature_c', 15):.1f} °C",
                f"Pressure {env.get('pressure_hpa', 1013.25):.1f} hPa    Ground elevation {env.get('ground_elevation', 0):.1f} m",
                "", "MODEL & OBSERVATIONS",
                "6-DOF rigid-body model; RK4 integration; quaternion attitude; NED inertial frame.",
                f"Stall-flagged samples: {summary.get('stall_samples', 0)}. Estimated fuel used: {summary.get('fuel_used', 0):.2f} kg.",
                "Educational approximation only — not for flight training, navigation or operational use.",
            ]
            fig.text(0.07, 0.71, "\n".join(lines), color="#E8ECEE", fontsize=10.5, va="top", linespacing=1.65)
            pdf.savefig(fig)
            plt.close(fig)

            fig, axes = plt.subplots(3, 1, figsize=(11.69, 8.27), sharex=True)
            fig.patch.set_facecolor("white")
            for ax in axes:
                ax.grid(True, alpha=.25)
            axes[0].plot(t, speed, color="#247786", label="Airspeed")
            axes[0].plot(t, [f.get("ground_speed", 0) for f in frames], color="#B07C37", label="Ground speed")
            axes[0].set_ylabel("Speed (m/s)"); axes[0].legend()
            axes[1].plot(t, alt, color="#247786"); axes[1].set_ylabel("Altitude (m)")
            axes[2].plot(t, vs, color="#247786"); axes[2].set_ylabel("Vertical speed (m/s)"); axes[2].set_xlabel("Simulation time (s)")
            fig.suptitle("Velocity and altitude telemetry")
            fig.tight_layout(); pdf.savefig(fig); plt.close(fig)

            fig, axes = plt.subplots(3, 1, figsize=(11.69, 8.27), sharex=True)
            for ax in axes: ax.grid(True, alpha=.25)
            axes[0].plot(t, aoa, color="#247786"); axes[0].set_ylabel("Angle of attack (°)")
            axes[1].plot(t, lift, label="Lift"); axes[1].plot(t, drag, label="Drag"); axes[1].set_ylabel("Force (kN)"); axes[1].legend()
            axes[2].plot(t, throttle, color="#B07C37"); axes[2].set_ylabel("Throttle (%)"); axes[2].set_xlabel("Simulation time (s)")
            fig.suptitle("Aerodynamic and control response")
            fig.tight_layout(); pdf.savefig(fig); plt.close(fig)

            fig, ax = plt.subplots(figsize=(11.69, 8.27))
            north = [f["position"]["north"]/1000 for f in frames]
            east = [f["position"]["east"]/1000 for f in frames]
            ax.plot(east, north, color="#247786")
            ax.scatter(east[0], north[0], label="Start", color="green")
            ax.scatter(east[-1], north[-1], label="End", color="#B07C37")
            ax.set_xlabel("East (km)"); ax.set_ylabel("North (km)"); ax.set_title("Ground track"); ax.axis("equal"); ax.grid(True, alpha=.25); ax.legend()
            pdf.savefig(fig); plt.close(fig)
        return path