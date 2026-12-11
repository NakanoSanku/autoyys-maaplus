# autoyys

基于 [MaaPlus](https://github.com/NakanoSanku/MaaPlus)（MaaFramework 的 code-first 增强层）的阴阳师脚本基础 demo，包含三个任务：

| 任务 | 名称 | 目标场景 | 优先级 | 行为 |
| :--- | :--- | :--- | :--- | :--- |
| 寄养 | `foster` | 式神育成 | 10 | "我的寄养"为空时，进入好友列表首位的结界，寄养底部第一只式神 |
| 个人突破 | `raid` | 结界突破 | 5 | 依次进攻没有"破"印章的结界，直到没有目标、达到场数上限或突破券用完 |
| 探索 | `explore` | 章节页 | 1 | 点"探索"进场景，见怪就打，没怪向前滑，滑到头退出算一轮 |

## 运行

环境：Windows + 模拟器（**1280x720**），游戏停在庭院、探索地图、阴阳寮等任意已登记的场景即可，脚本会自己导航。

```powershell
uv sync
```

```powershell
uv run autoyys --once
```

```powershell
uv run autoyys explore raid
```

- 不带任务名时运行 `config.toml` 里 `run.tasks` 列出的任务，执行顺序由优先级决定。
- 寄养默认每 6 小时复查一次（`foster.every_hours`），所以进程会常驻，`Ctrl+C` 结束；加 `--once` 则跑完即退出。
- 设备、轮数、场数等都在 [config.toml](config.toml) 里改。

## 结构

```text
src/autoyys/
  __init__.py     命令行入口
  app.py          装配 App：导航图、拟人化点击、失败取证、任务注册与调度
  device.py       MaaFramework 控制器 / 资源装配（MaaPlus 不封装这部分）
  config.py       读取 config.toml
  ui.py           界面元素（JTemplateMatch）+ 场景图 GraphNavigator
  battle.py       各玩法共用的战斗 / 结算单帧处理
  tasks/          explore.py / raid.py / foster.py
resource/image/   模板图，全部截自 1280x720 实机画面
tools/            dev.py 截图·点击·裁模板；check.py 检查当前画面命中了哪些元素
```

每个任务都是 MaaPlus 的 `handler(tick)`：只看当前这一帧做一步决策，返回 `CONTINUE` / `YIELD` / `DONE`。
战斗和弹窗期间返回 `CONTINUE`，只在章节页、突破列表这类安全边界检查 `tick.preemption_pending` 后 `YIELD`，所以寄养到期时会在探索的两轮之间插进去。

## 适配自己的环境

模板与坐标是按一台设备截的。分辨率不同、游戏改版、想换章节时：

```powershell
uv run python tools/check.py
```

会打印当前画面识别到的场景和命中的元素。缺哪个就重新截图裁剪（坐标为 `x y w h`）：

```powershell
uv run python tools/dev.py shot map
```

```powershell
uv run python tools/dev.py crop map 1070 458 100 26 explore/chapter.png
```

换探索章节只需要替换 `resource/image/explore/chapter.png`（探索地图右侧列表里的章节标题）。

## 已知限制

- 只用了模板匹配，没有接 OCR，所以不读突破券 / 体力数字：突破券不足靠"点了进攻却没进战斗"判断，体力不足没有处理。
- 探索的首领没有单独的模板，是否打到首领取决于它的图标能否被小怪模板命中；首领掉落的宝箱 / 纸人没有拾取。
- 战斗失败的结算画面没有采集到，突破打输时可能卡住直到看门狗超时（失败现场会落盘到 `debug_out/`）。
- 没有注册全局 Guard（断线、悬赏邀请等弹窗），需要时用 `@app.guard(...)` 加在 `app.py`。
- 寄养固定取好友列表首位和第一只式神，不比较结界卡。
