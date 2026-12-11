"""读取 config.toml；缺失的字段使用默认值。"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RESOURCE_DIR = ROOT / "resource"
IMAGE_DIR = RESOURCE_DIR / "image"
DEFAULT_CONFIG = ROOT / "config.toml"


@dataclass(frozen=True, slots=True)
class DeviceConfig:
    adb_path: str = ""  # 留空则自动探测
    address: str = ""   # 留空则使用探测到的第一个设备，如 127.0.0.1:16384


@dataclass(frozen=True, slots=True)
class RunConfig:
    tasks: tuple[str, ...] = ("foster", "raid", "explore")
    interval: int = 400      # 默认 Tick 间隔（毫秒）
    debug_dir: str = "debug_out"


@dataclass(frozen=True, slots=True)
class ExploreConfig:
    rounds: int = 3          # 探索几轮（打掉首领算一轮）
    max_swipes: int = 8      # 连续滑动这么多次仍找不到怪就退出本轮


@dataclass(frozen=True, slots=True)
class RaidConfig:
    max_battles: int = 0     # 0 = 一直打到突破券用完


@dataclass(frozen=True, slots=True)
class FosterConfig:
    every_hours: float = 6.0  # 启动时执行一次，之后每隔这么久再检查一次；0 = 只执行一次


@dataclass(frozen=True, slots=True)
class Config:
    device: DeviceConfig = field(default_factory=DeviceConfig)
    run: RunConfig = field(default_factory=RunConfig)
    explore: ExploreConfig = field(default_factory=ExploreConfig)
    raid: RaidConfig = field(default_factory=RaidConfig)
    foster: FosterConfig = field(default_factory=FosterConfig)


def _section(cls: type, data: dict[str, Any], name: str) -> Any:
    known = {item.name for item in fields(cls)}
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"config.toml [{name}] 存在未知字段: {', '.join(sorted(unknown))}")
    values = {key: tuple(value) if isinstance(value, list) else value for key, value in data.items()}
    return cls(**values)


def load_config(path: Path | None = None) -> Config:
    path = path or DEFAULT_CONFIG
    if not path.exists():
        return Config()
    with path.open("rb") as file:
        raw = tomllib.load(file)
    sections = {item.name: item.type for item in fields(Config)}
    unknown = set(raw) - set(sections)
    if unknown:
        raise ValueError(f"config.toml 存在未知配置段: {', '.join(sorted(unknown))}")
    types = {
        "device": DeviceConfig, "run": RunConfig, "explore": ExploreConfig,
        "raid": RaidConfig, "foster": FosterConfig,
    }
    return Config(**{name: _section(types[name], raw.get(name, {}), name) for name in types})
