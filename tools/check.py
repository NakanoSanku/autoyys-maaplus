"""开发辅助：对当前实机画面（或 shots/ 下的截图）跑一遍所有 UI 元素，打印命中情况与识别到的场景。

uv run python tools/check.py            # 实机当前画面
uv run python tools/check.py 01_map     # shots/01_map.png
"""
import sys

import numpy as np
from maa.tasker import Tasker
from maaplus import Runtime, Tick
from PIL import Image

from autoyys.config import ROOT, load_config
from autoyys.device import connect, init_toolkit, load_resource
from autoyys.ui import RAID_BROKEN, GameUI, build_navigator

init_toolkit()
controller = connect(load_config().device)
resource = load_resource()
tasker = Tasker()
tasker.bind(resource, controller)
runtime = Runtime(tasker=tasker, controller=controller, resource=resource)
navigator = build_navigator()

for name in sys.argv[1:] or [None]:
    if name is None:
        image = runtime.screenshot()
    else:
        image = np.ascontiguousarray(np.asarray(Image.open(ROOT / "shots" / f"{name}.png").convert("RGB"))[:, :, ::-1])
    tick = Tick(runtime=runtime, image=image)
    hits = []
    for key, locator in GameUI.locators().items():
        if result := tick.match(locator):
            hits.append(f"{key}{result.box}@{result.score:.2f}")
    broken = [index for index, locator in enumerate(RAID_BROKEN) if tick.match(locator)]
    print(f"[{name or 'live'}] scene={navigator.detect(tick)} raid_broken={broken}")
    for hit in hits:
        print("   ", hit)
