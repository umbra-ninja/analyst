"""Optional native Qt tests of provider choice; opt in with AXIO_QT_TESTS=1."""

import os
import unittest

from tests import package_loader  # noqa: F401
from tests.host_fakes import load_host_module, module


@unittest.skipUnless(os.environ.get("AXIO_QT_TESTS") == "1", "native Qt tests require explicit opt-in")
class TestProviderChoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6 import QtWidgets
        import axio_analyst.ui.branding  # noqa: F401

        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        values = {"axioAnalyst.backend": "claude-code"}

        class Settings:
            def get_string(self, key):
                return values.get(key, "")

            def get_integer(self, _key):
                return 1000

            def get_bool(self, _key):
                return False

        cls.settings = load_host_module(
            "host.settings", {"binaryninja": module("binaryninja", Settings=Settings)}
        )
        stubs = {"axio_analyst.host.settings": cls.settings}
        stubs["axio_analyst.ui.settings_page"] = load_host_module(
            "ui.settings_page", stubs
        )
        cls.view_module = load_host_module("ui.sidebar_view", stubs)

    def setUp(self):
        self.view = self.view_module.SidebarView()
        self.addCleanup(self.view.deleteLater)

    def test_settings_page_warns_only_while_codex_is_selected(self):
        page = self.view.settings_page
        for backend, warned in (
            ("claude-code", False), ("codex-cli", True), ("ollama-cloud", False),
        ):
            with self.subTest(backend=backend):
                page.provider_combo.setCurrentIndex(page.provider_combo.findData(backend))
                self.assertEqual(not page.codex_note.isHidden(), warned)
        self.assertEqual(page.codex_note.text(), self.settings.CODEX_READ_LIMIT)

    def test_compare_menu_explains_the_codex_limit(self):
        self.assertTrue(self.view.compare_menu.toolTipsVisible())
        tips = {
            action.data(): action.toolTip()
            for action in self.view.comparison_group.actions()
        }
        self.assertEqual(tips["codex-cli"], self.settings.CODEX_READ_LIMIT)
        self.assertNotEqual(tips["claude-code"], self.settings.CODEX_READ_LIMIT)
