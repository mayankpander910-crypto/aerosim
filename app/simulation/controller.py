class FlightController:
    """Validates and maps UI/keyboard commands to normalized physical controls."""
    LIMITS = {"throttle": (0, 1), "elevator": (-1, 1), "aileron": (-1, 1),
              "rudder": (-1, 1), "flaps": (0, 1), "brakes": (0, 1)}

    @classmethod
    def validate(cls, values):
        clean = {}
        for key, value in values.items():
            if key in cls.LIMITS and value is not None:
                lo, hi = cls.LIMITS[key]
                number = float(value)
                if not lo <= number <= hi:
                    raise ValueError(f"{key} must be within [{lo}, {hi}]")
                clean[key] = number
            elif key == "gear" and value is not None:
                clean[key] = bool(value)
        return clean

    @staticmethod
    def keyboard_increment(control, direction, sensitivity=1.0, dt=0.1):
        increments = {"throttle": 0.04, "elevator": 0.12, "aileron": 0.15,
                      "rudder": 0.12, "flaps": 0.2}
        return direction*increments.get(control, 0.1)*sensitivity