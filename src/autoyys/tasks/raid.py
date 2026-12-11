"""个人突破：在结界突破界面依次进攻还没打"破"的结界，直到没有目标或突破券用完。"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import timedelta

from maaplus import CONTINUE, DONE, YIELD, App, TaskResult, TaskStep, Tick

from ..battle import BattleState, battle_step
from ..config import RaidConfig
from ..state import TickState, Watchdog
from ..ui import RAID_BROKEN, GameUI, Scene, raid_cell

logger = logging.getLogger(__name__)

NAME = "raid"
ATTACK_RETRIES = 3  # "进攻"点了这么多次仍没进战斗，视为突破券不足


@dataclass(slots=True)
class RaidState(TickState):
    target: int | None = None                      # 当前进攻的格子下标（0-8）
    attack_clicks: int = 0                         # 对当前目标点"进攻"的次数
    fought: bool = False                           # 刚打完一场，回到列表后要核对结果
    failed: set[int] = field(default_factory=set)  # 打输过的格子，本次执行不再碰


def register(app: App[Scene], config: RaidConfig, *, priority: int = 5) -> None:
    @app.task(NAME, context=Scene.RAID, priority=priority, timeout=timedelta(hours=1))
    def raid(tick: Tick) -> TaskResult | TaskStep:
        state = RaidState.of(tick)
        battle = BattleState.of(tick)
        watchdog = Watchdog.of(tick)

        battles_before = battle.battles
        if step := battle_step(tick):
            if battle.battles > battles_before:
                state.attack_clicks = 0
                state.fought = True
                logger.info("第 %d 场突破战斗开始（目标格 %s）", battle.battles, state.target)
            return step

        # 进攻弹窗
        if attack := tick.match(GameUI.RAID_ATTACK):
            watchdog.feed()
            if state.attack_clicks >= ATTACK_RETRIES:
                logger.info("点击进攻后没有进入战斗，判断为突破券不足，结束")
                return DONE
            if tick.cooldown(GameUI.RAID_ATTACK, (2500, 4000)):
                attack.click()
                state.attack_clicks += 1
            return CONTINUE.after(600)

        # 突破列表：一场战斗的安全边界
        if tick.match(GameUI.RAID_TITLE):
            watchdog.feed()
            broken = [bool(tick.match(locator)) for locator in RAID_BROKEN]

            # 打过一场回来目标格仍未"破"：打输了，本轮不再碰它
            if state.fought:
                state.fought = False
                if state.target is not None and not broken[state.target]:
                    state.failed.add(state.target)
                    logger.info("目标格 %d 未攻破，跳过", state.target)

            if config.max_battles and battle.battles >= config.max_battles:
                logger.info("已完成 %d 场突破", battle.battles)
                return DONE
            candidates = [index for index in range(9) if not broken[index] and index not in state.failed]
            if not candidates:
                logger.info("没有可进攻的结界了（已破 %d，失败 %d）", sum(broken), len(state.failed))
                return DONE
            if tick.preemption_pending:
                return YIELD

            if tick.cooldown("pick_cell", (1500, 3000)):
                state.target = candidates[0]
                state.attack_clicks = 0
                tick.click_area(raid_cell(candidates[0]))
            return CONTINUE.after(600)

        watchdog.check(tick, 60_000)
        return CONTINUE.after(500)
