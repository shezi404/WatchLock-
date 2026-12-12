"""Rotating file log in the per-user data directory."""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from . import paths

_configured = False


def setup(name: str = "pcguardian") -> logging.Logger:
    global _configured
    logger = logging.getLogger("pcguardian")
    if _configured:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s [%(process)d] %(name)s: %(message)s")
    try:
        fh = RotatingFileHandler(paths.log_dir() / "pcguardian.log", maxBytes=512_000,
                                 backupCount=3, encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    except OSError:
        pass
    if sys.stderr is not None:
        sh = logging.StreamHandler(sys.stderr)
        sh.setFormatter(fmt)
        logger.addHandler(sh)
    _configured = True
    return logger
