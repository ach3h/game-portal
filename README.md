# ACH3H ARCADE · 个人游戏试玩大厅

纯静态（HTML / CSS / 原生 JS）、数据驱动的游戏试玩大厅，桌面与手机浏览器自适应。

- 线上（主站 / 自建）：https://achlab.top/ （亦支持 https://www.achlab.top/）— 游戏走同域 `/mecha/`、`/gta/`、`/racing/`、`/magic/`、`/autorace/`、`/sky-dash/`、`/monsters/`（废土锈蚀机械怪物角色预览，14 批 · 139 只 c000–c138，仓库 ach3h/monster-viewer，单独部署）、`/monsters/battle/`（废土怪物 · 宏大战场演示，同属 ach3h/monster-viewer）
- 线上（GitHub Pages）：https://ach3h.github.io/game-portal/ — 游戏默认走各自的 `https://ach3h.github.io/<repo>/`（没有 Pages 的游戏如圈速狂飙直接走主站），详情里提供主站 `https://achlab.top/...` 入口

## 目录

```
index.html        页面骨架（卡片网格 / 详情弹窗 / 灯箱）
css/style.css     深色街机陈列馆风格，响应式
js/app.js         读取 games.json → 渲染；入口解析；详情 / 灯箱 / 键盘 / 滑动
games.json        ★ 全部游戏数据（标题、版本、简介、标签、操作、截图、入口）
images/<id>/      实机截图（WebP，大图 ≤1600px + .thumb.webp 缩略图；竖屏游戏为 780×1688 + 390×844 无损）
previews/         线上验证截图（tools/verify.py 生成）
tools/verify.py   Playwright + 系统 Chrome 无头验证（桌面 1440×900 / 手机 390×844）；`--tmp-shots --shot-dir DIR --shot-tag TAG` 存预览图
tools/capture_racing.py  从线上 /racing/ 截取赛车实机画面
tools/snap_games.sh      部署前后核对服务器上 7 个受保护目录（6 个游戏 + /monsters/）没被改动
```

## 新增一款游戏

1. 截图转 WebP 放到 `images/<id>/`（大图 + `.thumb.webp`）。
2. 在 `games.json` 的 `games` 数组追加一条（参照现有字段：`path` 同域入口、`fallback` GitHub Pages 入口
   （该游戏没有 GitHub Pages 时填 `null`，GitHub Pages 大厅会改走主站 `https://achlab.top<path>`）、
   `requiresSecureContext` 是否必须 HTTPS、`orientation: "portrait"` 竖屏游戏）。
   - 英文名未定时加 `titleEnTentative: true`（如圈速狂飙的占位名 Lap Rush）：页面上不显示英文名，只留在数据里。
   - 竖屏游戏配横版 Logo / 主视觉封面时加 `coverOrientation: "landscape"`（可选 `coverThumb`）：卡片封面按 16:9 完整显示
     （整行卡用同图模糊垫底，不裁切），详情里在标题上方显示封面；截图、缩略图、灯箱仍按竖屏处理。
3. 布局自动适配：卡片 2 列；总数为奇数时最后一张卡横跨整行（左封面 + 右信息），偶数时两两成对。
   可选 `accent2` 第二主题色（版本角标 / Logo 光晕），如天空冲刺的红色战机 + 天蓝。
   竖屏游戏的封面为「模糊背景 + 一排不裁切的手机截图」（普通卡 3 张、整行卡 4 张），缩略图 / 详情 / 灯箱也按竖屏比例显示。
4. 部署：只同步 `index.html css js images games.json` 到服务器 `/var/www/games/`。

## 入口规则（js/app.js `resolveEntry`）

| 访问方式 | 普通游戏 | `requiresSecureContext: true`（粉红警笛 / Godot 4 Web） |
|---|---|---|
| `*.github.io`（GitHub Pages）或 `file://` | `fallback`（ach3h.github.io/…）；`fallback: null` 时走主站 `https://achlab.top<path>` | `fallback` |
| 自建服务器 + `window.isSecureContext`（HTTPS） | 同域 `path` | 同域 `/gta/` |
| 自建服务器 + HTTP（非安全上下文） | 同域 `path` | 自动改为 `https://achlab.top/gta/`，按钮旁提示改用 https://achlab.top/ 访问，并保留 GitHub Pages 备用与「仍然打开 /gta/」 |

## 部署到阿里云

```bash
tar czf - index.html games.json .nojekyll css js images | ssh -i ~/.ssh/aliyun_deploy_ed25519 admin@43.108.10.135 "tar xzf - -C /var/www/games --no-same-owner"
```
（服务器未装 rsync）tar 只覆盖这几个路径，不删除任何文件，不触碰 `/var/www/games/{mecha,gta,racing,magic,autorace,sky-dash,monsters}/`（以及 Sky Dash 的 `/api/skydash/` 接口）。
部署前后各跑一次 `tools/snap_games.sh` 给这 7 个目录（6 个游戏 + 角色预览 /monsters/，后者由 ach3h/monster-viewer 单独部署）做快照（文件数 / 字节数 / 清单 md5），两次输出必须完全一致：

```bash
ssh -i ~/.ssh/aliyun_deploy_ed25519 admin@43.108.10.135 'bash -s' < tools/snap_games.sh
```
SSH 主机仍用运维 IP `admin@43.108.10.135`；对外网页链接一律使用 `https://achlab.top/`。
