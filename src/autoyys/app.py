"""装配 MaaPlus App：导航图、拟人化交互、失败取证、任务注册与调度。"""

from __future__ import annotations

import logging
from datetime import timedelta

from maaplus import App, Debug, EventKind, InteractionConfig, SchedulerEvent

from .config import ROOT, Config
from .device import build
from .tasks import explore, foster, raid
from .ui import Scene, build_navigator

logger = logging.getLogger(__name__)

TASK_NAMES = (foster.NAME, raid.NAME, explore.NAME)


def _log_event(event: SchedulerEvent) -> None:
    if event.kind is EventKind.TASK_FAILED:
        logger.error("任务失败 %s: %r", event.task_name, event.error)
    elif event.kind is EventKind.TASK_PREEMPTED:
        logger.info("任务 %s 被 %s 抢占", event.task_name, event.by_task)
    elif event.kind in (EventKind.TASK_STARTED, EventKind.TASK_RESUMED, EventKind.TASK_COMPLETED):
        logger.info("%s %s", event.kind.name, event.task_name)


def build_app(config: Config) -> App[Scene]:
    maa = build(config.device)
    app: App[Scene] = App.from_maa(
        tasker=maa.tasker,
        controller=maa.controller,
        resource=maa.resource,
        navigator=build_navigator(),
        interaction=InteractionConfig.human(),
        debug=Debug(ROOT / config.run.debug_dir, save="on_failure", buffer=40),
        on_event=_log_event,
    )
    # 优先级：寄养 > 个人突破 > 探索。高优任务只会在低优任务返回 YIELD 的安全边界插入。
    foster.register(app, config.foster, priority=10)
    raid.register(app, config.raid, priority=5)
    explore.register(app, config.explore, priority=1)
    return app


def schedule(app: App[Scene], config: Config, names: tuple[str, ...]) -> None:
    unknown = [name for name in names if name not in app.tasks]
    if unknown:
        raise ValueError(f"未知任务: {', '.join(unknown)}（可选: {', '.join(TASK_NAMES)}）")
    for name in names:
        handle = app.tasks[name].submit()
        if name == foster.NAME and config.foster.every_hours > 0:
            # 有周期任务时调度器会一直运行，直到 Ctrl+C
            handle.every(timedelta(hours=config.foster.every_hours))
