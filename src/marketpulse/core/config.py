"""Load versioned YAML configs and record their content hashes."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class LoadedConfig:
    path: str
    sha256: str
    data: dict[str, Any]


def load_config(rel_path: str) -> LoadedConfig:
    p = ROOT / rel_path
    if not p.is_file():
        raise ConfigError(f"config not found: {rel_path}")
    raw = p.read_bytes()
    data = yaml.safe_load(raw)
    if not isinstance(data, dict) or "id" not in data or "version" not in data:
        raise ConfigError(f"{rel_path}: config must be a mapping with id and version")
    return LoadedConfig(rel_path, hashlib.sha256(raw).hexdigest(), data)
