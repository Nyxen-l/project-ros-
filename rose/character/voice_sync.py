"""Map actual TTS amplitude samples to a smoothed mouth-open value."""
import math

class VoiceSynchronizer:
    def __init__(self, *, smoothing: float = 0.45, noise_gate: float = 0.025) -> None:
        if not 0.0 < smoothing <= 1.0:
            raise ValueError("smoothing must be greater than 0 and at most 1.")
        if not 0.0 <= noise_gate < 1.0:
            raise ValueError("noise_gate must be between 0 and 1.")
        self.smoothing = smoothing
        self.noise_gate = noise_gate
        self._active = False
        self._mouth_open = 0.0

    @property
    def mouth_open(self) -> float:
        return self._mouth_open

    @property
    def active(self) -> bool:
        return self._active

    def start(self) -> None:
        self._active = True
        self._mouth_open = 0.0

    def update_amplitude(self, amplitude: float) -> float:
        if isinstance(amplitude, bool) or not isinstance(amplitude, (int, float)):
            raise TypeError("Audio amplitude must be a number.")
        if not math.isfinite(amplitude):
            raise ValueError("Audio amplitude must be finite.")
        if not self._active:
            return 0.0
        target = min(1.0, max(0.0, float(amplitude)))
        if target < self.noise_gate:
            target = 0.0
        self._mouth_open += (target - self._mouth_open) * self.smoothing
        return self._mouth_open

    def stop(self) -> None:
        self._active = False
        self._mouth_open = 0.0
