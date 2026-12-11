"""任务执行状态：用 dataclass 描述，并以"类本身"作为 ``tick.state`` 的 key。

``tick.state`` 是每次任务执行独享的 dict，任务重试或重新启动时由框架清空，
所以这里的状态对象生命周期与一次执行一致，无需手动重置。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from maaplus import Tick


@dataclass(slots=True)
class TickState:
    """状态基类。子类的所有字段都要有默认值，``of()`` 首次访问时无参构造。"""

    @classmethod
    def of(cls, tick: Tick) -> Self:
        """取出本次执行中属于 ``cls`` 的状态对象，不存在则创建。"""
        state = tick.state.get(cls)
        if state is None:
            state = tick.state[cls] = cls()
        return state


@dataclass(slots=True)
class Watchdog(TickState):
    """画面持续无法识别的看门狗。"""

    unknown_since: float | None = None

    def feed(self) -> None:
        """当前画面可识别。"""
        self.unknown_since = None

    def check(self, tick: Tick, limit_ms: int) -> None:
        """当前画面无法识别；超过 ``limit_ms`` 就抛错，交给框架落盘失败现场。"""
        now = tick.elapsed_ms()
        if self.unknown_since is None:
            self.unknown_since = now
        if now - self.unknown_since > limit_ms:
            raise TimeoutError(f"{tick.context.task_name}: 画面超过 {limit_ms} ms 无法识别")
