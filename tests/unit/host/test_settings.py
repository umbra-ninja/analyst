"""What a person reads when choosing a provider."""

import json
import unittest

from tests import package_loader  # noqa: F401
from tests.host_fakes import BackgroundTask, load_host_module, module


class TestProviderChoice(unittest.TestCase):
    def test_binary_ninja_settings_state_the_codex_read_limit(self):
        registered = {}

        class Settings:
            def register_group(self, *_args):
                pass

            def register_setting(self, key, properties):
                registered[key] = json.loads(properties)

        settings = load_host_module("host.settings", {
            "binaryninja": module(
                "binaryninja", Settings=Settings, BackgroundTaskThread=BackgroundTask
            ),
        })
        settings.register_settings()

        backend = registered["axioAnalyst.backend"]
        descriptions = dict(zip(backend["enum"], backend["enumDescriptions"]))
        self.assertIn(settings.CODEX_READ_LIMIT, descriptions["codex-cli"])
        self.assertIn("other files", settings.CODEX_READ_LIMIT)
        self.assertNotIn("files", descriptions["claude-code"])
