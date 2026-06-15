"""
PUBG Recoil Control — Weapon Data Manager
==========================================
Loads, saves, and provides access to weapon recoil patterns
and user settings stored in weapons.json.

Uses atomic file writes (write-temp → rename) to avoid data
corruption on unexpected shutdown.
"""

import json
import os
import tempfile
import logging
from copy import deepcopy
from typing import Any, Dict, List, Optional

from config import WEAPONS_JSON_PATH

log = logging.getLogger(__name__)

# Default blank state — used if weapons.json is missing
_DEFAULT_DATA: Dict[str, Any] = {
    'weapons': {},
    'settings': {
        'vertical_sensitivity': 1.0,
        'horizontal_sensitivity': 1.0,
        'active_scope': '1x',
        'scopes': {
            '1x': 1.0, '2x': 1.1, '3x': 1.2,
            '4x': 1.3, '6x': 1.5, '8x': 1.7,
        },
        'active_weapon': 'M416',
        'weapon_count': 2,
        'weapon_slots': {'1': 'M416', '2': 'SCAR-L'},
        'hotkey_toggle': 'f8',
        'enabled': False,
    },
}


class WeaponData:
    """
    Thread-safe-ish accessor for weapon configuration.
    All JSON I/O happens synchronously; the asyncio event loop
    calls these from executor threads when needed.
    """

    def __init__(self, path: Optional[str] = None) -> None:
        self._path = path or WEAPONS_JSON_PATH
        self._data: Dict[str, Any] = deepcopy(_DEFAULT_DATA)
        self.load()

    # -------------------------------------------------------------------
    # I/O
    # -------------------------------------------------------------------

    def load(self) -> None:
        """Load weapons.json from disk. Falls back to defaults on error."""
        if not os.path.exists(self._path):
            log.warning('%s not found — using defaults', self._path)
            self._save_internal()
            return

        try:
            with open(self._path, 'r', encoding='utf-8') as fh:
                loaded = json.load(fh)
            # Merge with defaults so new keys are always present
            merged = deepcopy(_DEFAULT_DATA)
            _deep_merge(merged, loaded)
            self._data = merged
            log.info('Loaded weapon config from %s', self._path)
        except (json.JSONDecodeError, OSError) as exc:
            log.error('Failed to load %s: %s — using defaults', self._path, exc)
            self._data = deepcopy(_DEFAULT_DATA)

    def save(self) -> None:
        """Persist current data back to disk atomically."""
        self._save_internal()

    def _save_internal(self) -> None:
        """Write JSON to a temp file then rename for atomicity."""
        dirname = os.path.dirname(self._path) or '.'
        try:
            fd, tmp_name = tempfile.mkstemp(
                suffix='.json', prefix='weapons_', dir=dirname,
            )
            with os.fdopen(fd, 'w', encoding='utf-8') as fh:
                json.dump(self._data, fh, indent=2, ensure_ascii=False)
            os.replace(tmp_name, self._path)
        except OSError as exc:
            log.error('Failed to write %s: %s', self._path, exc)

    # -------------------------------------------------------------------
    # Weapon queries
    # -------------------------------------------------------------------

    def list_weapons(self) -> List[str]:
        """Return a sorted list of weapon names."""
        return sorted(self._data.get('weapons', {}).keys())

    def has_weapon(self, name: str) -> bool:
        return name in self._data.get('weapons', {})

    def get_pattern(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Return a dict with 'vertical', 'horizontal', 'rpm' for *name*,
        or None if the weapon is unknown.
        """
        return self._data.get('weapons', {}).get(name)

    # -------------------------------------------------------------------
    # Settings accessors
    # -------------------------------------------------------------------

    @property
    def settings(self) -> Dict[str, Any]:
        return self._data['settings']

    @property
    def active_weapon(self) -> str:
        return self._data['settings'].get('active_weapon', 'M416')

    @active_weapon.setter
    def active_weapon(self, value: str) -> None:
        self._data['settings']['active_weapon'] = value
        self.save()

    @property
    def enabled(self) -> bool:
        return self._data['settings'].get('enabled', False)

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._data['settings']['enabled'] = value
        self.save()

    def get_vertical_sensitivity(self) -> float:
        return self._data['settings'].get('vertical_sensitivity', 1.0)

    def set_vertical_sensitivity(self, value: float) -> None:
        self._data['settings']['vertical_sensitivity'] = max(0.01, value)
        self.save()

    def get_horizontal_sensitivity(self) -> float:
        return self._data['settings'].get('horizontal_sensitivity', 1.0)

    def set_horizontal_sensitivity(self, value: float) -> None:
        self._data['settings']['horizontal_sensitivity'] = max(0.01, value)
        self.save()

    def get_scope_multiplier(self, scope: str) -> float:
        return self._data['settings'].get('scopes', {}).get(scope, 1.0)

    def set_scope_multiplier(self, scope: str, value: float) -> None:
        scopes = self._data['settings'].setdefault('scopes', {})
        scopes[scope] = max(0.01, value)
        self.save()

    @property
    def active_scope(self) -> str:
        return self._data['settings'].get('active_scope', '1x')

    @active_scope.setter
    def active_scope(self, value: str) -> None:
        self._data['settings']['active_scope'] = value
        self.save()

    @property
    def hotkey_toggle(self) -> str:
        return self._data['settings'].get('hotkey_toggle', 'f8')

    @hotkey_toggle.setter
    def hotkey_toggle(self, value: str) -> None:
        self._data['settings']['hotkey_toggle'] = value
        self.save()

    def get_weapon_slot(self, slot: str) -> Optional[str]:
        return self._data['settings'].get('weapon_slots', {}).get(slot)

    def set_weapon_slot(self, slot: str, weapon: str) -> None:
        slots = self._data['settings'].setdefault('weapon_slots', {})
        slots[slot] = weapon
        self.save()

    def get_current_pattern(self) -> Optional[Dict[str, Any]]:
        """Shortcut: return the pattern for the active weapon."""
        return self.get_pattern(self.active_weapon)

    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serializable snapshot for the GUI."""
        return deepcopy(self._data)


# -----------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------

def _deep_merge(base: Dict[str, Any], overlay: Dict[str, Any]) -> None:
    """Merge *overlay* into *base* in-place, recursing for nested dicts."""
    for key, value in overlay.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
