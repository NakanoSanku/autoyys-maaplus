"""个人突破：在结界突破界面依次进攻还没打"破"的结界，直到没有目标或突破券用完。"""

from __future__ import annotations

import logging
from datetime import timedelta

from maaplus import CONTINUE, DONE, YIELD, App, TaskResult, TaskStep, Tick

from ..battle import battle_step, watchdog
from ..config import RaidConfig
from ..ui import RAID_BROKEN, GameUI, Scene, raid_cell

logger = logging.getLogger(__name__)

NAME = "raid"
ATTACK_RETRIES = 3  # "进攻"点了这么多次仍没进战斗，视为突破券不足


def register(app: App[Scene], config: RaidConfig, *, priority: int = 5) -> None:
    @app.task(NAME, context=Scene.RAID, priority=priority, timeout=timedelta(hours=1))
    def raid(tick: Tick) -> TaskResult | TaskStep:
        state = tick.state
        failed: set[int] = state.setdefault("failed", set())

        battles_before = state.get("battles", 0)
        if step := battle_step(tick):
            if state.get("battles", 0) > battles_before:
                state["attack_clicks"] = 0
                state["fought"] = True
                logger.info("第 %d 场突破战斗开始（目标格 %s）", state["battles"], state.get("target"))
            return step

        # 进攻弹窗
        if attack := tick.match(GameUI.RAID_ATTACK):
            watchdog(tick, "unknown_since", 0, known=True)
            if state.get("attack_clicks", 0) >= ATTACK_RETRIES:
                logger.info("点击进攻后没有进入战斗，判断为突破券不足，结束")
                return DONE
            if tick.cooldown(GameUI.RAID_ATTACK, (2500, 4000)):
                attack.click()
                state["attack_clicks"] = state.get("attack_clicks", 0) + 1
            return CONTINUE.after(600)

        # 突破列表：一场战斗的安全边界
        if tick.match(GameUI.RAID_TITLE):
            watchdog(tick, "unknown_since", 0, known=True)
            broken = [bool(tick.match(locator)) for locator in RAID_BROKEN]

            # 打过一场回来目标格仍未"破"：打输了，本轮不再碰它
            target = state.get("target")
            if state.pop("fought", False) and target is not None and not broken[target]:
                failed.add(target)
                logger.info("目标格 %d 未攻破，跳过", target)

            battles = state.get("battles", 0)
            if config.max_battles and battles >= config.max_battles:
                logger.info("已完成 %d 场突破", battles)
                return DONE
            candidates = [index for index in range(9) if not broken[index] and index not in failed]
            if not candidates:
                logger.info("没有可进攻的结界了（已破 %d，失败 %d）", sum(broken), len(failed))
                return DONE
            if tick.preemption_pending:
                return YIELD

            if tick.cooldown("pick_cell", (1500, 3000)):
                state["target"] = candidates[0]
                state["attack_clicks"] = 0
                tick.click_area(raid_cell(candidates[0]))
            return CONTINUE.after(600)

        watchdog(tick, "unknown_since", 60_000, known=False)
        return CONTINUE.after(500)
