"""窗口壳：宿主无关的 ``ShellWindow`` + Qt 兼容入口 ``AxonShellWindow``。

0.5 起壳逻辑不再绑在 Qt 上：

* ``ShellWindow(host, web_name, url, ...)`` 在任意 ``AxonHost``（PySide6 /
  pywebview / Tauri …）上开一个无边框窗口，并通过宿主原语
  （``window_control`` / ``window_state`` / ``screens`` / ``set_drag_regions`` /
  ``popup_menu`` / ``close_menu``）把 ``Axon.Window`` 控制器暴露给网页 ——
  网页照旧用 ``AxonShell.window.*``，``shell.js`` 一字不改；
* 宿主事件 ``windowState`` / ``windowCloseRequested`` / ``windowMenu`` 转成网页事件
  ``window:state`` / ``window:closerequest`` / ``window:menu``；
* ``AxonShellWindow`` 保留为 Qt 上的旧入口（仍是 ``AxonGUI`` 子类，老代码不用改）。

窗口状态变化会以 ``window:state`` 事件广播给前端：
``{maximized, fullScreen, width, height, x, y, platform, ...}``。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Iterable, Optional, Sequence, TypedDict

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from axon import AxonEvent
from axon.hosts.pyside6 import AxonGUI, AxonMagicGUI
from axon.AxonError import AxonCapabilityError

if TYPE_CHECKING:
    from axon.hosts.host import AxonHost

WebName = str

__all__ = [
    "AxonShellWindow",
    "AxonWindow",
    "ShellWindow",
    "ShellBinding",
    "WindowController",
    "WindowBridge",
    "assets_dir",
]


def assets_dir() -> str:
    """前端资源目录（`shell.js` 与图标），用静态服务挂出去即可。"""
    return str(Path(__file__).resolve().parent / "assets")


class DragRect(TypedDict):
    """网页上报的拖拽区（CSS 像素，窗口坐标系）。"""

    x: float
    y: float
    w: float
    h: float


class MenuItem(TypedDict, total=False):
    id: str
    label: str
    kind: str  # normal | separator | check | radio | submenu
    checked: bool
    disabled: bool
    shortcut: str
    submenu: list["MenuItem"]


class MenuSpec(TypedDict, total=False):
    title: str
    items: list[MenuItem]


PLATFORM = (
    "win32" if sys.platform == "win32" else "darwin" if sys.platform == "darwin" else "linux"
)

_BOOL_KEYS = ("maximized", "fullScreen", "visible", "focused", "alwaysOnTop", "resizable")


def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    return bool(value)


def _js_state(state: dict[str, Any]) -> dict[str, Any]:
    """把宿主 ``window_state`` 归一成网页壳认识的形状。

    宿主观测不到的状态（``None``）不带这个键：网页 ``applyState`` 只在
    键存在时才覆盖（``data.visible !== undefined``），「不知道」不要冒充 ``false``。
    """
    out: dict[str, Any] = {"platform": PLATFORM}
    for src, dst in (
        ("maximized", "maximized"),
        ("fullscreen", "fullScreen"),
        ("visible", "visible"),
        ("focused", "focused"),
        ("alwaysOnTop", "alwaysOnTop"),
        ("on_top", "alwaysOnTop"),
        ("resizable", "resizable"),
        ("x", "x"),
        ("y", "y"),
        ("width", "width"),
        ("height", "height"),
    ):
        value = state.get(src)
        if value is None:
            continue
        if dst in _BOOL_KEYS:
            value = bool(value)
        out[dst] = value
    return out


class WindowController:
    """暴露给网页的 ``Axon.Window``（宿主无关）。

    方法名/参数与旧 ``WindowBridge`` 完全一致：``shell.js`` 不需要改。
    所有操作都经宿主原语，窗口操作由宿主投递到 UI 线程。
    """

    def __init__(self, binding: "ShellBinding") -> None:
        self._b = binding

    # ---------------------------------------------------------------- 只读信息
    def state(self) -> dict[str, Any]:
        return self._b.state()

    def platform(self) -> str:
        return PLATFORM

    def isMaximized(self) -> bool:  # noqa: N802
        return bool(self._b.state().get("maximized"))

    def frame(self) -> dict[str, Any]:
        state = self._b.state()
        return {
            "x": state.get("x", 0),
            "y": state.get("y", 0),
            "width": state.get("width", 0),
            "height": state.get("height", 0),
        }

    # ---------------------------------------------------------------- 窗口按钮
    def minimize(self) -> None:
        self._b.control("minimize")

    def maximize(self) -> None:
        self._b.control("maximize")

    def restore(self) -> None:
        self._b.control("restore")

    def toggleMaximize(self) -> bool:  # noqa: N802
        return bool(self._b.control("toggle_maximize"))

    def toggleFullScreen(self) -> None:  # noqa: N802
        self._b.control("toggle_fullscreen")

    def close(self) -> None:
        self._b.control("close")

    def setAlwaysOnTop(self, on: Any = True) -> None:  # noqa: N802
        self._b.control("always_on_top", on=_as_bool(on))

    def setTitle(self, title: Any) -> None:  # noqa: N802
        self._b.control("set_title", title=str(title))

    # ---------------------------------------------------------------- 显隐与焦点
    def show(self) -> None:
        self._b.control("show")

    def hide(self) -> None:
        self._b.control("hide")

    def showWindow(self) -> None:  # noqa: N802 - 兼容旧写法
        self.show()

    def hideWindow(self) -> None:  # noqa: N802 - 兼容旧写法
        self.hide()

    def activate(self) -> None:
        self._b.control("activate")

    def isVisible(self) -> bool:  # noqa: N802
        return bool(self._b.state().get("visible"))

    # ---------------------------------------------------------------- 尺寸与外观
    def setMinimumSize(self, width: Any, height: Any) -> None:  # noqa: N802
        self._b.control("set_min_size", width=int(width), height=int(height))

    def setMaximumSize(self, width: Any, height: Any) -> None:  # noqa: N802
        self._b.control("set_max_size", width=int(width), height=int(height))

    def setResizable(self, on: Any) -> None:  # noqa: N802
        self._b.control("set_resizable", on=_as_bool(on))

    def setOpacity(self, value: Any) -> None:  # noqa: N802
        self._b.control("set_opacity", value=float(value))

    def setSkipTaskbar(self, skip: Any) -> None:  # noqa: N802
        self._b.control("skip_taskbar", on=_as_bool(skip))

    def flash(self) -> bool:
        return bool(self._b.control("flash"))

    # ---------------------------------------------------------------- 关闭守卫
    def setCloseGuard(self, on: Any) -> None:  # noqa: N802
        """打开后关窗先发 ``window:closerequest``，网页调 ``confirmClose()`` 才真的关。"""
        self._b.control("close_guard", on=_as_bool(on))

    def confirmClose(self) -> None:  # noqa: N802
        self._b.control("confirm_close")

    # ---------------------------------------------------------------- 屏幕与位置
    def screens(self) -> list[dict[str, Any]]:
        return self._b.screens()

    def currentScreen(self) -> dict[str, Any]:  # noqa: N802
        return self._b.current_screen()

    def center(self) -> None:
        self._b.control("center")

    def setBounds(self, x: Any, y: Any, width: Any, height: Any) -> None:  # noqa: N802
        self._b.control(
            "set_bounds", x=int(x), y=int(y), width=int(width), height=int(height)
        )

    def systemMenu(self, x: Any = None, y: Any = None) -> bool:  # noqa: N802
        return bool(self._b.control("system_menu", x=x, y=y))

    # ---------------------------------------------------------------- 拖动 / 缩放
    def setDragRegions(self, *regions: Any) -> None:  # noqa: N802
        """网页上报可拖拽区域（两种写法都收：一个数组参数 / 摊开多个参数）。"""
        if len(regions) == 1 and isinstance(regions[0], (list, tuple)):
            regions = tuple(regions[0])
        data = [dict(r) for r in regions if isinstance(r, dict)]
        self._b.host.set_drag_regions(self._b.web_name, data)

    def beginSystemMove(self) -> bool:  # noqa: N802
        """交给系统拖窗（X11/macOS 可用）；宿主不支持时返回 False，由网页自己挪。"""
        try:
            return bool(self._b.control("begin_system_move"))
        except AxonCapabilityError:
            return False

    def moveTo(self, x: Any, y: Any) -> None:  # noqa: N802
        self._b.control("move_to", x=int(x), y=int(y))

    def resizeTo(self, width: Any, height: Any) -> None:  # noqa: N802
        self._b.control("resize_to", width=int(width), height=int(height))

    def moveBy(self, dx: Any, dy: Any) -> None:  # noqa: N802
        self._b.control("move_by", dx=int(dx), dy=int(dy))

    # ---------------------------------------------------------------- 菜单
    def popupMenu(  # noqa: N802
        self, spec: Any = None, x: Any = None, y: Any = None
    ) -> str:
        """弹原生菜单，不阻塞；选中项以 ``window:menu`` 事件回来。"""
        payload: dict[str, Any] = dict(spec or {})
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            payload["x"], payload["y"] = x, y
        request_id = self._b.next_menu_request()
        self._b.host.popup_menu(self._b.web_name, payload, request_id)
        return request_id

    def closeMenu(self) -> None:  # noqa: N802
        self._b.host.close_menu(self._b.web_name)


# 兼容旧名
WindowBridge = WindowController


class ShellBinding:
    """壳与窗口之间的接线：登记 ``Axon.Window``、把宿主事件转成网页事件。"""

    def __init__(
        self,
        host: "AxonHost",
        web_name: WebName,
        *,
        title: str = "Axon",
        min_size: tuple[int, int] = (760, 520),
        size: tuple[int, int] = (1280, 840),
        drag_regions: Iterable[DragRect] = (),
    ) -> None:
        self.host = host
        self.web_name = web_name
        self._menu_seq = 0
        self._listeners: list[tuple[str, Callable[[Any], None]]] = []
        self.controller = WindowController(self)
        host.register_controller(self.controller, web_name, "Window")
        self._bind_events()
        self._apply_initial(
            title=title, min_size=min_size, size=size, drag_regions=drag_regions
        )

    # ---------------------------------------------------------------- 宿主操作
    def control(self, op: str, **kwargs: Any) -> Any:
        return self.host.window_control(self.web_name, op, **kwargs)

    def try_control(self, op: str, **kwargs: Any) -> bool:
        """初始化阶段用：宿主不支持就略过（不是在响应网页调用，不必抛给谁）。"""
        try:
            self.host.window_control(self.web_name, op, **kwargs)
        except AxonCapabilityError:
            return False
        return True

    def state(self) -> dict[str, Any]:
        return _js_state(self.host.window_state(self.web_name))

    def screens(self) -> list[dict[str, Any]]:
        return list(self.host.screens())

    def current_screen(self) -> dict[str, Any]:
        screens = self.screens()
        if not screens:
            return {}
        state = self.host.window_state(self.web_name)
        x, y = state.get("x"), state.get("y")
        width, height = state.get("width"), state.get("height")
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            cx = x + (width if isinstance(width, (int, float)) else 0) / 2
            cy = y + (height if isinstance(height, (int, float)) else 0) / 2
            for screen in screens:
                sx, sy = screen.get("x", 0), screen.get("y", 0)
                sw, sh = screen.get("width", 0), screen.get("height", 0)
                if sx <= cx <= sx + sw and sy <= cy <= sy + sh:
                    return screen
        primary = next((s for s in screens if s.get("primary")), None)
        return primary or screens[0]

    def next_menu_request(self) -> str:
        self._menu_seq += 1
        return f"menu-{self._menu_seq}"

    # ---------------------------------------------------------------- 事件
    def _bind_events(self) -> None:
        def on_state(payload: Any) -> None:
            if isinstance(payload, dict) and payload.get("webName") == self.web_name:
                state = payload.get("state")
                self._dispatch(
                    "window:state", [_js_state(state if isinstance(state, dict) else {})]
                )

        def on_close_request(payload: Any) -> None:
            if isinstance(payload, dict) and payload.get("webName") == self.web_name:
                self._dispatch("window:closerequest", [])

        def on_menu(payload: Any) -> None:
            if isinstance(payload, dict) and payload.get("webName") == self.web_name:
                self._dispatch(
                    "window:menu",
                    [
                        {
                            "requestId": payload.get("requestId"),
                            "id": payload.get("id"),
                        }
                    ],
                )

        for event, callback in (
            ("windowState", on_state),
            ("windowCloseRequested", on_close_request),
            ("windowMenu", on_menu),
        ):
            try:
                self.host.on(event, callback)
            except Exception:  # noqa: BLE001 - 宿主没实现事件也不挡壳
                continue
            self._listeners.append((event, callback))

    def _dispatch(self, event: str, args: list[Any]) -> None:
        try:
            AxonEvent.dispatch_js_event(self.web_name, event, args)
        except Exception:  # noqa: BLE001 - 前端还没握手完时不必吵
            pass

    def detach(self) -> None:
        for event, callback in self._listeners:
            try:
                self.host.off(event, callback)
            except Exception:  # noqa: BLE001
                pass
        self._listeners.clear()

    # ---------------------------------------------------------------- 初始几何
    def _apply_initial(
        self,
        *,
        title: str,
        min_size: tuple[int, int],
        size: tuple[int, int],
        drag_regions: Iterable[DragRect],
    ) -> None:
        self.try_control("set_title", title=str(title))
        self.try_control("set_min_size", width=int(min_size[0]), height=int(min_size[1]))
        if drag_regions:
            try:
                self.host.set_drag_regions(self.web_name, [dict(r) for r in drag_regions])
            except AxonCapabilityError:
                pass
        self._fit_to_screen(size)

    def _fit_to_screen(self, desired: tuple[int, int]) -> None:
        """窗口别大过屏幕：按可用区域收 94%，然后居中。"""
        try:
            screens = self.screens()
        except Exception:  # noqa: BLE001 - 拿不到屏幕信息就只设尺寸
            screens = []
        primary = next((s for s in screens if s.get("primary")), screens[0] if screens else None)
        width, height = int(desired[0]), int(desired[1])
        x: Optional[int] = None
        y: Optional[int] = None
        if primary is not None:
            ww = primary.get("workWidth", primary.get("width"))
            wh = primary.get("workHeight", primary.get("height"))
            if isinstance(ww, (int, float)) and ww > 0:
                width = min(width, int(ww * 0.94))
            if isinstance(wh, (int, float)) and wh > 0:
                height = min(height, int(wh * 0.94))
            if isinstance(ww, (int, float)) and isinstance(wh, (int, float)):
                x = int(primary.get("workX", primary.get("x", 0))) + (int(ww) - width) // 2
                y = int(primary.get("workY", primary.get("y", 0))) + (int(wh) - height) // 2
        self.try_control("resize_to", width=width, height=height)
        if x is not None and y is not None:
            self.try_control("move_to", x=x, y=y)


class ShellWindow:
    """宿主无关的窗口壳：去系统边框，窗口控制由网页主导。

    ``host`` 是任意实现了 ``AxonHost`` 的宿主（``Pyside6Host()`` / ``PyWebviewHost()`` …）。
    网页通过 ``Axon.Window``（``shell.js`` 的 ``AxonShell.window``）操作窗口。
    """

    def __init__(
        self,
        host: "AxonHost",
        web_name: WebName,
        url: str,
        *,
        options: Optional[dict[str, Any]] = None,
        title: str = "Axon",
        min_size: tuple[int, int] = (760, 520),
        size: tuple[int, int] = (1280, 840),
        resize_border: int = 6,
        drag_regions: Iterable[DragRect] = (),
    ) -> None:
        self.host = host
        self.web_name = web_name
        opts: dict[str, Any] = dict(options or {})
        # 无边框窗口一律自己画右键菜单, 否则会弹原生菜单把自定义 UI 盖掉
        opts.setdefault("disable_native_context_menu", True)
        opts.setdefault("frameless", True)
        opts.setdefault("resize_border", int(resize_border))
        self.options = opts
        self.window = host.open_window(web_name, url, opts)
        self.binding = ShellBinding(
            host,
            web_name,
            title=title,
            min_size=min_size,
            size=size,
            drag_regions=drag_regions,
        )

    @property
    def controller(self) -> WindowController:
        return self.binding.controller

    def state(self) -> dict[str, Any]:
        return self.binding.state()

    def frame(self) -> dict[str, Any]:
        return self.binding.controller.frame()

    def close(self) -> None:
        self.host.close_window(self.web_name)


class AxonShellWindow(AxonGUI):
    """【兼容】Qt 上的无边框窗口 —— 旧入口，新代码请用 :class:`ShellWindow`。

    它仍是 ``AxonGUI`` 子类：``setWindowIcon`` / ``show`` / ``page()`` 这些照旧。
    壳逻辑（``Axon.Window`` 控制器、状态/菜单/关闭守卫事件）由 :class:`ShellBinding`
    完成，不再自带一份 Qt 实现。
    """

    def __init__(
        self,
        web_name: WebName,
        url: str,
        options: Optional[dict[str, Any]] = None,
        *,
        host: Any = None,
        title: str = "Axon",
        min_size: tuple[int, int] = (760, 520),
        size: tuple[int, int] = (1280, 840),
        resize_border: int = 6,
        drag_regions: Iterable[DragRect] = (),
    ):
        opts: dict[str, Any] = dict(options or {})
        opts.setdefault("disable_native_context_menu", True)
        opts.setdefault("frameless", True)
        opts.setdefault("resize_border", int(resize_border))
        super().__init__(web_name, url, opts)

        if AxonMagicGUI.instance is None:
            # 窗口控制必须回到 Qt 主线程执行, 这里兜底建一个
            AxonMagicGUI()

        from axon.hosts.pyside6 import host as pyside6_host

        if host is not None and host is not pyside6_host:
            raise TypeError(
                "AxonShellWindow 是 Qt 兼容入口（host 只能是 PySide6 宿主）；"
                "其它宿主请用 ShellWindow(host, web_name, url)"
            )
        self._binding = ShellBinding(
            pyside6_host,
            web_name,
            title=title,
            min_size=min_size,
            size=size,
            drag_regions=drag_regions,
        )
        self._apply_icon(QApplication.instance())
        # 旧属性名（示例通过它读 state()）
        self.window_bridge = self._binding.controller

    @staticmethod
    def _apply_icon(app: Optional[QApplication]) -> None:
        """没图标就补一个（宿主已经设过就不覆盖）。"""
        icon_file = Path(assets_dir()) / "icon-256.png"
        if app is None or not icon_file.is_file() or not app.windowIcon().isNull():
            return
        app.setWindowIcon(QIcon(str(icon_file)))

    # 旧方法名，转发到 AxonGUI 里已有的实现
    def window_state(self) -> dict[str, Any]:
        return self._binding.state()


# 旧名字，方便迁移
AxonWindow = AxonShellWindow

# 旧名字（0.5 已不公开导出：见 axon_shell/__init__.py 的迁移提示）
WindowBridge = WindowController
