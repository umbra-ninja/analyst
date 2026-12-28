"""Load actual host modules with small unavailable-host substitutes for unit tests."""

import importlib.util
import sys
import types
from unittest.mock import patch

from tests.package_loader import REPO_ROOT


def module(name, **attributes):
    value = types.ModuleType(name)
    value.__dict__.update(attributes)
    return value


class BackgroundTask:
    def __init__(self, *_args, **_kwargs):
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

    def start(self):
        pass


class Signal:
    def __init__(self, *_args):
        self.values = []

    def emit(self, *args):
        self.values.append(args)

    def connect(self, *_args):
        pass


class QObject:
    def __init__(self, *_args):
        pass


def load_host_module(relative, extra=None):
    stubs = {
        "binaryninja": module("binaryninja", BinaryView=object, Function=object,
                             BackgroundTaskThread=BackgroundTask, user_directory=lambda: ""),
        "binaryninja.mainthread": module("binaryninja.mainthread", execute_on_main_thread=lambda fn: fn()),
        "binaryninja.log": module("binaryninja.log", log_info=lambda *_: None,
                                 log_warn=lambda *_: None, log_error=lambda *_: None),
        "binaryninja.interaction": module("binaryninja.interaction", show_plain_text_report=lambda *_: None),
    }
    if extra:
        stubs.update(extra)
    name = f"axio_analyst.{relative}"
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / (relative.replace(".", "/") + ".py"))
    loaded = importlib.util.module_from_spec(spec)
    stubs[name] = loaded
    with patch.dict(sys.modules, stubs):
        spec.loader.exec_module(loaded)
    return loaded


def load_sidebar_view():
    """Load the real sidebar view and settings page over fake saved settings.

    Needs Qt. The modules are imported first because ``load_host_module``
    restores ``sys.modules`` when it is done.
    """
    import axio_analyst.ui.branding  # noqa: F401

    values = {"axioAnalyst.backend": "claude-code"}

    class Settings:
        def get_string(self, key):
            return values.get(key, "")

        def get_integer(self, _key):
            return 1000

        def get_bool(self, _key):
            return False

    settings = load_host_module(
        "host.settings", {"binaryninja": module("binaryninja", Settings=Settings)}
    )
    stubs = {"axio_analyst.host.settings": settings}
    stubs["axio_analyst.ui.settings_page"] = load_host_module("ui.settings_page", stubs)
    return load_host_module("ui.sidebar_view", stubs), settings
