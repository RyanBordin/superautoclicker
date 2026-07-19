"""Persistência: config da última sessão e perfis nomeados reutilizáveis."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

CONFIG_DIR = Path.home() / ".config" / "autoclicker"
CONFIG_PATH = CONFIG_DIR / "config.json"
PROFILES_DIR = CONFIG_DIR / "profiles"

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9 _\-]+")

DEFAULT_SETTINGS: Dict[str, Any] = {
    "hours": "0",
    "minutes": "0",
    "seconds": "0",
    "millis": "100",
    "randomize": False,
    "variation_ms": "20",
    "button_choice": "Esquerdo",
    "click_type_choice": "Simples",
    "repeat_mode": "infinite",
    "repeat_count": "10",
    "position_mode": "current",
    "pos_x": "0",
    "pos_y": "0",
    "sequence": [],
    "duration_seconds": "0",
    "hotkey_choice": "F6",
}


def _sanitize_profile_name(name: str) -> str:
    name = name.strip()
    name = _SAFE_NAME_RE.sub("", name)
    return name


def load_last_settings() -> Dict[str, Any]:
    """Carrega a última configuração usada (auto-salva ao fechar o programa)."""
    if not CONFIG_PATH.exists():
        return dict(DEFAULT_SETTINGS)
    try:
        data = json.loads(CONFIG_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return dict(DEFAULT_SETTINGS)
    merged = dict(DEFAULT_SETTINGS)
    merged.update(data)
    return merged


def save_last_settings(data: Dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(data, indent=2))


def list_profiles() -> List[str]:
    if not PROFILES_DIR.exists():
        return []
    return sorted(p.stem for p in PROFILES_DIR.glob("*.json"))


def save_profile(name: str, data: Dict[str, Any]) -> str:
    safe_name = _sanitize_profile_name(name)
    if not safe_name:
        raise ValueError("Nome de perfil inválido.")
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    (PROFILES_DIR / f"{safe_name}.json").write_text(json.dumps(data, indent=2))
    return safe_name


def load_profile(name: str) -> Dict[str, Any]:
    safe_name = _sanitize_profile_name(name)
    path = PROFILES_DIR / f"{safe_name}.json"
    data = json.loads(path.read_text())
    merged = dict(DEFAULT_SETTINGS)
    merged.update(data)
    return merged


def delete_profile(name: str) -> None:
    safe_name = _sanitize_profile_name(name)
    path = PROFILES_DIR / f"{safe_name}.json"
    if path.exists():
        path.unlink()
