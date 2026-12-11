"""界面元素（MaaFramework 原生识别参数）与场景导航图。

所有模板均截自 1280x720 的模拟器画面，放在 resource/image/ 下。
换分辨率或游戏改版后，用 ``uv run python tools/dev.py`` 重新截图裁剪即可。
"""

from __future__ import annotations

from enum import Enum, auto

from maa.pipeline import JTemplateMatch
from maaplus import UI, GraphNavigator, Rect, Tick


def T(template: str, *, roi: Rect | None = None, threshold: float = 0.8) -> JTemplateMatch:
    """模板匹配；``roi`` 为 (x, y, w, h)，省略时全屏搜索。"""
    if roi is None:
        return JTemplateMatch(template=[template], threshold=[threshold])
    return JTemplateMatch(template=[template], roi=roi, threshold=[threshold])


# 固定坐标区域 (x, y, w, h)
YARD_EXPLORE_LANTERN: Rect = (655, 150, 40, 50)   # 庭院"探索"灯笼（会晃动，按区域点）
BLANK_AREA: Rect = (900, 520, 220, 90)            # 结算时点击的空白处
FOSTER_FIRST_CARD: Rect = (175, 520, 80, 110)     # 式神育成底部第一张式神卡

# 结界突破 3x3 格子
RAID_COLUMNS = (150, 481, 812)
RAID_ROWS = (145, 282, 418)
RAID_CELL_SIZE = (318, 120)


def raid_cell(index: int) -> Rect:
    row, column = divmod(index, 3)
    return (RAID_COLUMNS[column], RAID_ROWS[row], *RAID_CELL_SIZE)


def _raid_broken(index: int) -> JTemplateMatch:
    x, y, _, _ = raid_cell(index)
    return T("raid/broken.png", roi=(x + 225, y, 95, 100), threshold=0.7)


class GameUI(UI):
    # 通用
    BACK = T("common/back.png", roi=(0, 0, 110, 90))
    CONFIRM = T("common/confirm.png")

    # 庭院 / 探索地图
    YARD_GUILD = T("yard/guild_entry.png", roi=(0, 600, 1280, 120))
    MAP_RAID = T("map/raid_entry.png", roi=(0, 600, 1280, 120))
    # 要刷的章节标题（当前为第二十八章）。相邻章节只差一个字，阈值必须高
    MAP_CHAPTER = T("explore/chapter.png", roi=(1040, 220, 240, 340), threshold=0.95)

    # 探索
    CHAPTER_EXPLORE = T("explore/btn_explore.png", roi=(1040, 560, 200, 130))
    EXPLORE_SCENE = T("explore/in_scene.png", roi=(100, 630, 220, 80))
    EXPLORE_FIGHT = T("explore/fight.png", roi=(0, 120, 1280, 480), threshold=0.75)
    EXPLORE_EXIT_PROMPT = T("explore/exit_prompt.png")

    # 战斗
    BATTLE_READY = T("battle/ready.png", roi=(1080, 500, 200, 180))
    IN_BATTLE = T("battle/in_battle.png", roi=(60, 0, 100, 70))
    BATTLE_STATS = T("battle/result.png", roi=(30, 20, 100, 100))
    BATTLE_REWARD = T("battle/reward_open.png", threshold=0.7)

    # 结界突破
    RAID_TITLE = T("raid/title.png", roi=(500, 60, 300, 80))
    RAID_CLOSE = T("raid/close.png", roi=(1150, 80, 120, 110))
    RAID_ATTACK = T("raid/attack.png")

    # 阴阳寮 / 结界 / 式神育成 / 寄养
    GUILD_REALM = T("guild/realm_entry.png", roi=(980, 600, 200, 120))
    REALM_NURTURE = T("realm/nurture_entry.png", roi=(500, 230, 240, 220))
    NURTURE_TITLE = T("nurture/title.png", roi=(40, 10, 240, 80))
    NURTURE_BACK = T("nurture/back.png", roi=(0, 0, 100, 100))
    FOSTER_ADD = T("nurture/foster_add.png", roi=(1100, 30, 180, 130))
    FOSTER_LIST = T("foster/list_title.png")
    FOSTER_ENTER = T("foster/enter_realm.png")
    FOSTER_SLOT = T("foster/slot_empty.png", roi=(930, 30, 350, 130))
    FOSTER_PROMPT = T("foster/confirm_prompt.png")
    FOSTER_OK = T("foster/confirm_ok.png")


# 每个格子右上角的"破"印章；locator 不可哈希，用 tuple 按下标取
RAID_BROKEN = tuple(_raid_broken(index) for index in range(9))


class Scene(Enum):
    YARD = auto()          # 庭院
    MAP = auto()           # 探索地图
    CHAPTER = auto()       # 章节详情页（有"探索"按钮）
    EXPLORE_EXIT = auto()  # 探索场景内的"确认退出探索吗"
    EXPLORE = auto()       # 探索场景内
    RAID = auto()          # 结界突破
    GUILD = auto()         # 阴阳寮
    REALM = auto()         # 结界（自己或好友的）
    NURTURE = auto()       # 式神育成


def _click_explore_lantern(tick: Tick) -> None:
    tick.click_area(YARD_EXPLORE_LANTERN)


def build_navigator() -> GraphNavigator[Scene]:
    """声明"怎么认出每个场景"和"相邻场景怎么跳"，路径由框架 BFS 计算。

    注册顺序即识别顺序：弹窗类场景（EXPLORE_EXIT）要排在它盖住的场景之前。
    """
    ui = GameUI
    return (
        GraphNavigator(action_cooldown=1800)
        .scene(Scene.EXPLORE_EXIT, ui.EXPLORE_EXIT_PROMPT)
        .scene(Scene.NURTURE, ui.NURTURE_TITLE)
        .scene(Scene.RAID, ui.RAID_TITLE)
        .scene(Scene.CHAPTER, ui.CHAPTER_EXPLORE)
        .scene(Scene.EXPLORE, ui.EXPLORE_SCENE)
        .scene(Scene.REALM, ui.REALM_NURTURE)
        .scene(Scene.GUILD, ui.GUILD_REALM)
        .scene(Scene.MAP, ui.MAP_RAID)
        .scene(Scene.YARD, ui.YARD_GUILD)
        # 庭院 <-> 探索地图
        .link(Scene.YARD, Scene.MAP, _click_explore_lantern)
        .link(Scene.MAP, Scene.YARD, ui.BACK)
        # 探索地图 <-> 章节 <-> 探索场景
        .link(Scene.MAP, Scene.CHAPTER, ui.MAP_CHAPTER)
        .link(Scene.CHAPTER, Scene.MAP, ui.BACK)
        .link(Scene.EXPLORE, Scene.EXPLORE_EXIT, ui.BACK)
        .link(Scene.EXPLORE_EXIT, Scene.CHAPTER, ui.CONFIRM)
        # 探索地图 <-> 结界突破
        .link(Scene.MAP, Scene.RAID, ui.MAP_RAID)
        .link(Scene.RAID, Scene.MAP, ui.RAID_CLOSE)
        # 庭院 <-> 阴阳寮 <-> 结界 <-> 式神育成
        .link(Scene.YARD, Scene.GUILD, ui.YARD_GUILD)
        .link(Scene.GUILD, Scene.YARD, ui.BACK)
        .link(Scene.GUILD, Scene.REALM, ui.GUILD_REALM)
        .link(Scene.REALM, Scene.GUILD, ui.BACK)
        .link(Scene.REALM, Scene.NURTURE, ui.REALM_NURTURE)
        .link(Scene.NURTURE, Scene.REALM, ui.NURTURE_BACK)
    )
