"""
=============================================================================
  stickers.py — Optional sticker hook (#13).

  Configure your own sticker file_ids via the MJ_STICKER_HI / MJ_STICKER_LMAO
  / MJ_STICKER_SAVAGE / MJ_STICKER_VIP env vars (or extend the dict below).

  How to get a sticker file_id:
   1. Send the sticker to your bot.
   2. Look at the incoming Message → message.sticker.file_id.
   3. Set that string into the env var.

  By default no stickers are configured → pick_sticker() returns None and the
  bot just sends text. This module is intentionally pure-Python with zero
  Telegram coupling, so it can be unit-tested.
=============================================================================
"""

from __future__ import annotations

import os
import random
from typing import Dict, Optional


# Env-driven mapping of trigger → sticker file_id.
# Keys MUST match the trigger labels passed to pick_sticker() below.
_STICKER_ENV_VARS: Dict[str, str] = {
    "hi": "MJ_STICKER_HI",
    "lmao": "MJ_STICKER_LMAO",
    "savage": "MJ_STICKER_SAVAGE",
    "vip": "MJ_STICKER_VIP",
}

# 5% chance to send a sticker even when one is configured (don't spam stickers).
DEFAULT_STICKER_RATE = float(os.environ.get("MJ_STICKER_RATE", "0.05"))


def _load_sticker_map() -> Dict[str, str]:
    out: Dict[str, str] = {}
    for label, env_name in _STICKER_ENV_VARS.items():
        val = os.environ.get(env_name, "").strip()
        if val:
            out[label] = val
    return out


_CACHED_MAP: Optional[Dict[str, str]] = None


def reload_stickers() -> None:
    """Force re-read of env vars (useful for tests / runtime config swap)."""
    global _CACHED_MAP
    _CACHED_MAP = None


def get_sticker_map() -> Dict[str, str]:
    global _CACHED_MAP
    if _CACHED_MAP is None:
        _CACHED_MAP = _load_sticker_map()
    return _CACHED_MAP


def pick_sticker(label: str, rate: Optional[float] = None) -> Optional[str]:
    """Return a configured sticker file_id for `label`, or None.

    Returns None when:
      - No sticker is configured for this label.
      - The probabilistic gate failed (rate parameter or DEFAULT_STICKER_RATE).
    """
    smap = get_sticker_map()
    if label not in smap:
        return None
    use_rate = DEFAULT_STICKER_RATE if rate is None else rate
    if use_rate <= 0:
        return None
    if random.random() >= use_rate:
        return None
    return smap[label]
