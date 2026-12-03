import threading
import time

class FlightRecorder:
    def __init__(self):
        self.lock = threading.RLock()
        self.active = False
        self.name = None
        self.interval = 0.1
        self.samples = []
        self.last_sample_time = -1e9
        self.started_wall_time = None

    def start(self, name, interval=0.1):
        with self.lock:
            self.active = True
            self.name = name or time.strftime("Flight %Y-%m-%d %H-%M-%S")
            self.interval = interval
            self.samples = []
            self.last_sample_time = -1e9
            self.started_wall_time = time.time()
            return self.status()

    def capture(self, snapshot):
        with self.lock:
            if not self.active:
                return
            t = snapshot.get("time", 0)
            if t-self.last_sample_time+1e-9 >= self.interval:
                self.samples.append(snapshot)
                self.last_sample_time = t

    def stop(self):
        with self.lock:
            if not self.active:
                return None
            self.active = False
            return {"name": self.name, "interval": self.interval,
                    "samples": list(self.samples), "started_wall_time": self.started_wall_time}

    def status(self):
        with self.lock:
            return {"active": self.active, "name": self.name, "sample_count": len(self.samples),
                    "duration": self.samples[-1]["time"]-self.samples[0]["time"] if len(self.samples) > 1 else 0.0,
                    "interval": self.interval}