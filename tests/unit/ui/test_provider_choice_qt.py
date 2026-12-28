"""Optional native Qt tests of provider choice; opt in with AXIO_QT_TESTS=1."""

import os
import unittest

from tests import package_loader  # noqa: F401
from tests.host_fakes import load_sidebar_view


@unittest.skipUnless(os.environ.get("AXIO_QT_TESTS") == "1", "native Qt tests require explicit opt-in")
class TestProviderChoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6 import QtWidgets

        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        cls.view_module, cls.settings = load_sidebar_view()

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
