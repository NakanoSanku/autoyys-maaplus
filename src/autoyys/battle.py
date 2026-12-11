"""各玩法共用的"战斗中 / 结算"单帧处理。"""

from __future__ import annotations

from maaplus import CONTINUE, TaskStep, Tick

from .ui import BLANK_AREA, GameUI

BATTLE_TIMEOUT_MS = 180_000
_START = "battle_start"
_SEEN = "battle_seen"


def battle_step(tick: Tick) -> TaskStep | None:
    """当前画面属于战斗流程时处理一步并返回下一帧节拍，否则返回 ``None``。

    战斗与结算期间一律 ``CONTINUE``：不让出界面所有权。
    每进入一场新战斗，``tick.state["battles"]`` 加一。
    """
    state = tick.state

    # 结算（达摩 / 奖励）：点空白处继续
    if tick.match(GameUI.BATTLE_REWARD) or tick.match(GameUI.BATTLE_STATS):
        state.pop(_START, None)
        state[_SEEN] = False
        if tick.cooldown("battle_reward", (300, 600, 1000)):
            tick.click_area(BLANK_AREA)
        return CONTINUE.after(300)

    if ready := tick.match(GameUI.BATTLE_READY):
        if tick.cooldown(GameUI.BATTLE_READY, (800, 1500)):
            ready.click()
        return CONTINUE.after(400)

    if tick.match(GameUI.IN_BATTLE):
        if not state.get(_SEEN):
            state[_SEEN] = True
            state["battles"] = state.get("battles", 0) + 1
        started = state.setdefault(_START, tick.elapsed_ms())
        if tick.elapsed_ms() - started > BATTLE_TIMEOUT_MS:
            raise TimeoutError("战斗超时")
        return CONTINUE.after(1000)

    return None


def watchdog(tick: Tick, key: str, limit_ms: int, known: bool) -> None:
    """画面持续无法识别超过 ``limit_ms`` 就抛错，交给框架落盘失败现场。"""
    if known:
        tick.state.pop(key, None)
        return
    started = tick.state.setdefault(key, tick.elapsed_ms())
    if tick.elapsed_ms() - started > limit_ms:
        raise TimeoutError(f"{tick.context.task_name}: 画面超过 {limit_ms} ms 无法识别")
