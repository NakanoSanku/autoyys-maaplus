"""各玩法共用的"战斗中 / 结算"单帧处理。"""

from __future__ import annotations

from dataclasses import dataclass

from maaplus import CONTINUE, TaskStep, Tick

from .state import TickState
from .ui import BLANK_AREA, GameUI

BATTLE_TIMEOUT_MS = 180_000


@dataclass(slots=True)
class BattleState(TickState):
    battles: int = 0                 # 本次执行累计进入的战斗场数
    fighting: bool = False           # 当前这场战斗是否已计数
    started_ms: float | None = None  # 当前这场战斗的起点（tick.elapsed_ms）


def battle_step(tick: Tick) -> TaskStep | None:
    """当前画面属于战斗流程时处理一步并返回下一帧节拍，否则返回 ``None``。

    战斗与结算期间一律 ``CONTINUE``：不让出界面所有权。
    每进入一场新战斗，``BattleState.of(tick).battles`` 加一。
    """
    state = BattleState.of(tick)

    # 结算（达摩 / 奖励）：点空白处继续
    if tick.match(GameUI.BATTLE_REWARD) or tick.match(GameUI.BATTLE_STATS):
        state.fighting = False
        state.started_ms = None
        if tick.cooldown("battle_reward", (300, 600, 1000)):
            tick.click_area(BLANK_AREA)
        return CONTINUE.after(300)

    if ready := tick.match(GameUI.BATTLE_READY):
        if tick.cooldown(GameUI.BATTLE_READY, (800, 1500)):
            ready.click()
        return CONTINUE.after(400)

    if tick.match(GameUI.IN_BATTLE):
        if not state.fighting:
            state.fighting = True
            state.battles += 1
        if state.started_ms is None:
            state.started_ms = tick.elapsed_ms()
        if tick.elapsed_ms() - state.started_ms > BATTLE_TIMEOUT_MS:
            raise TimeoutError("战斗超时")
        return CONTINUE.after(1000)

    return None
