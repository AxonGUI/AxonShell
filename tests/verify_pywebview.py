"""axon-shell 的 pywebview 宿主验收（S4）：壳原语在真实系统 WebView + 独立窗口上过一遍。

    xvfb-run -a -s "-screen 0 1280x800x24" python tests/verify_pywebview.py
    # 退出码 = 失败条数；报告写 tests/verify_pywebview_report.json

口径与 ``tests/verify.py``（Qt 宿主）相同：``shell/*`` 断言两边都跑；pywebview
没有实现的能力（``window.drag`` / ``window.menu`` / ``tray``）断言「抛
``AxonCapabilityError`` 且不在 caps 里」，并显式记 SKIP（不是失败也不是通过）。

最大化 / 最小化 / 移动 / 缩放要有窗口管理器才生效：检测到 ``openbox`` 会自己起一个
（CI 里 apt 装），没有窗口管理器只跑离屏那几条并记 SKIP。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
AXON = ROOT.parent / "Axon"
for extra in (str(ROOT / "src"), str(AXON / "hosts" / "python")):
    if Path(extra).is_dir() and extra not in sys.path:
        sys.path.insert(0, extra)


def find_axon_bundle() -> Path:
    """与 examples/basic/main.py 同序找前端产物：CI 用 npm 装的那份，本机可回退到隔壁仓库构建。"""
    override = os.environ.get("AXON_BUNDLE")
    candidates: list[Path] = [Path(override)] if override else []
    candidates += [
        ROOT / "examples" / "basic" / "vendor" / "axon.umd.cjs",
        ROOT / "examples" / "basic" / "node_modules" / "axon-gui" / "dist" / "axon.umd.cjs",
        AXON / "core-js" / "dist" / "axon.umd.cjs",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise SystemExit(
        "找不到 axon 的前端产物：先在 examples/basic 里 npm install axon-gui，"
        "或在仓库里 (cd core-js && npm run build)"
    )


WEB_NAME = "ShellPW"
BUNDLE = find_axon_bundle()
SHELL_JS = ROOT / "src" / "axon_shell" / "assets" / "shell.js"
PAGE = TESTS / "web" / "pywebview_shell.html"
REPORT = TESTS / "verify_pywebview_report.json"

CANONICAL_STATE_KEYS = {
    "visible",
    "focused",
    "minimized",
    "maximized",
    "fullscreen",
    "alwaysOnTop",
    "resizable",
    "x",
    "y",
    "width",
    "height",
}

RESULTS: list[dict[str, Any]] = []


def record(name: str, ok: bool, detail: str = "") -> bool:
    RESULTS.append({"name": name, "ok": bool(ok), "detail": detail})
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail else ""), flush=True)
    return bool(ok)


def skip(name: str, reason: str) -> None:
    """记一条 SKIP：不计失败，但显式说明为什么没测。"""
    RESULTS.append({"name": name, "ok": True, "detail": f"SKIP: {reason}", "skipped": True})
    print(f"SKIP  {name}  {reason}", flush=True)


class _Handler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            self._send(PAGE, "text/html; charset=utf-8")
        elif path == "/vendor/axon.umd.cjs":
            self._send(BUNDLE, "text/javascript; charset=utf-8")
        elif path == "/axon-shell/shell.js":
            self._send(SHELL_JS, "text/javascript; charset=utf-8")
        else:
            self.send_error(404)

    def _send(self, file: Path, ctype: str) -> None:
        try:
            body = file.read_bytes()
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: Any) -> None:
        pass


def start_server() -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def start_openbox() -> subprocess.Popen[bytes] | None:
    if not os.environ.get("DISPLAY") or not shutil.which("openbox"):
        return None
    proc = subprocess.Popen(["openbox"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    return proc


def wait_for(pred: Callable[[], bool], timeout: float = 20.0, step: float = 0.05) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if pred():
                return True
        except Exception:  # noqa: BLE001 - 页面还没就绪
            pass
        time.sleep(step)
    return False


def read_shell(window: Any) -> dict[str, Any]:
    raw = window.evaluate_js("JSON.stringify(window.__shell || null)")
    if isinstance(raw, str):
        data = json.loads(raw) if raw else None
    else:
        data = raw
    return data if isinstance(data, dict) else {}


class Checks:
    def __init__(self, host: Any, sw: Any, has_wm: bool) -> None:
        self.host = host
        self.sw = sw
        self.window = sw.window
        self.has_wm = has_wm
        self.events: dict[str, list[Any]] = {}
        host.on("windowState", lambda p: self.events.setdefault("windowState", []).append(p))
        host.on("windowCloseRequested", lambda p: self.events.setdefault("windowCloseRequested", []).append(p))
        host.on("windowClosed", lambda p: self.events.setdefault("windowClosed", []).append(p))

    # ------------------------------------------------------------ 1. 启动与能力
    def boot(self) -> None:
        ok = wait_for(
            lambda: read_shell(self.window).get("phase") == "ready"
            or bool(read_shell(self.window).get("error")),
            60,
        )
        shell = read_shell(self.window)
        record(
            "shell/pw-connected",
            ok and shell.get("connected") is True,
            f"phase={shell.get('phase')} error={shell.get('error')}",
        )
        wait_for(lambda: bool(read_shell(self.window).get("platform")), 10)
        shell = read_shell(self.window)
        wait_for(lambda: read_shell(self.window).get("platform") == "linux", 5)
        shell = read_shell(self.window)
        record("shell/platform", shell.get("platform") == "linux", f"platform={shell.get('platform')}")

    def caps(self) -> None:
        shell = read_shell(self.window)
        js_caps = sorted(shell.get("caps") or [])
        py_caps = sorted(self.host.caps())
        record("shell/pw-caps-match", js_caps == py_caps, f"js={js_caps}")
        record(
            "shell/pw-caps-expected",
            "window.control" in py_caps and "window.frameless" in py_caps,
            f"caps={py_caps}",
        )
        for name in ("window.drag", "window.menu", "tray", "scheme.range"):
            if name in py_caps:
                record(f"shell/unsupported-cap-{name}", False, f"不应声明 {name}")
            else:
                record(f"shell/unsupported-cap-{name}", True, "未声明")

    # ------------------------------------------------------------ 2. 状态形状
    def state_shape(self) -> None:
        state = self.host.window_state(WEB_NAME)
        missing = CANONICAL_STATE_KEYS - set(state)
        extra = set(state) - CANONICAL_STATE_KEYS
        record("shell/pw-state-shape", not missing and not extra, f"state={state}")
        geom_ok = all(
            isinstance(state.get(k), int) and state[k] > 0 for k in ("width", "height")
        ) and all(isinstance(state.get(k), int) for k in ("x", "y"))
        record("shell/pw-state-geometry", geom_ok, f"x={state.get('x')} y={state.get('y')} w={state.get('width')} h={state.get('height')}")
        record(
            "shell/pw-state-truthful-nulls",
            state.get("focused") is None,
            f"focused={state.get('focused')}",
        )
        record(
            "shell/pw-state-visible-never-none",
            state.get("visible") is True,
            f"visible={state.get('visible')}",
        )

    # ------------------------------------------------------------ 3. 壳原语
    def maximize_restore(self) -> None:
        if not self.has_wm:
            skip("shell/pw-maximize", "没有窗口管理器（openbox），最大化不生效")
            skip("shell/pw-state-event", "没有窗口管理器")
            skip("shell/pw-restore", "没有窗口管理器")
            return
        before = len(read_shell(self.window).get("states") or [])
        self.host.window_control(WEB_NAME, "maximize")
        ok = wait_for(
            lambda: any((s or {}).get("maximized") for s in (read_shell(self.window).get("states") or [])[before:]),
            15,
        )
        record("shell/pw-maximize", ok, f"host state={self.host.window_state(WEB_NAME).get('maximized')}")
        record("shell/pw-state-event", bool(self.events.get("windowState")), f"events={len(self.events.get('windowState', []))}")
        self.host.window_control(WEB_NAME, "restore")
        ok = wait_for(
            lambda: (read_shell(self.window).get("states") or [{}])[-1].get("maximized") is False
            and self.host.window_state(WEB_NAME).get("maximized") is False,
            15,
        )
        record("shell/pw-restore", ok, f"maximized={self.host.window_state(WEB_NAME).get('maximized')}")

    def move_resize(self) -> None:
        if not self.has_wm:
            skip("shell/pw-resize", "没有窗口管理器")
            skip("shell/pw-move", "没有窗口管理器")
            return
        self.host.window_control(WEB_NAME, "resize_to", width=460, height=320)
        ok = wait_for(
            lambda: abs(int(self.host.window_state(WEB_NAME).get("width", 0)) - 460) <= 2
            and abs(int(self.host.window_state(WEB_NAME).get("height", 0)) - 320) <= 2,
            10,
        )
        st = self.host.window_state(WEB_NAME)
        record("shell/pw-resize", ok, f"w={st.get('width')} h={st.get('height')}")
        self.host.window_control(WEB_NAME, "move_to", x=160, y=110)
        ok = wait_for(
            lambda: abs(int(self.host.window_state(WEB_NAME).get("x", 0)) - 160) <= 2
            and abs(int(self.host.window_state(WEB_NAME).get("y", 0)) - 110) <= 2,
            10,
        )
        st = self.host.window_state(WEB_NAME)
        record("shell/pw-move", ok, f"x={st.get('x')} y={st.get('y')}")

    def js_window_api(self) -> None:
        """JS 侧 AxonShell.window 的快捷调用走同一套 window_control。"""
        host_state = self.host.window_state(WEB_NAME)
        # windowState 是 60ms 合并后异步派发的：等 JS 快照跟上宿主再断言。
        wait_for(
            lambda: (read_shell(self.window).get("states") or [{}])[-1]
            .get("frame", {})
            .get("width")
            == host_state.get("width"),
            10,
        )
        states = read_shell(self.window).get("states") or []
        record(
            "shell/pw-js-state-event",
            bool(states)
            and states[-1].get("frame", {}).get("width") == host_state.get("width")
            and states[-1].get("frame", {}).get("x") == host_state.get("x")
            and states[-1].get("maximized") is False,
            f"last={states[-1] if states else None} host={host_state}",
        )
        raw = self.window.evaluate_js("JSON.stringify(AxonShell.window.state())")
        state = json.loads(raw) if isinstance(raw, str) else raw
        record(
            "shell/pw-js-state",
            isinstance(state, dict)
            and isinstance(state.get("frame"), dict)
            and state["frame"] == {
                "x": host_state.get("x"),
                "y": host_state.get("y"),
                "width": host_state.get("width"),
                "height": host_state.get("height"),
            },
            f"js={state} host={host_state}",
        )
        self.window.evaluate_js("(AxonShell.window.setAlwaysOnTop(true), 0)")
        ok = wait_for(lambda: self.host.window_state(WEB_NAME).get("alwaysOnTop") is True, 10)
        record("shell/pw-always-on-top", ok, f"alwaysOnTop={self.host.window_state(WEB_NAME).get('alwaysOnTop')}")
        self.window.evaluate_js("(AxonShell.window.setAlwaysOnTop(false), 0)")

    def unsupported(self) -> None:
        from axon.AxonError import AxonCapabilityError

        for name, call in (
            ("shell/pw-drag-regions-unsupported", lambda: self.host.set_drag_regions(WEB_NAME, [{"x": 0, "y": 0, "width": 10, "height": 10}])),
            ("shell/pw-menu-unsupported", lambda: self.host.popup_menu(WEB_NAME, {"items": []}, "req-1")),
            ("shell/pw-close-menu-unsupported", lambda: self.host.close_menu(WEB_NAME)),
        ):
            try:
                call()
            except AxonCapabilityError as exc:
                record(name, True, str(exc))
            else:
                record(name, False, "应抛 AxonCapabilityError")

    def close_guard(self) -> None:
        shell = read_shell(self.window)
        record(
            "shell/pw-close-guard-registered",
            shell.get("closeRequests") == 0,
            f"closeRequests={shell.get('closeRequests')}",
        )
        # 页面注册了 onCloseRequest（shell.js 里会设 setCloseGuard(true)），
        # 这里直接要求关：应先发 windowCloseRequested，窗口不许关。
        self.host.close_window(WEB_NAME)
        got_js = wait_for(lambda: int(read_shell(self.window).get("closeRequests") or 0) >= 1, 15)
        got_py = wait_for(lambda: bool(self.events.get("windowCloseRequested")), 15)
        still_open = WEB_NAME in self.host.windows()
        record("shell/pw-close-requested-py", got_py, f"events={self.events.get('windowCloseRequested')}")
        record("shell/pw-close-requested-js", got_js, f"closeRequests={read_shell(self.window).get('closeRequests')}")
        record("shell/pw-close-guarded", still_open, f"windows={self.host.windows()}")

        # 页面调 confirmClose() 放行：窗口真的关掉，host 发 windowClosed，注册表摘干净。
        self.window.evaluate_js("(AxonShell.window.confirmClose(), 0)")
        closed = wait_for(lambda: WEB_NAME not in self.host.windows(), 15)
        record("shell/pw-closed", closed, f"windows={self.host.windows()}")
        record(
            "shell/pw-closed-event",
            wait_for(lambda: any(isinstance(p, dict) and p.get("webName") == WEB_NAME for p in self.events.get("windowClosed", [])), 5),
            f"events={self.events.get('windowClosed')}",
        )

    def run(self) -> None:
        self.boot()
        self.caps()
        self.state_shape()
        self.maximize_restore()
        self.move_resize()
        self.js_window_api()
        self.unsupported()
        self.close_guard()


def main() -> int:
    missing = [str(p) for p in (BUNDLE, SHELL_JS, PAGE) if not p.is_file()]
    if missing:
        print("[verify_pywebview] 缺少文件:", ", ".join(missing), flush=True)
        return 2

    server = start_server()
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    wm = start_openbox()
    has_wm = wm is not None

    from axon.hosts.pywebview import PyWebviewHost
    from axon_shell.window import ShellWindow

    host = PyWebviewHost()
    sw = ShellWindow(host, WEB_NAME, url, size=(520, 360), min_size=(320, 220))
    checks = Checks(host, sw, has_wm)
    done = threading.Event()

    def worker() -> None:
        try:
            checks.run()
        except Exception as exc:  # noqa: BLE001
            record("suite", False, f"{type(exc).__name__}: {exc}")
        finally:
            if WEB_NAME in host.windows():
                try:
                    host.window_control(WEB_NAME, "confirm_close")
                except Exception:  # noqa: BLE001 - 已关就忽略
                    pass
            done.set()

    def watchdog() -> None:
        if not done.wait(180):
            print("[verify_pywebview] 超时（180s）", flush=True)
            os._exit(3)

    threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=watchdog, daemon=True).start()
    t0 = time.time()
    host.start(gui=None)  # 阻塞到所有窗口关掉
    done.wait(10)
    if wm is not None:
        wm.terminate()
    server.shutdown()

    failed = sum(1 for r in RESULTS if not r.get("ok"))
    skipped = sum(1 for r in RESULTS if r.get("skipped"))
    report = {
        "when": time.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed": round(time.time() - t0, 2),
        "results": RESULTS,
        "failed": failed,
        "skipped": skipped,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(RESULTS) - failed - skipped}/{len(RESULTS) - skipped} passed, {skipped} skipped, {failed} failed", flush=True)
    return failed


if __name__ == "__main__":
    raise SystemExit(main())
