# ACH3H ARCADE · 个人游戏试玩大厅

纯静态（HTML / CSS / 原生 JS）、数据驱动的游戏试玩大厅，桌面与手机浏览器自适应。

- 线上（自建）：http://43.108.10.135/ — 游戏走同域 `/mecha/`、`/gta/`、`/racing/`
- 线上（GitHub Pages）：https://ach3h.github.io/game-portal/ — 游戏走各自的 `https://ach3h.github.io/<repo>/`

## 目录

```
index.html        页面骨架（卡片网格 / 详情弹窗 / 灯箱）
css/style.css     深色街机陈列馆风格，响应式
js/app.js         读取 games.json → 渲染；入口解析；详情 / 灯箱 / 键盘 / 滑动
games.json        ★ 全部游戏数据（标题、版本、简介、标签、操作、截图、入口）
images/<id>/      实机截图（WebP，大图 ≤1600px + .thumb.webp 缩略图）
previews/         线上验证截图（tools/verify.py 生成）
tools/verify.py   Playwright + 系统 Chrome 无头验证（桌面 1440×900 / 手机 390×844）
tools/capture_racing.py  从线上 /racing/ 截取赛车实机画面
```

## 新增一款游戏

1. 截图转 WebP 放到 `images/<id>/`（大图 + `.thumb.webp`）。
2. 在 `games.json` 的 `games` 数组追加一条（参照现有字段：`path` 同域入口、`fallback` GitHub Pages 入口、
   `requiresSecureContext` 是否必须 HTTPS）。
3. 部署：只同步 `index.html css js images games.json` 到服务器 `/var/www/games/`。

## 入口规则（js/app.js `resolveEntry`）

| 访问方式 | 普通游戏 | `requiresSecureContext: true`（粉红警笛 / Godot 4 Web） |
|---|---|---|
| `*.github.io`（GitHub Pages）或 `file://` | `fallback`（ach3h.github.io/…） | `fallback` |
| 自建服务器 + `window.isSecureContext`（HTTPS） | 同域 `path` | 同域 `/gta/` |
| 自建服务器 + HTTP（非安全上下文） | 同域 `path` | 自动改为 HTTPS 备用入口，按钮旁显示醒目提示，并保留「仍然打开 /gta/」 |

## 部署到阿里云

```bash
tar czf - index.html games.json .nojekyll css js images | ssh -i ~/.ssh/aliyun_deploy_ed25519 admin@43.108.10.135 "tar xzf - -C /var/www/games --no-same-owner"
```
（服务器未装 rsync）tar 只覆盖这几个路径，不删除任何文件，不触碰 `/var/www/games/{mecha,gta,racing}/`。
