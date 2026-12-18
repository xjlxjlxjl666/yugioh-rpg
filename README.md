# 游戏王单机版 RPG（YGO RPG）

GBA 像素画风的《游戏王》单机 RPG：地图探索 + 卡牌对战。战斗系统参考 Master Duel 的指令结构，界面保持绿宝石风格的像素表现。

## 截图

| 地图探索 | 卡牌对战 |
| --- | --- |
| ![地图探索](docs/screenshots/world.png) | ![卡牌对战](docs/screenshots/duel.png) |

![菜单](docs/screenshots/menu.png)

## 下载

不想装 Python 的话，直接下载打包好的 Windows 版：

- [YGO_RPG.exe v1.0.0](https://github.com/xjlxjlxjl666/yugioh-rpg/releases/download/v1.0.0/YGO_RPG.exe)（约 25 MB，Windows 10 x64，双击即玩）
- 全部版本见 [Releases](https://github.com/xjlxjlxjl666/yugioh-rpg/releases)

## 功能

- 地图探索：方向键 / WASD 移动，回车 / 空格对话确认，ESC 打开菜单（卡组 / 存读档 / 离开）
- 卡牌对战：召唤 / 盖放、发动魔法、变更表示、战斗阶段、结束回合 五项指令
- 规则细节：上级召唤祭品、里侧盖放、表示变更每回合一次、里侧被攻击时翻开、AI 会祭品召唤并按攻守选择
- 存档：本地 save.json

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
| main_new.py | 主程序入口：场景、菜单、存档 |
| battle.py | 战斗系统：指令菜单、召唤/盖放、战斗结算、AI |
| cards.py | 卡牌数据模型 |
| sprites.py | 像素图形绘制（代码绘制，无外部素材） |
| YGO_RPG.spec | PyInstaller 打包配置 |

## 打包成 exe

```bash
pip install pyinstaller
python -m PyInstaller YGO_RPG.spec --noconfirm --clean
```

产物为 `dist/YGO_RPG.exe`，双击即可运行。

## 许可证

本项目采用 [MIT 许可证](LICENSE)，可自由使用、修改和分发，保留版权声明即可。

代码完全由 pygame 程序化绘制像素图形，未使用任何 Konami / 游戏王官方素材；《游戏王》相关名称与设定的权利归原作者及权利方所有。
