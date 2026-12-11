"""基于 MaaPlus 的阴阳师脚本 demo：探索、个人突破、寄养。"""

from __future__ import annotations

import argparse
import logging
from dataclasses import replace
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(prog="autoyys", description=__doc__)
    parser.add_argument("tasks", nargs="*", help="要运行的任务：explore / raid / foster；省略则用 config.toml 的 run.tasks")
    parser.add_argument("--config", type=Path, default=None, help="配置文件路径（默认项目根目录的 config.toml）")
    parser.add_argument("--once", action="store_true", help="寄养只执行一次，不做周期调度（任务跑完即退出）")
    parser.add_argument("-v", "--verbose", action="store_true", help="输出 DEBUG 日志")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-5s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    # 延迟导入：--help 不需要加载 MaaFramework
    from .app import build_app, schedule
    from .config import load_config

    config = load_config(args.config)
    if args.once:
        config = replace(config, foster=replace(config.foster, every_hours=0))
    names = tuple(args.tasks) or config.run.tasks

    with build_app(config) as app:
        schedule(app, config, names)
        try:
            app.run(interval=config.run.interval)
        except KeyboardInterrupt:
            logging.getLogger(__name__).info("收到 Ctrl+C，停止")
        for failure in app.failures:
            logging.getLogger(__name__).error(
                "任务 %s 失败（尝试 %d 次）: %r", failure.task_name, failure.attempts, failure.error,
            )
        if app.failures:
            raise SystemExit(1)
