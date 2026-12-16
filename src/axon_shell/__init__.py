"""axon-shell —— 给 Axon 应用一层可复用的「桌面应用外观」。

它不是框架核心：`axon-gui` 只管通道与窗口基类，这个包只提供
「VSCode 那种观感」需要的两半——Python 侧的无边框窗口，以及前端皮肤。
"""

from .window import (
    AxonShellWindow,
    AxonWindow,
    ShellBinding,
    ShellWindow,
    WindowController,
    assets_dir,
)

__all__ = [
    "AxonShellWindow",
    "AxonWindow",
    "ShellBinding",
    "ShellWindow",
    "WindowController",
    "assets_dir",
]
__version__ = "0.5.0"

# 迁移 shim：0.5 起 WindowBridge 不再是公开类，导入时给出提示
def __getattr__(name: str):
    if name == "WindowBridge":
        import warnings

        warnings.warn(
            "axon_shell.WindowBridge 已从公开类移除（0.5）；"
            "新代码用 WindowController，窗口用 ShellWindow(host, ...) / AxonShellWindow(...)",
            DeprecationWarning,
            stacklevel=2,
        )
        return WindowController
    raise AttributeError(name)
