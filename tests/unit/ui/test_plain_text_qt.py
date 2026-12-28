"""Optional native Qt tests of names, paths and errors; opt in with AXIO_QT_TESTS=1."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

from tests import package_loader  # noqa: F401
from tests.host_fakes import load_sidebar_view


@unittest.skipUnless(os.environ.get("AXIO_QT_TESTS") == "1", "native Qt tests require explicit opt-in")
class TestForeignText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6 import QtCore, QtGui, QtWidgets

        cls.QtCore, cls.QtGui, cls.QtWidgets = QtCore, QtGui, QtWidgets
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        cls.view_module, _settings = load_sidebar_view()

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        picture = Path(directory.name) / "red.png"
        image = self.QtGui.QImage(40, 40, self.QtGui.QImage.Format.Format_RGB32)
        image.fill(self.QtGui.QColor(255, 0, 0))
        self.assertTrue(image.save(str(picture)))
        self.names = (
            f'<img src="{picture.as_uri()}">',
            f'<img src="{picture}">',
            "<b>x</b>",
            "operator&&",
            "a &lt; b  c",
        )

    def _view(self):
        view = self.view_module.SidebarView()
        self.addCleanup(view.deleteLater)
        view.resize(1400, 700)
        return view

    def _shows_red(self, widget):
        image = widget.grab().toImage()
        return any(
            image.pixelColor(x, y).getRgb()[:3] == (255, 0, 0)
            for x in range(0, image.width(), 4)
            for y in range(0, image.height(), 4)
        )

    def _fill(self, view, text):
        """Put the text everywhere a name, path, model or error can end up."""
        from axio_analyst.ui.progress import RequestProgress

        view.set_scope(text, text, text, True)
        view.set_context_snapshot(text, text)
        progress = RequestProgress(
            view.progress_bar, view.status_line.message, view.status_line.elapsed,
            lambda: True, view,
        )
        for show in (progress.begin, lambda value: progress.update(value, 20),
                     progress.finish, view.status_line.message.setText):
            show(text)
        page = view.settings_page
        page.codex_executable.setText(text)
        for section in (page.harness_section, page.limits_section, page.history_section):
            section.set_summary(text)
        page.replace_ollama_models([text])
        page.set_status(text)

    def test_no_place_reads_foreign_text_as_rich_text(self):
        for name in self.names:
            with self.subTest(name=name):
                view = self._view()
                self._fill(view, name)
                for page in range(view.pages.count()):
                    view.pages.setCurrentIndex(page)
                    self.assertFalse(self._shows_red(view))
                guessing = {
                    label.text() for label in view.findChildren(self.QtWidgets.QLabel)
                    if label.textFormat() != self.QtCore.Qt.TextFormat.PlainText
                }
                # Qt makes the labels of form rows itself, from our fixed words.
                self.assertEqual(guessing, {
                    "Provider", "Model", "Reasoning", "Claude Code", "Codex",
                    "Ollama", "Timeout", "Total context",
                })

    def test_names_are_shown_letter_by_letter(self):
        for name in self.names:
            with self.subTest(name=name):
                view = self._view()
                self._fill(view, name)
                self.assertEqual(view.context_name.full_text(), name)
                self.assertEqual(view.suggestions.detail.text(), name)
                self.assertEqual(view.settings_page.status_label.text(), name)
                self.assertEqual(view.context_preview.toPlainText(), name)
                self.assertEqual(view.prompt.placeholderText(), f"Ask about {name}...")
                self.assertEqual(view.settings_page.model_combo.itemText(0), name)

    def test_the_context_button_shows_ampersands(self):
        view = self._view()
        view.set_scope("operator&&", "0x1000", "", True)
        # In a button, Qt draws "&&" as one "&" and a single "&" as nothing.
        self.assertEqual(view.context_button.text(), "operator&&&&")
        view.callers_context.setChecked(True)
        view.refresh_scope_disclosure()
        self.assertEqual(view.context_button.text(), "operator&&&& +1")

    def test_tooltips_show_foreign_text_literally(self):
        for name in self.names:
            with self.subTest(name=name):
                view = self._view()
                self._fill(view, name)
                narrow = self.view_module.ElidingLabel()
                self.addCleanup(narrow.deleteLater)
                narrow.resize(10, 20)
                narrow.setText(name)
                for widget in (narrow, view.context_detail,
                               view.settings_page.harness_section.summary):
                    self.assertTrue(self.QtGui.Qt.mightBeRichText(widget.toolTip()))
                    # Qt draws a tooltip with a label that guesses the format.
                    tip = self.QtWidgets.QLabel(widget.toolTip())
                    self.addCleanup(tip.deleteLater)
                    tip.resize(tip.sizeHint())
                    self.assertFalse(self._shows_red(tip))
                    document = self.QtGui.QTextDocument()
                    document.setHtml(widget.toolTip())
                    self.assertEqual(document.toPlainText(), name)

    def test_the_shown_keys_send_the_question(self):
        view = self._view()
        shown = view.shortcut_hint.text()
        self.assertEqual(shown, "⌘↵" if sys.platform == "darwin" else "Ctrl+Enter")
        self.assertEqual(view.ask_button.toolTip(), f"Send question ({shown})")

        sent = []
        view.askRequested.connect(lambda: sent.append(True))
        keys = self.QtGui.QKeySequence(
            shown, self.QtGui.QKeySequence.SequenceFormat.NativeText
        )[0]
        self.assertTrue(self._press(view.prompt, keys.key(), keys.keyboardModifiers()))
        self.assertEqual(sent, [True])

        # On a Mac this is the key labelled "control"; it does not send.
        self._press(
            view.prompt, keys.key(), self.QtCore.Qt.KeyboardModifier.MetaModifier
        )
        self._press(view.prompt, keys.key(), self.QtCore.Qt.KeyboardModifier.NoModifier)
        self.assertEqual(sent, [True])

    def _press(self, widget, key, modifiers):
        event = self.QtGui.QKeyEvent(self.QtCore.QEvent.Type.KeyPress, key, modifiers)
        return self.QtWidgets.QApplication.sendEvent(widget, event)
