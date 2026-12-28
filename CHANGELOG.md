## 0.6.4

- 依赖钉到 `axon-gui[qt]>=7.3.0`（npm `^3.3.0`）：MCP 适配并入主包 `axon.mcp`（`pip install "axon-gui[qt,mcp]"`）；壳代码无改动；CI、README 与 `tools/build_exe.py` 安装口径同步。

## 0.6.3

- 依赖钉到 `axon-gui[qt]>=7.2.0`（npm `^3.2.0`）：包含控制器工具投影层（`@tool` / `ToolRegistry`）与可选 MCP 适配包 `axon-gui-mcp`；壳代码无改动；CI、README 与 `tools/build_exe.py` 安装口径同步。

## 0.6.2

- 依赖钉到 `axon-gui[qt]>=7.1.1`（npm `^3.1.1`）：包含 Vite 类型生成插件与 `axon-gui types` 的死循环修复；壳代码无改动；CI、README 与 `tools/build_exe.py` 安装口径同步。

## 0.6.1

- 依赖钉到 `axon-gui[qt]>=7.1.0`（npm `^3.1.0`）：获得 Rust / Go 控制器与前端控制器的多语言类型生成（`axon-gui types`）；壳代码无改动；CI、README 与 `tools/build_exe.py` 安装口径同步。

## 0.6.0

- 适配 `axon-gui[qt]>=7.0.0`（npm `^3.0.0`）：Python 运行时分发根迁到 `hosts/python`，Qt 入口（`AxonGUI`、`AxonMagicGUI`）移到 `axon.hosts.pyside6`；`window.py`、示例与验证脚本的导入同步更新；依赖、CI、README 与 `tools/build_exe.py` 安装口径同步。

## 0.5.8

- 依赖钉到 `axon-gui[qt]>=6.0.20`（npm `^2.0.20`）：Qt 宿主改为 `[qt]` extra，基础包不再默认装 PySide6；CI、README 与 `tools/build_exe.py` 安装口径同步；壳代码无改动。

## 0.5.7

- 依赖钉到 `axon-gui>=6.0.19`（npm `^2.0.19`）：新增 MyGo（Go）宿主（`hosts/go/mygo`）与 Go 内核（`sdk/go` 的 `Host`）；壳代码无改动；CI、README 与 `tools/build_exe.py` 安装口径同步。

## 0.5.6

- 依赖钉到 `axon-gui>=6.0.18`（npm `^2.0.18`）：未就绪窗口的跨窗口调用在三宿主上统一为立即失败（`AxonWindowNotReadyError`，`WINDOW_NOT_READY`），不再等超时；广播逐窗口返回 `{web, ok, value|error}`，`emit` 跳过未就绪窗口；壳代码无改动；CI、README 与 `tools/build_exe.py` 安装口径同步。

## 0.5.5

- 依赖钉到 `axon-gui>=6.0.17`（npm `^2.0.17`）：Tauri 宿主修 Windows 上验收脚本被注入两遍（同文档只启动一个循环）与 `axon://` 资产 URL 还原形态；壳代码无改动；CI、README 与 `tools/build_exe.py` 安装口径同步。

## 0.5.4

- 依赖钉到 `axon-gui>=6.0.16`（npm `^2.0.16`）：Tauri/Rust 宿主补齐宿主侧运行时服务（`axon_tauri_host::runtime` / `store` / `events`）；CI 与 README 安装口径同步。

## 0.5.3

- 依赖钉到 `axon-gui>=6.0.15`（npm `^2.0.15`）：pywebview 宿主补齐壳原语（`window_control` 24 种操作、`window_state` 11 字段同形、`windowState` / `windowCloseRequested` / `windowClosed` 事件、关闭守卫；未实现的 `window.drag` / `window.menu` / `tray` 不声明）；CI 安装口径同步。
- 新增 `tests/verify_pywebview.py`（29 条）：在 pywebview 宿主上跑同一套 `ShellWindow` 断言（状态/最大化/还原/移动/缩放/置顶/关闭守卫/关闭事件），没实现的能力断言抛 `AxonCapabilityError` 并记 SKIP；CI 新增 pywebview 作业（ubuntu-24.04 + WebKitGTK + xvfb + openbox）。

## 0.5.2

- 依赖钉到 `axon-gui>=6.0.14`（npm `^2.0.14`）：三宿主能力矩阵对齐（caps / `window_state` / `tray`）；CI 安装口径同步。

## 0.5.1

- 依赖钉到 `axon-gui>=6.0.13`（npm `^2.0.13`）：Tauri 宿主对齐 Python 宿主；CI 安装口径同步。

## 0.5.0

### 破坏性变更

- `WindowBridge` 不再作为公开类导出；改用 `WindowController`（`from axon_shell import WindowBridge` 会给 DeprecationWarning，仍返回控制器类）。窗口请用 `ShellWindow(host, …)` 或 `AxonShellWindow(…)`。
- 依赖 `axon-gui>=6.0.12`：宿主壳原语与事件（Qt 的 `window.frameless` / `window.drag` / `window.menu`，`windowState` / `windowCloseRequested` / `windowMenu` / `windowClosed`）。

### 新增

- `ShellWindow(host, web_name, url, …)`：宿主无关的窗口壳，只有 `host` 一个依赖；方法体走 `host.window_control` / `window_state` / `screens` / 宿主事件。Qt 宿主上壳原语齐全。
- 初始的 title / min_size / drag_regions / 居中按宿主 caps 应用；不支持的操作抛 `AxonCapabilityError`，不静默降级。
- `AxonShellWindow` 保留为 Qt 兼容入口，新增 `host=` 关键字（只能是 PySide6 宿主，其它宿主抛 `TypeError` 并指向 `ShellWindow`）。

### 验证

- 本机 offscreen：`tests/verify.py` 24 条全绿（新增 `hostwindow/state`、`hostwindow/maximize`、`hostwindow/close` 三条宿主无关 ShellWindow 断言）；CI 覆盖 Python 3.12–3.15。

## 0.4.9

- 依赖钉到 `axon-gui>=6.0.11`（npm `^2.0.11`）。

## 0.4.8

- 依赖钉到 `axon-gui>=6.0.10`（npm `^2.0.10`）：Tauri 宿主按 asset 协议加载页面、注入改到页面加载后。

## 0.4.7

- 依赖钉到 `axon-gui>=6.0.9`（npm `^2.0.9`）：宿主控制器补齐、资产可移植、Tauri 开窗验收钩子。
- CI 安装口径同步。

## 0.4.5

- 跟随 axon-gui 6.0.7（宿主适配目录统一）；依赖与 CI 口径 `>=6.0.7`、`^2.0.7`。无 API 变化。

## 0.4.1

- 跟随 axon-gui 6.0.3（`init` 的模板 deps）；依赖与 CI 口径 `>=6.0.3`、`^2.0.3`。

## 0.3.18

- 依赖与 CI 口径跟进 `axon-gui>=5.8.16`、`axon-gui@^1.5.14`；无 API 变化。

## [0.3.17] - 2026-12-09

### 变更

- 依赖下限 `axon-gui>=5.8.15`（控制器 SDK 新增 Rust；窗口层无代码变化）。
- CI 口径同步：`axon-gui>=5.8.15`、`npm axon-gui@^1.5.13`，`tools/build_exe.py` 的安装提示同步。

## [0.3.16] - 2026-12-09

### 变更

- 依赖下限 `axon-gui>=5.8.14`（新增 C# / .NET 控制器 SDK；窗口层无代码变化）。

## [0.3.15] - 2026-12-09

### 变更

- 依赖下限 `axon-gui>=5.8.13`（控制器 SDK 协议错误类型统一为 `AxonInvokeError`、`set` 响应
  显式 `null`）。窗口层没有代码变化。

## [0.3.14] - 2026-12-09

### 变更

- 依赖下限 `axon-gui>=5.8.12`（控制器 SDK 语义修正：未知属性/给方法名赋值明确报错、Go 要求
  指针控制器、`kwargs` 明确拒绝等）。
- 模板与 CI 的安装口径同步到 `^1.5.10`。

## [0.3.13] - 2026-12-09

### 变更

- 依赖跟到 `axon-gui>=5.8.11`（npm `^1.5.9`）：协议 v2 的多控制器、控制器 SDK 独立成
  `axon-controller` 包；`AxonController.register` / `RemoteController` 的 `id` 变为可选。
- CI 安装口径同步到 `>=5.8.11` / `^1.5.9`。

## [0.3.9] - 2026-12-02

### 变更

- 依赖跟到 `axon-gui>=5.8.7`（npm `^1.5.5`）：5.8.7 让握手带上协议版本，新前端遇到
  5.8.6 及更早的后端时不再发送它解不开的压缩块。Shell 的 `windows-exe` 与 `ci` 安装口径同步。

## [0.3.11] - 2026-12-09

### 依赖

- 依赖跟到 `axon-gui>=5.8.9`（npm `^1.5.7`）：5.8.9 新增 Go SDK（`sdk/go`）与协议一致性
  CI；前端与窗口层 API 无变化。
- 修正 CI 里 `npm install axon-gui@^1.5.5` 的旧口径（此前 Python 侧升到 5.8.8、npm 侧没跟）。

## [0.3.10] - 2026-12-09

### 变更

- 依赖跟到 `axon-gui>=5.8.8`（npm `^1.5.6`）：5.8.8 新增进程外控制器协议 v1
  （`axon.RemoteController`）与 Node SDK（`axon-gui/controller`）。Shell 的 CI 与
  `windows-exe` 安装口径同步。

# 更新日志

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [Unreleased]

## [0.3.8] - 2026-12-02

### 变更

- 依赖跟到 `axon-gui>=5.8.6`（npm `^1.5.4`）：5.8.6 修了两件应用侧看得见的事——
  加载失败不再被当成加载成功（`last_load` / `loadFailed`）、reject 文案变成
  「一行摘要 + 完整 traceback」（`e.message` 单行，全文在 `e.detail`）。

## [0.3.7] - 2026-12-02

### 变更

- 加 `py.typed`（PEP 561）：`axon_shell/window.py` 的注解本来就完整，但包里没有这个
  标记，下游 mypy 只能整包 `ignore_missing_imports`，等于把类型信息关掉。现在可以直接
  `from axon_shell import ...` 并拿到类型，不需要 override。

## [0.3.6] - 2026-12-02

### 变更

- 依赖 `axon-gui>=5.8.5`（框架修了「读属性结果既从不压缩、又可能被误当压缩块解开」，见框架 5.8.5 变更记录）。


## [0.3.5] - 2026-12-02

### 变更

- 依赖下限跟到 `axon-gui>=5.8.4`（含 npm `^1.5.2`）：5.8.4 修了「Python 调 JavaScript 时
  ≥256KB 的字符串参数会以压缩块交给用户函数」这个数据损坏问题，窗口层跟着抬下限，
  避免新项目装到有该问题的 5.8.3。


## [0.3.0] - 2026-11-26

### 新增

- 窗口操作补全：`show` `hide` `activate` `isVisible` `flash`（显隐与提醒）、`setOpacity`、
  `setSkipTaskbar`、`setMinimumSize` `setMaximumSize` `setResizable`（尺寸约束）、
  `setBounds` `center`（位置）、`screens` `currentScreen`（多显示器）、`systemMenu`（Windows 原生窗口菜单）。
- 关闭前拦截：`onCloseRequest(cb)` + `confirmClose()`，用于「有未保存修改」这类确认。
- `window:state` 增加 `visible` `focused` `alwaysOnTop` `resizable` 四个字段，移动/缩放/焦点变化都会推。

### 修复

- **HiDPI 下拖动区与缩放边缘会偏**：`WM_NCHITTEST` 给的是物理像素，原来直接丢给
  `mapFromGlobal()`（要逻辑像素），在 125% / 150% 缩放下按 1.25 / 1.5 偏移。现按
  `devicePixelRatioF()` 换算。


## [0.2.2] 2026-11-25

### 新增

- `AxonShell.init({ axon })`：可以直接把 `import * as AxonLib from "axon-gui"` 的命名空间传给
  `init()`，不再要求页面上存在 `window.axon` 全局——用 Vite/Webpack 打包的应用终于能直接用，
  不必为了 shell 额外挂一个 UMD 全局。

### 说明

- 不传 `{ axon }` 时行为不变（仍然读 `window.axon`），纯 `<script>` 引入的页面无需改动。

## [0.2.1] - 2026-11-24

### 修复

- `examples/basic/main.py`：标题栏品牌图改成多级查找（`AXON_BRAND` → 打包目录 → 仓库 `assets/` → 包内
  `icon-256.png`），按扩展名给 Content-Type。以前在「把示例目录拷到别处、只 `pip install axon-shell`」
  这种真实用法下会抛 `FileNotFoundError: /tmp/assets/axon-mark.svg`（示例能跑，但启动时打一段 traceback）。

### 变更

- CI 改成从 PyPI 装 `axon-gui==5.3.4`（不再依赖 Release 上的 wheel 链接），顺带验证「框架在 PyPI 上」这条路。
- 新增 `.github/workflows/publish-pypi.yml`：Trusted Publishing（OIDC），`workflow_dispatch` 触发。

## [0.2.0] - 2026-11-24

收缩成「只做网页做不了的那层」。纯前端的部分（标题栏、菜单条、窗口按钮样式、主题、右键菜单面板）
全部删掉——这些应该由使用者自己写。

### 变更

- `assets/shell.js` 重写成薄库：不再生成任何 DOM、不再带 CSS。
  - `AxonShell.init()`：接 `data-axon-window` 点击、扫 `[data-axon-drag]` 上报拖动区、订阅
    `window:state` / `window:menu`、在 `<html>` 打 `data-axon-platform` 与 `data-axon-maximized`。
  - `AxonShell.drag.refresh()/regions()`；`window.state()/minimize()/toggleMaximize()/close()/`
    `setTitle()/setAlwaysOnTop()/refresh()/onState()`；`menu.native(spec)` / `menu.onSelect(cb)`。
  - `enableFallback()`：非 Windows/macOS 上补指针拖动与八向缩放。
- 窗口状态导出改为纯数据 `{platform, frame, maximized, fullScreen}`。
- `popupMenu(spec, x, y)` 支持坐标锚点（省略时用鼠标位置）。
- 示例 `examples/files`（含 500 行 VSCode 仿制）换成 `examples/basic`：一条 `data-axon-drag`
  顶栏 + 三个 `data-axon-window` 按钮 + 三行演示按钮，样式由示例自己写。
- `tests/verify.py` 缩到 11 条：拖拽区、按钮最大化/还原、状态、缩放、Python 往返、原生菜单。
- README / README.en 重写，明确「不含任何界面」。

### 移除

- `assets/shell.css`（262 行）与 `AxonShell.mount()` / `menu()` / `contextMenu()` /
  `nativeMenu()` / `setTheme()` / `toggleTheme()` 等皮肤 API。
- `examples/files` 及其工作区。

## [0.1.0] - 2026-11-24

从 `axon-gui` 里把这层「窗口外观」单独拆出来，成为一个可选依赖。

### 新增

- `AxonShellWindow`：无边框窗口，注册 `Axon.Window` 控制器；Windows 上接管 `WM_NCHITTEST`（标题栏 → `HTCAPTION`、边框 6px → `HTLEFT/...`），拖动、双击最大化、贴边、四向缩放都是系统行为；其它平台先试 `startSystemMove()`，再退化成指针增量。
- `window:state` / `window:menu` 两个前端事件：窗口状态变化、原生菜单选中。
- 前端皮肤 `assets/shell.css` + `assets/shell.js`（0.2.0 已移除纯前端部分）。
- `assets_dir()`：资源目录，交给静态服务即可。
- `tests/verify.py`：端到端断言。
