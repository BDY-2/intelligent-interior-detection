from dataclasses import dataclass


@dataclass(frozen=True)
class ShutdownStep:
    name: str
    ok: bool
    error: str = ""


@dataclass(frozen=True)
class ShutdownReport:
    steps: tuple[ShutdownStep, ...]
    @property
    def ok(self): return all(step.ok for step in self.steps)


class ShutdownCoordinator:
    def __init__(self): self._items = []
    def register(self, name, stop, order): self._items.append((order, name, stop))
    def shutdown(self):
        steps = []
        for _, name, stop in sorted(self._items):
            try: steps.append(ShutdownStep(name, bool(stop())))
            except Exception as exc: steps.append(ShutdownStep(name, False, str(exc)))
        return ShutdownReport(tuple(steps))
