"""寄养：式神育成里"我的寄养"为空时，进入列表首位好友的结界寄养第一只式神。

好友列表由游戏按结界卡优劣排序，demo 直接取默认选中的第一位。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

from maaplus import CONTINUE, DONE, App, TaskResult, TaskStep, Tick

from ..config import FosterConfig
from ..state import TickState, Watchdog
from ..ui import FOSTER_FIRST_CARD, GameUI, Scene

logger = logging.getLogger(__name__)

NAME = "foster"
SETTLE_TICKS = 3  # 连续这么多帧既没有"+"也没有空位，才认定无需寄养
PICK_RETRIES = 3  # 点式神卡这么多次仍没有确认框，视为无法寄养


@dataclass(slots=True)
class FosterState(TickState):
    placed: bool = False  # 已点过"确定"完成寄养
    picks: int = 0        # 在好友结界里点式神卡的次数
    idle: int = 0         # 连续多少帧既没有"+"也没有空位


def register(app: App[Scene], config: FosterConfig, *, priority: int = 10) -> None:
    """``config.every_hours`` 的周期调度由 app.schedule() 安排，这里只注册任务。"""
    @app.task(NAME, context=Scene.NURTURE, priority=priority, timeout=timedelta(minutes=5))
    def foster(tick: Tick) -> TaskResult | TaskStep:
        state = FosterState.of(tick)
        watchdog = Watchdog.of(tick)

        # 确认寄养
        if tick.match(GameUI.FOSTER_PROMPT):
            if (ok := tick.match(GameUI.FOSTER_OK)) and tick.cooldown(GameUI.FOSTER_OK, (1500, 3000)):
                ok.click()
                state.placed = True
            return CONTINUE.after(600)

        # 好友列表：默认选中第一位，直接进入其结界
        if tick.match(GameUI.FOSTER_LIST):
            if (enter := tick.match(GameUI.FOSTER_ENTER)) and tick.cooldown(GameUI.FOSTER_ENTER, (2500, 5000)):
                enter.click()
            return CONTINUE.after(800)

        if not tick.match(GameUI.NURTURE_TITLE):
            watchdog.check(tick, 30_000)
            return CONTINUE.after(500)
        watchdog.feed()

        if state.placed:
            logger.info("寄养完成")
            return DONE

        # 好友结界里有空位：点底部第一张式神卡，弹出确认框
        if tick.match(GameUI.FOSTER_SLOT):
            state.idle = 0
            # 自己已在这位好友处寄养时，另一个空位仍在但底部没有式神卡，点了不会有确认框
            if state.picks >= PICK_RETRIES:
                logger.info("点选式神后没有出现确认框，判断为已在寄养中，结束")
                return DONE
            if tick.cooldown("pick_card", (1500, 3000)):
                tick.click_area(FOSTER_FIRST_CARD)
                state.picks += 1
            return CONTINUE.after(600)

        # 自己的育成页："我的寄养"为空
        if add := tick.match(GameUI.FOSTER_ADD):
            state.idle = 0
            if tick.cooldown(GameUI.FOSTER_ADD, (1500, 3000)):
                add.click()
            return CONTINUE.after(600)

        state.idle += 1
        if state.idle >= SETTLE_TICKS:
            logger.info("当前没有可寄养的位置（已在寄养中，或所选好友结界已满）")
            return DONE
        return CONTINUE.after(500)
