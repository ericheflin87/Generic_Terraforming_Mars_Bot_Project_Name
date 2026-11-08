"""Per-seat tuning knobs for the bench. Each seat runs in its own thread; a Brain with `knobs` set
installs them in observe(), and valuation code reads them through knob(). Live seats set none,
so every knob reads its default."""
import threading

_TL = threading.local()


def knob(name, default):
    return getattr(_TL, name, default)


def install(knobs):
    _TL.__dict__.clear()
    for k, x in (knobs or {}).items():
        setattr(_TL, k, x)
