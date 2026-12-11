"""开发辅助：实机点击 / 滑动 / 截图 / 裁模板。

uv run python tools/dev.py shot <name>
uv run python tools/dev.py click <x> <y> [截图名]
uv run python tools/dev.py swipe <x1> <y1> <x2> <y2> [截图名]
uv run python tools/dev.py crop <截图名> <x> <y> <w> <h> <模板相对路径>
"""
import sys
import time
from pathlib import Path

from PIL import Image

from autoyys.config import IMAGE_DIR, ROOT, load_config
from autoyys.device import connect, init_toolkit

SHOTS = ROOT / "shots"


def shot(controller, name: str) -> None:
    image = controller.post_screencap().wait().get()
    SHOTS.mkdir(exist_ok=True)
    Image.fromarray(image[:, :, ::-1]).save(SHOTS / f"{name}.png")
    print("saved", SHOTS / f"{name}.png")


def main() -> None:
    command, *args = sys.argv[1:]
    if command == "crop":
        name, x, y, w, h, target = args
        x, y, w, h = map(int, (x, y, w, h))
        out = IMAGE_DIR / target
        out.parent.mkdir(parents=True, exist_ok=True)
        Image.open(SHOTS / f"{name}.png").crop((x, y, x + w, y + h)).save(out)
        print("template", out)
        return
    init_toolkit()
    controller = connect(load_config().device)
    if command == "click":
        controller.post_touch_down(int(args[0]), int(args[1])).wait()
        time.sleep(0.08)
        controller.post_touch_up().wait()
        args = args[2:]
        time.sleep(float(2.0))
    elif command == "swipe":
        x1, y1, x2, y2 = map(int, args[:4])
        controller.post_swipe(x1, y1, x2, y2, 500).wait()
        args = args[4:]
        time.sleep(1.5)
    if args:
        shot(controller, args[0])


if __name__ == "__main__":
    main()
