from __future__ import annotations

import logging

from .meta_info import _pkg_meta


def get_logger() -> logging.Logger:
    return logging.getLogger(_pkg_meta.name)
