<p align="center">
  <img src="assets/axon-mark.svg" width="72" alt="Axon" />
</p>

# axon-shell

给 [Axon](https://github.com/AxonGUI/Axon) 应用补上**网页做不了的那一层**：无边框窗口、可拖动的区域、窗口按钮的原生行为、窗口状态事件、原生菜单桥。

这个包**不含任何界面**——没有标题栏、没有菜单条、没有按钮样式、没有主题、没有一行 CSS。标题栏长什么样、菜单怎么排、按钮用什么图标，全是你自己在页面里写的；它只负责让这些东西真的能拖动、能最小化、能关掉。

<sub>简体中文 · [English](README.en.md)</sub>

---

## 为什么需要它

浏览器里做不出下面三件事，这三件也只有宿主进程能做到：

1. **无边框窗口**：去掉系统标题栏（`FramelessWindowHint`），整块界面归你；
2. **拖动与缩放仍然有效**：Windows 上必须接管 `WM_NCHITTEST` 返回 `HTCAPTION`，系统才会给你真实的拖动、双击最大化、拖到边缘贴靠、四边缩放；Linux/macOS 上则退化成 `startSystemMove()` 与指针增量；
3. **控制窗口**：最小化 / 最大化 / 还原 / 关闭 / 置顶 / 改尺寸，以及「窗口状态变了」的事件。

其余全部是前端的事。所以这个包很小，也故意很小：你随时可以不用它，自己写 `Axon.Window` 的调用。

<p align="center"><img src="assets/screenshot.png" alt="示例：只有一条可拖动的顶栏和三个窗口按钮" width="760"></p>

## 安装

```bash
pip install axon-shell      # 会一并装上 axon-gui[qt]>=7.2.0 与 PySide6
```

版本：`axon-shell` 0.6.3、`axon-gui` 7.2.0。Python 3.12 / 3.13 / 3.14 / 3.15 都在 CI 里跑无头自检（声明支持 `>=3.12,<3.16`）。装完 `python -c "import axon, axon_shell"` 不报错就对了。

## 三十秒接上

**Python 侧**——只换窗口类：

```python
import sys
from PySide6.QtWidgets import QApplication
from axon import AxonController
from axon.hosts.pyside6 import AxonMagicGUI
from axon_shell import AxonShellWindow

WEB = "MainView"

@AxonController(WEB, id="App")
class App:
    def hello(self, name: str) -> str:
        return f"你好，{name}"

def main() -> int:
    app = QApplication(sys.argv[:1])
    AxonMagicGUI()                     # AxonShellWindow 内部要用
    window = AxonShellWindow(WEB, "http://127.0.0.1:8000/", title="我的应用")
    window.show()
    return app.exec()

raise SystemExit(main())
```

**页面侧**——写自己的标题栏，标两个属性就活了：

```html
<script src="/axon.umd.cjs"></script>          <!-- axon-gui 的 UMD 产物 -->
<script src="/axon-shell/shell.js"></script>   <!-- 这个包唯一的 JS 文件 -->

<header data-axon-drag>                        <!-- 这块区域可以拖动窗口 -->
  <span>我的应用</span>
  <button data-axon-window="min">–</button>    <!-- 三个按钮的行为自动接上 -->
  <button data-axon-window="max">□</button>
  <button data-axon-window="close">×</button>
</header>

<script>
  (async () => {
    await window.axon.AxonInit();
    window.AxonShell.init();                   // 接上拖拽区、按钮、状态事件
    window.AxonShell.window.onState(s => console.log(s.frame));
  })();
</script>
```

`shell.js` 从包里取，静态服务挂到 `/axon-shell/` 即可：

```python
from axon_shell import assets_dir
print(assets_dir())   # .../axon_shell/assets
```

> `data-axon-drag` 里面的按钮、输入框、链接会自动被排除在拖动区之外；
> 不想被自动排除的，加 `data-axon-no-drag` 也可以反过来用。

## 它提供什么

### Python

| 名字 | 说明 |
| --- | --- |
| `ShellWindow(host, web_name, url, title=…, size=…, min_size=…, options=…)` | 宿主无关的窗口壳：只依赖 `AxonHost` 的壳原语（`window_control` / `window_state` / `screens` / 宿主事件），注册 `Axon.Window`。Qt 宿主（`Pyside6Host`）与 pywebview 宿主的壳原语齐全（pywebview 未声明 `window.drag` / `window.menu` / `tray`，在 caps 里如实声明） |
| `AxonShellWindow(web_name, url, title=…, size=…, min_size=…, options=…)` | Qt 兼容入口（`host` 只能是 PySide6 宿主）：`AxonGUI` 子类，去系统边框、设图标、初始尺寸不超出屏幕，注册 `Axon.Window` |
| `WindowController` | `Axon.Window` 的实现类；0.5 起 `WindowBridge` 不再公开导出（导入旧名会给迁移提示） |
| `Axon.Window`（控制器） | 见下面「窗口操作清单」 |
| 事件 `window:closerequest` | 页面注册了关闭守卫（`onCloseRequest`）时，用户点关闭会先发这个 |
| 事件 `window:state` | 最大化 / 全屏 / 位置尺寸变化（60ms 合并后推一次） |
| 事件 `window:menu` | 原生菜单被选中：`{requestId, id}` |
| `assets_dir()` | `assets` 目录，里面只有 `shell.js`、图标 |

`Axon.Window` 是从 `axon-gui` 的通道调进去的，所以页面里也能直接写
`await Axon.Window.resizeTo(1200, 800)`，不必经过这个 JS 文件。

### 前端（`window.AxonShell`）

| 名字 | 说明 |
| --- | --- |
| `init(opts?)` | 幂等安装：`data-axon-window` 点击、`[data-axon-drag]` 上报、状态/菜单事件订阅 |
| `drag.refresh()` / `drag.regions()` | 重新计算拖动区（布局变了要调）；返回 `[{left,top,width,height}, …]` |
| `window.state()` | `{platform, frame, maximized, fullScreen, visible, focused, alwaysOnTop, resizable}` |
| `window.minimize/maximize/restore/toggleMaximize/toggleFullScreen/close()` | 窗口按钮 |
| `window.show/hide/activate/isVisible/flash()` | 显隐与提醒 |
| `window.setTitle/setAlwaysOnTop/setOpacity/refresh()` | 标题、置顶、透明度 |
| `window.setMinimumSize/setMaximumSize/setResizable` | 尺寸约束 |
| `window.moveTo/moveBy/resizeTo/setBounds/center` | 位置与尺寸 |
| `window.screens()/currentScreen()` | 多显示器信息（含工作区与缩放） |
| `window.systemMenu(x?, y?)` | 原生窗口菜单（Windows；其它平台返回 false） |
| `window.setSkipTaskbar(bool)` | 不占任务栏 / Alt-Tab |
| `window.onCloseRequest(cb)` → `confirmClose()` | 关闭前拦截（未保存提示）；返回的函数退订会解除守卫 |
| `window.onState(cb)` | 订阅窗口状态 |
| `menu.native(spec)` / `menu.onSelect(cb)` | 让 Qt 弹原生菜单；`spec` 是 `{id?, title?, items:[…]}`，每项 `{id,label,shortcut?,kind?:separator/check/radio,checked?,disabled?,items?}` |
| `enableFallback()` | 非 win32/darwin 上补拖动与 8 向缩放（`init()` 会自动开） |

`init()` 之后 `<html>` 上会有 `data-axon-platform="win32|linux|darwin"` 与
`data-axon-maximized="true|false"`，你在 CSS 里可以据此调布局（比如去掉圆角）。

## 窗口操作清单

| 类别 | 方法 | Windows | Linux | macOS |
| --- | --- | --- | --- | --- |
| 最小化 / 最大化 / 还原 | `minimize` `maximize` `restore` `toggleMaximize` | ✓ | ✓ | ✓ |
| 全屏 | `toggleFullScreen` | ✓ | ✓ | ✓ |
| 关闭 | `close` / `onCloseRequest` + `confirmClose` | ✓ | ✓ | ✓ |
| 拖动 | `[data-axon-drag]` → `setDragRegions`（原生命中） | 系统拖 | 前端兜底 | 系统拖 |
| 缩放 | 8 向边缘/角落 | 原生命中 | 前端兜底 | 系统拖 |
| 尺寸约束 | `setMinimumSize` `setMaximumSize` `setResizable` | ✓ | ✓ | ✓ |
| 位置 | `moveTo` `moveBy` `setBounds` `center` | ✓ | ✓ | ✓ |
| 状态 | `state` `frame` `isMaximized` `isVisible` | ✓ | ✓ | ✓ |
| 状态事件 | `window:state`（移动/缩放/最大化/焦点，60ms 合并） | ✓ | ✓ | ✓ |
| 置顶 | `setAlwaysOnTop` | ✓ | ✓ | ✓ |
| 透明度 | `setOpacity` | ✓ | ✓ | ✓ |
| 标题 | `setTitle` | ✓ | ✓ | ✓ |
| 多显示器 | `screens` `currentScreen` | ✓ | ✓ | ✓ |
| 任务栏 | `setSkipTaskbar` `flash` | ✓ | 部分 | 部分 |
| 系统菜单 | `systemMenu(x,y)` 右键标题栏 | ✓ | — | — |
| 原生菜单 | `popupMenu` + `window:menu` | ✓ | ✓ | ✓ |

还没做的（有需要再说）：Windows 任务栏进度条、Windows 11 悬停最大化按钮的贴靠布局浮窗（需要接管 `HTMAXBUTTON`）、托盘图标与最小化到托盘、macOS 红绿灯按钮。

## 各平台怎么动窗口

- **Windows**：Python 接管 `WM_NCHITTEST`——上报的拖动区返回 `HTCAPTION`，边框 6px 返回 `HTLEFT/HTRIGHT/HTTOP/...`。拖动、双击最大化、贴边、四边缩放全是系统行为，没有 JS 手搓的延迟。
- **Linux / macOS**：`startSystemMove()`（X11/macOS 支持）；不支持时 `shell.js` 用指针增量 + `moveTo/resizeTo` 兜底，8 向缩放靠 8 条透明热区。

所以拖动区只要「标出来」就行，不用写 `-webkit-app-region`（Qt 也不认这个）。

## 示例

`examples/basic/` 是一个最小应用：一条可拖动的顶栏、三个窗口按钮、三行演示按钮。

```bash
cd examples/basic
python main.py                 # 需要先 npm install axon-gui（或设 AXON_BUNDLE 指到 axon.umd.cjs）
python main.py --smoke         # 无头自检
python ../../tests/verify.py   # 端到端：拖拽区、按钮、状态、缩放、Python 往返、原生菜单
```

想看「照着这个自己写一整套 VSCode 外观」的完整例子，看
[Axon 文档里的窗口外观页](https://axongui.github.io/Axon/guide/window-chrome)。

## 验证

```bash
python examples/basic/main.py --smoke     # 连通 + 拖拽区 + 窗口
python tests/verify.py                    # Qt 宿主：24 条断言（Windows 才有的原生菜单项记 SKIP）
xvfb-run -a python tests/verify_pywebview.py  # pywebview 宿主（真实 WebKitGTK）：29 条断言
```

`verify_pywebview.py` 用同一套 `ShellWindow` 断言 pywebview 宿主：状态形状、
最大化/还原、移动/缩放、置顶、关闭守卫与关闭事件；pywebview 没实现的能力
（`window.drag` / `window.menu` / `tray`）断言「抛 `AxonCapabilityError` 且不在
caps 里」，并显式记 SKIP。测试需要一个能读系统 `python3-gi` + WebKitGTK 的
Python（CI 用 `python3 -m venv --system-site-packages` 建环境）。

## 版本

`0.6.3` —— 当前版本：依赖钉到 `axon-gui[qt]>=7.2.0`（npm `^3.2.0`），包含控制器工具投影层（`@tool` / `ToolRegistry`）与可选 MCP 适配包 `axon-gui-mcp`；壳代码无改动。
`0.6.2` —— 依赖钉到 `axon-gui[qt]>=7.1.1`（npm `^3.1.1`），包含 Vite 类型生成死循环修复；壳代码无改动。
`0.5.7` —— 依赖 `axon-gui` 6.0.19（新增 MyGo（Go）宿主与 Go 内核）。
`0.5.4` —— 宿主无关的 `ShellWindow`、pywebview 宿主支持与 `verify_pywebview.py` 验证台。
0.2.0 起从「带皮肤」收缩成「只做原生那层」：之前的 0.1.x 包含标题栏/菜单/主题，现在都删了——那些东西你写得比我好。

MIT © STofone
