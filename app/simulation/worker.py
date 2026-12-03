import threading
import time
from app.config import MAX_STEPS_PER_CYCLE

class SimulationWorker:
    """Dedicated fixed-step thread; rendering and network clients never advance physics."""
    def __init__(self, engine):
        self.engine = engine
        self.thread = None
        self.stop_event = threading.Event()
        self.cycles = 0
        self.dropped_cycles = 0

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run, name="AeroSimPhysicsWorker", daemon=True)
        self.thread.start()

    def _run(self):
        previous = time.perf_counter()
        accumulator = 0.0
        while not self.stop_event.is_set():
            now = time.perf_counter()
            elapsed = min(0.1, now-previous)
            previous = now
            with self.engine.lock:
                running = self.engine.running and self.engine.started
                dt = self.engine.dt
                speed = self.engine.speed
            if running:
                accumulator += elapsed*speed
                steps = int(accumulator/dt)
                if steps:
                    accumulator -= steps*dt
                    if steps > MAX_STEPS_PER_CYCLE:
                        self.dropped_cycles += 1
                        steps = MAX_STEPS_PER_CYCLE
                        accumulator = 0.0
                    try:
                        with self.engine.lock:
                            for _ in range(steps):
                                if not self.engine.running:
                                    break
                                self.engine.step_once()
                        self.cycles += 1
                    except Exception as exc:
                        with self.engine.lock:
                            self.engine.running = False
                            self.engine.last_error = f"Numerical simulation stopped: {exc}"
                        accumulator = 0.0
            else:
                accumulator = 0.0
            time.sleep(0.0008)

    def stop(self):
        self.stop_event.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)

    def status(self):
        return {"alive": bool(self.thread and self.thread.is_alive()), "cycles": self.cycles,
                "dropped_cycles": self.dropped_cycles}