"""MaaFramework 原生对象的装配：控制器（ADB）、资源、Tasker。

MaaPlus 不封装设备连接，这部分属于应用层。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from maa.controller import AdbController
from maa.resource import Resource
from maa.tasker import Tasker
from maa.toolkit import Toolkit

from .config import RESOURCE_DIR, ROOT, DeviceConfig

logger = logging.getLogger(__name__)

@dataclass(slots=True)
class Maa:
    tasker: Tasker
    controller: AdbController
    resource: Resource


def init_toolkit() -> None:
    """MaaFramework 自身的日志与配置落在项目根目录的 config/、debug/ 下。"""
    Toolkit.init_option(str(ROOT))


def find_devices() -> list[Any]:
    return list(Toolkit.find_adb_devices())


def connect(config: DeviceConfig) -> AdbController:
    """按配置连接设备；adb_path / address 留空时使用自动探测结果。"""
    devices = find_devices()
    chosen = None
    if config.address:
        chosen = next((item for item in devices if item.address == config.address), None)
    elif devices:
        chosen = devices[0]

    if chosen is not None:
        adb_path = config.adb_path or str(chosen.adb_path)
        controller = AdbController(
            adb_path=adb_path,
            address=chosen.address,
            screencap_methods=chosen.screencap_methods,
            input_methods=chosen.input_methods,
            config=chosen.config,
        )
        label = f"{chosen.name} ({chosen.address})"
    elif config.adb_path and config.address:
        controller = AdbController(adb_path=config.adb_path, address=config.address)
        label = config.address
    else:
        raise RuntimeError(
            "没有找到可用的 ADB 设备：请启动模拟器，或在 config.toml 的 [device] 中填写 adb_path 与 address"
        )

    if not controller.post_connection().wait().succeeded:
        raise RuntimeError(f"连接设备失败: {label}")
    logger.info("已连接设备 %s", label)
    return controller


def load_resource() -> Resource:
    resource = Resource()
    if not resource.post_bundle(str(RESOURCE_DIR)).wait().succeeded:
        raise RuntimeError(f"加载资源失败: {RESOURCE_DIR}")
    return resource


def build(config: DeviceConfig) -> Maa:
    """连接设备并加载资源。绑定 Tasker 交给 ``App.from_maa(bind=True)``。"""
    init_toolkit()
    return Maa(tasker=Tasker(), controller=connect(config), resource=load_resource())
