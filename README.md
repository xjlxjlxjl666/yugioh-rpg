---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 6f1cd492ee60e1ee7cd9c395567b8227_ebaeef30036911f29b6352540072b1e8
    ReservedCode1: rgAG/ghGj+BFm2mr6azcrWeLENN32OXaTuFJzpJRnbAYP8PX+B/RUZ4WY+dUZu9yBbxv9IYRdFpxjqz68s+OdsEPA+OiblYqERHDQ3UPjRML2oXrNQ8uJOP0MwWqchcYYzFqOkppFqqZ0r5oyk5GMUg91yVJjqmaRI/rNpZFjKsVzZ0YgiWEjWJCn0U=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 6f1cd492ee60e1ee7cd9c395567b8227_ebaeef30036911f29b6352540072b1e8
    ReservedCode2: rgAG/ghGj+BFm2mr6azcrWeLENN32OXaTuFJzpJRnbAYP8PX+B/RUZ4WY+dUZu9yBbxv9IYRdFpxjqz68s+OdsEPA+OiblYqERHDQ3UPjRML2oXrNQ8uJOP0MwWqchcYYzFqOkppFqqZ0r5oyk5GMUg91yVJjqmaRI/rNpZFjKsVzZ0YgiWEjWJCn0U=
---

# 游戏王单机版 RPG（YGO RPG）

GBA 像素画风的《游戏王》单机 RPG：地图探索 + 卡牌对战。战斗系统参考 Master Duel 的指令结构，怪兽区 5 格（双方各 5 槽），界面保持绿宝石风格的像素表现。

卡牌详情按空格键整屏展开：左侧官方卡图按 210×280 原比例完整显示，右侧数值、种族属性与效果文本一目了然。

## 截图

| 地图探索 | 卡牌对战 |
| --- | --- |
| ![地图探索](docs/screenshots/world.png) | ![卡牌对战](docs/screenshots/duel.png) |

![菜单](docs/screenshots/menu.png)

## 下载

不想装 Python 的话，直接下载打包好的 Windows 版：

- [YGO_RPG.exe](https://github.com/xjlxjlxjl666/yugioh-rpg/releases/latest)（约 11 MB，Windows 10 x64，双击即玩）
- 全部版本见 [Releases](https://github.com/xjlxjlxjl666/yugioh-rpg/releases)

## 功能

- **卡池**：6300+ 张可通常召唤的怪兽（官方中文卡名 / 攻守 / 星级 / 种族 / 属性 / 官方描述）+ 17 张引擎已实现的魔法卡
- **卡牌图鉴**：按种族分类浏览全卡池，带像素形象与详情面板
- **卡店**：货架随胜场解锁更高星级，可刷新换货，价格按星级/攻防/效果强度动态计算
- **卡组规则**：上限 60 张，同名卡最多 3 张，起始卡组 39 张
- 地图探索：方向键 / WASD 移动，回车 / 空格对话确认，ESC 打开菜单（卡组 / 图鉴 / 更新卡池 / 存读档）
- 卡牌对战：召唤 / 盖放、发动魔法、变更表示、战斗阶段、结束回合 五项指令
- 规则细节：上级召唤祭品、里侧盖放、表示变更每回合一次、里侧被攻击时翻开、AI 会祭品召唤并按攻守选择
- 像素形象：全卡池按「种族骨架 + 属性配色」程序化生成 16×16 GBA 风像素图，无外部素材
- 存档：本地 save.json

## 卡牌数据来自哪里

数据源是 [百鸽 ygocdb.com](https://ygocdb.com/) 的公开 API：

| 接口 | 用途 |
| --- | --- |
| `/api/v0/cards.zip` | 一次性拉取全量卡牌资料（约 2.4 MB） |
| `/api/v0/card/:cardId` | 单张卡片详情（按需补齐） |
| `/api/v0/cards.zip.md5` | 数据版本校验 |

接入方式是「**仓库只存 ID，信息按需拉取，本地做缓存**」：

```
data/card_ids.json     仓库内，只保存可玩怪兽的卡片 ID（约 55 KB）
data/card_cache.json   本地缓存，ID -> 卡名/攻守/星级/种族/属性/描述（约 1.1 MB，不纳入版本管理）
```

运行时的取数顺序：

1. 读 `data/card_cache.json` 本地缓存 —— 有就直接用，完全离线可玩
2. 缓存缺失时调用 `/api/v0/cards.zip` 一次性补齐，写入本地缓存（实测约 3 秒）
3. 网络不可用则退回内置的 20 张经典怪兽，保证程序不崩

想手动刷新卡池：游戏内按 ESC → 「更新卡池」，或命令行执行：

```bash
python -c "import cards; print(cards.sync())"
```

怪兽筛选口径：只保留可通常召唤的怪兽，排除融合 / 仪式 / 同调 / XYZ / 灵摆 / 连接 / 特殊召唤怪兽，且攻守 0~5000、星级 1~12。

## 卡图

用的是官方真卡图，同样按需拉取 + 本地缓存：

```
https://cdn.233.momobako.com/ygopro/pics/{卡片ID}.jpg
```

- 下载后按 3:4 卡片比例统一缩成 210×280 PNG，存到 `cache/cardimg/{卡片ID}.png`（每张约 120 KB）
- 出牌、商店、图鉴都会自动预取当前要看的卡图，后台线程下载不卡界面
- 还没下完的卡先用程序化像素图顶着，下好了下次进界面就是真卡图
- 游戏内 ESC → 「卡图开关」可随时切回纯像素风

exe 版本预置了 91 张常用卡图（经典卡组 + 各星级代表），首次运行就有图，其余按需补齐。

## 运行环境

- Python 3.11
- pygame

```bash
pip install pygame
python main_new.py
```

## 文件说明

| 文件 | 说明 |
| --- | --- |
| main_new.py | 主程序入口：场景、菜单、卡店、图鉴、存档 |
| battle.py | 战斗系统：指令菜单、召唤/盖放、战斗结算、AI |
| cards.py | 卡牌数据模型 + 卡池缓存与 API 同步 |
| sprites.py | 像素图形绘制（代码绘制，无外部素材） |
| monster_art.py | 全卡池怪物像素形象程序化生成 |
| data/card_ids.json | 可玩怪兽的卡片 ID 列表 |
| data/card_cache.json | 卡牌信息本地缓存（运行时生成，不入库） |
| YGO_RPG.spec | PyInstaller 打包配置 |

## 打包成 exe

```bash
pip install pyinstaller
python -m PyInstaller YGO_RPG.spec --noconfirm --clean
```

产物为 `dist/YGO_RPG.exe`，双击即可运行。spec 会自动把 `data/card_ids.json` 与本地缓存一起打包，因此生成的 exe 离线也带全量卡池；若本地还没有缓存，先跑一次 `python -c "import cards; cards.sync()"` 再打包。

## 许可证

本项目采用 [MIT 许可证](LICENSE)，可自由使用、修改和分发，保留版权声明即可。

代码完全由 pygame 程序化绘制像素图形，未使用任何 Konami / 游戏王官方素材；卡牌名称、数值与描述来自百鸽公开 API 与官方数据库，《游戏王》相关名称与设定的权利归原作者及权利方所有。
*（内容由AI生成，仅供参考）*
