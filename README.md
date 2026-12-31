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

![YGO RPG 封面](docs/screenshots/cover.png)

GBA 像素画风的《游戏王》单机 RPG：地图探索 + 卡牌对战。战斗系统参考 Master Duel 的指令结构，怪兽区 5 格（双方各 5 槽），魔法 / 陷阱共用 3 格盖放（后场）区，界面保持绿宝石风格的像素表现。

卡牌详情按空格键整屏展开：左侧官方卡图按 210×280 原比例完整显示，右侧数值、种族属性与效果文本一目了然。怪兽、魔法、陷阱走同一套官方卡图流程。

## 截图

| 决斗之镇 | 湖畔与道路 |
| --- | --- |
| ![决斗之镇](docs/screenshots/world_town.png) | ![湖畔与道路](docs/screenshots/world_lake.png) |

| 卡牌对战 | 陷阱官方卡图 |
| --- | --- |
| ![卡牌对战](docs/screenshots/duel.png) | ![陷阱官方卡图](docs/screenshots/trap.png) |

| 主菜单 | 卡组编辑 |
| --- | --- |
| ![主菜单](docs/screenshots/menu.png) | ![卡组编辑](docs/screenshots/deck.png) |

| 卡牌图鉴 | 怪兽大图 |
| --- | --- |
| ![卡牌图鉴](docs/screenshots/codex.png) | ![怪兽大图](docs/screenshots/detail.png) |

### 主角「零一」

![主角零一](docs/screenshots/hero.png)

Q 版像素立绘：大头身小的圆脸、蓝眼睛，银白长发、白色短外套配红领结、黑过膝靴，背后一把红刃短刀。四向朝向，每个方向三帧走路，步态带 1px 上下起伏。

## 下载

不想装 Python 的话，直接下载打包好的 Windows 版：

- [YGO_RPG.exe](https://github.com/xjlxjlxjl666/yugioh-rpg/releases/latest)（Windows 10 x64，约 37 MB，双击即玩）
- 全部版本见 [Releases](https://github.com/xjlxjlxjl666/yugioh-rpg/releases)

## 功能

- **卡池**：6301 张可通常召唤的怪兽（官方中文卡名 / 攻守 / 星级 / 种族 / 属性 / 官方描述）+ 17 张引擎已实现的魔法卡 + 7 张陷阱卡（攻击无力化、炸裂装甲、神圣防护罩 -反射镜力-、魔法筒、和睦的使者、落穴、强欲之瓶）
- **官方卡图**：怪兽 / 魔法 / 陷阱统一走官方卡图源，本地优先、按需下载、失败回退程序化像素图
- **卡牌图鉴**：按种族分类浏览全卡池，带像素形象与详情面板（空格看大图）
- **卡店**：货架随胜场解锁更高星级，可刷新换货，价格按星级/攻防/效果强度动态计算；魔陷同样可买
- **卡组编辑**：可自由组卡，上限 60 张、同名卡最多 3 张，起始卡组 40 张
- **单实例运行**：程序用本机互斥体（`Local\YGO_RPG_SINGLE_INSTANCE_V1`）保证只跑一个窗口，重复双击不会再开出第二个，避免存档互相覆盖
- **多区域世界**：绿宝石式分区地图，9 个区域（决斗之镇、湖畔镇、森之镇、洞窟、山巅镇、关卡镇、冠军之路、冠军之厅等）用道路互通，城镇里能进入卡店、旅馆、道馆与民居，路口、水岸、建筑立面都有过渡与阴影
- **8 枚徽章**：8 个道馆分布在不同城镇，每位馆主是一场完整决斗，赢了拿到徽章、输了可以再来；徽章写进存档，ESC 菜单里有独立的徽章界面可看已获得 / 未获得，部分区域与冠军之路按徽章数量解锁
- **冠军之路**：集齐 8 枚徽章才能推开冠军之门，迷宫式区域内训练师强度逐级递增，尽头是冠军战，获胜给出通关结算
- 地图探索：方向键 / WASD 移动，回车 / 空格对话确认，ESC 打开菜单（卡组 / 卡组编辑 / 图鉴 / 徽章 / 更新卡池 / 存读档 / 卡图开关）
- 卡牌对战：召唤 / 盖放、发动魔法、变更表示、战斗阶段、结束回合、逃跑 六项指令
- 规则细节：上级召唤祭品、里侧盖放、表示变更每回合一次、里侧被攻击时翻开、**一只怪兽一回合只能攻击一次**、AI 会祭品召唤并按攻守选择
- 胜负判定：任一方 LP 归零当场结束决斗，魔法、陷阱、抽卡任一结算点都立即生效（如对手 LP 300 吃一发 500 伤害的魔法，直接判胜）；双方同时归零判平局，金币与胜场不动
- 陷阱：场上 3 格盖放区，盖放当回合不可发动，之后按触发条件结算（攻击宣言、直接攻击、召唤等）
- 像素形象：全卡池按「种族骨架 + 属性配色」程序化生成 16×16 GBA 风像素图，无外部素材
- 存档：本地 save.json

## 操作方式

### 地图

| 键位 | 作用 |
| --- | --- |
| 方向键 / WASD | 移动 |
| 回车 / 空格 | 对话、确认 |
| ESC | 打开主菜单（卡组 / 卡组编辑 / 图鉴 / 徽章 / 更新卡池 / 存读档 / 卡图开关） |

### 卡组编辑

| 键位 | 作用 |
| --- | --- |
| ↑↓ | 在当前栏内选择卡片 |
| ←→ | 切换栏目（卡仓 / 卡组） |
| 回车 | 加入 / 移除 |
| S | 保存卡组 |
| ESC | 返回 |

### 战斗

| 键位 | 作用 |
| --- | --- |
| ↑↓ / 方向键 | 移动光标 |
| 数字键 1-6 | 指令直选（召唤/盖放、发动魔法、变更表示、战斗阶段、结束回合、逃跑） |
| 回车 | 确认 |
| 0 / ESC | 取消、返回上一层 |
| 空格 | 查看卡片详情（整屏大图） |

- **盖放陷阱**：自己回合选「1.召唤/盖放」进入子菜单，陷阱卡放在 3 格盖放区（红色系卡背），当回合不能发动，之后可在对手回合按触发条件自动结算
- **逃跑**：自己回合指令菜单最后一条「6.逃跑」，蓝色系标注；回车后弹二次确认「1.继续决斗 / 2.确认逃跑」，默认停在「继续决斗」，选「确认逃跑」才退出。逃跑不算胜也不算负，胜场、金币、卡组、卡仓与存档一律不变，直接回到进战斗前的地图站位
- 逃跑只在**自己回合的主要阶段**可用：对手回合、战斗阶段、结束阶段、结算/演出中、卡片详情面板打开时都会提示「现在不能逃跑」

## 卡牌数据来自哪里

数据源是 [百鸽 ygocdb.com](https://ygocdb.com/) 的公开 API：

| 接口 | 用途 |
| --- | --- |
| `/api/v0/cards.zip` | 一次性拉取全量卡牌资料（约 2.4 MB） |
| `/api/v0/card/:cardId` | 单张卡片详情（按需补齐） |
| `/api/v0/cards.zip.md5` | 数据版本校验 |

接入方式是「**仓库只存 ID，信息按需拉取，本地做缓存**」：

```
data/card_ids.json     仓库内，只保存可玩怪兽的卡片 ID（6307 条原始 ID，约 55 KB）
data/card_cache.json   本地缓存，ID -> 卡名/攻守/星级/种族/属性/描述（约 1.1 MB，不纳入版本管理）
data/spelltrap.json    仓库内，魔法卡与陷阱卡的官方卡片 ID（24 条：17 魔法 + 7 陷阱）
data/art_missing.json  仓库内，官方卡图源确认 404 的卡片 ID（用于卡池判据）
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
- 怪兽、魔法、陷阱共用同一套流程：出牌、商店、图鉴都会自动预取当前要看的卡图，后台线程下载不卡界面
- 还没下完的卡先用程序化像素图顶着，下好了下次进界面就是真卡图
- 游戏内 ESC → 「卡图开关」可随时切回纯像素风

exe 版本内置了 205 张常用卡图条目（经典卡组 + 各星级代表 + 全部 24 张魔法/陷阱官方图），首次运行就有图，其余按需补齐。

### 卡池「有没有官方卡图」的判据

判据只有一条：上面那个官方卡图源上是否真的存在这张卡图。

- 全量探测结论落在 `data/art_missing.json`，只收录官方源明确返回 404 的卡片（当前 6 张：90726122、91660361、100200300、100275002、100275003、100276002）
- 卡池只剔除这 6 张，其余 6301 张全部保留，卡图在出牌/商店/图鉴时按需下载
- `cache/cardimg` 只是「已经下载过的图」，**不是**「有没有官方卡图」的依据——按缓存判定会把几千张没下载的卡误删
- 网络超时、连接异常、探测未完成一律算「未知」，卡片保留，绝不当成没图删掉
- 存档里被旧版本误删的标准卡，读取时按 `pool_v` / `POOL_REPAIR_V` 版本号一次性回填到卡仓（卡组被削到 30 张以下时才补到 40 张）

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
| main_new.py | 主程序入口：场景、菜单、卡店、图鉴、卡组编辑、存档、单实例锁 |
| battle.py | 战斗系统：六项指令、召唤/盖放、魔陷结算、战斗结算、逃跑、AI |
| cards.py | 卡牌数据模型 + 卡池缓存与 API 同步 |
| cardart.py | 官方卡图按需下载与本地缓存 |
| sprites.py | 像素图形绘制（代码绘制，无外部素材） |
| monster_art.py | 全卡池怪物像素形象程序化生成 |
| data/card_ids.json | 可玩怪兽的卡片 ID 列表（6307 条） |
| data/spelltrap.json | 魔法 / 陷阱卡片 ID（17 + 7） |
| data/art_missing.json | 官方卡图确认缺失的卡片 ID 判据 |
| data/card_cache.json | 卡牌信息本地缓存（运行时生成，不入库） |
| world.py | 多区域世界数据：区域地形、出入口与通向、NPC、8 个道馆与徽章、冠军之路 |
| gfx.py | 分层地图渲染：地表、地形过渡边、低频噪声、立体对象与建筑立面（全部程序化绘制） |
| tileset.py | 单格瓦片绘制，sprites.build_tiles 转发到这里的接口 |
| YGO_RPG.spec | PyInstaller 打包配置 |

## 打包成 exe

```bash
pip install pyinstaller
python -m PyInstaller YGO_RPG.spec --noconfirm --clean
```

产物为 `dist/YGO_RPG.exe`，双击即可运行。spec 会自动把 `data/card_ids.json`、`data/spelltrap.json`、`data/art_missing.json` 与已下载的卡图缓存一起打包，因此生成的 exe 离线也带全量卡池；若本地还没有缓存，先跑一次 `python -c "import cards; cards.sync()"` 再打包。

## 许可证

本项目采用 [MIT 许可证](LICENSE)，可自由使用、修改和分发，保留版权声明即可。

代码完全由 pygame 程序化绘制像素图形，未使用任何 Konami / 游戏王官方素材；卡牌名称、数值、描述与卡图来自百鸽公开 API 与官方数据库，《游戏王》相关名称与设定的权利归原作者及权利方所有。
*（内容由AI生成，仅供参考）*
