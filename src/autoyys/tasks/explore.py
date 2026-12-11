"""探索：在章节页点"探索"，场景内见怪就打，没怪就向前滑，打完退出算一轮。"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

from maaplus import CONTINUE, DONE, YIELD, App, TaskResult, TaskStep, Tick

from ..battle import BattleState, battle_step
from ..config import ExploreConfig
from ..state import TickState, Watchdog
from ..ui import GameUI, Scene

logger = logging.getLogger(__name__)

NAME = "explore"
SWIPE_FORWARD = [(1050, 140), (450, 140)]  # 在天空处向左拖动，场景向前滚动


@dataclass(slots=True)
class ExploreState(TickState):
    rounds: int = 0          # 已完成的轮数
    swipes: int = 0          # 上一场战斗之后连续向前滑的次数
    in_scene: bool = False   # 本轮是否进过探索场景


def register(app: App[Scene], config: ExploreConfig, *, priority: int = 1) -> None:
    @app.task(NAME, context=Scene.CHAPTER, priority=priority, timeout=timedelta(hours=2))
    def explore(tick: Tick) -> TaskResult | TaskStep:
        state = ExploreState.of(tick)
        watchdog = Watchdog.of(tick)

        if step := battle_step(tick):
            state.swipes = 0
            return step

        # 退出确认框：只有本任务决定退出时才会出现
        if tick.match(GameUI.EXPLORE_EXIT_PROMPT):
            if (confirm := tick.match(GameUI.CONFIRM)) and tick.cooldown(GameUI.CONFIRM, (1000, 2000)):
                confirm.click()
            return CONTINUE.after(500)

        # 探索场景内
        if tick.match(GameUI.EXPLORE_SCENE):
            watchdog.feed()
            state.in_scene = True
            if fight := tick.match(GameUI.EXPLORE_FIGHT):
                # 怪会走动，命中当帧立刻点
                if tick.cooldown("fight", 1200):
                    fight.click()
                return CONTINUE.after(400)
            if state.swipes >= config.max_swipes:
                if (back := tick.match(GameUI.BACK)) and tick.cooldown(GameUI.BACK, (1500, 3000)):
                    logger.info("没有可打的怪了，退出本轮探索")
                    back.click()
                return CONTINUE.after(600)
            if tick.cooldown("swipe", 1500):
                tick.swipe(SWIPE_FORWARD)
                state.swipes += 1
            return CONTINUE.after(600)

        # 章节页：一轮的安全边界
        if button := tick.match(GameUI.CHAPTER_EXPLORE):
            watchdog.feed()
            if state.in_scene:
                state.in_scene = False
                state.rounds += 1
                state.swipes = 0
                logger.info(
                    "探索完成 %d/%d 轮（累计战斗 %d 场）",
                    state.rounds, config.rounds, BattleState.of(tick).battles,
                )
            if state.rounds >= config.rounds:
                return DONE
            if tick.preemption_pending:
                return YIELD
            if tick.cooldown(GameUI.CHAPTER_EXPLORE, (2500, 5000)):
                button.click()
            return CONTINUE.after(600)

        # 加载、转场动画等
        watchdog.check(tick, 60_000)
        return CONTINUE.after(500)
