"""Optional native Qt regression tests; opt in with AXIO_QT_TESTS=1."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests import package_loader  # noqa: F401


@unittest.skipUnless(os.environ.get("AXIO_QT_TESTS") == "1", "native Qt tests require explicit opt-in")
class TestNativeTranscript(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6 import QtWidgets
        from axio_analyst.ui.transcript import Transcript
        cls.QtWidgets = QtWidgets
        cls.Transcript = Transcript
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def setUp(self):
        self.browser = self.QtWidgets.QTextBrowser()
        self.transcript = self.Transcript(self.browser)

    def tearDown(self):
        self.browser.deleteLater()
        self.app.processEvents()

    def test_many_chunks_do_not_rebuild_markdown_and_stay_before_footer(self):
        self.transcript.start_response("model-footer")
        with patch.object(self.transcript, "render", wraps=self.transcript.render) as render:
            for _ in range(256):
                self.assertTrue(self.transcript.stream("part🙂\n"))
            render.assert_not_called()
        text = self.browser.toPlainText()
        self.assertEqual(text.count("part🙂"), 256)
        self.assertNotIn("Receiving response", text)
        self.assertTrue(text.endswith("model-footer"))
        self.assertEqual(self.transcript.snapshot()[0].body, "part🙂\n" * 256)

    def test_live_preview_cap_keeps_complete_text_for_snapshot_and_cancellation(self):
        source = "0123456789abcdef"
        self.transcript.start_response("footer")
        with patch("axio_analyst.ui.transcript.MAX_LIVE_RESPONSE_CHARS", 8):
            self.transcript.stream(source)
            preview = self.browser.toPlainText()
            self.assertIn("01234567", preview)
            self.assertNotIn("89abcdef", preview)
            self.assertIn("Live preview limited", preview)
            self.transcript.stream("more")
            self.assertEqual(self.browser.toPlainText(), preview)
        self.assertEqual(self.transcript.snapshot()[0].body, source + "more")
        self.transcript.cancel()
        self.assertIn(source + "more", self.browser.toPlainText())
        self.assertNotIn("Live preview limited", self.browser.toPlainText())

    def test_near_limit_chunk_stream_keeps_a_bounded_preview_and_exact_snapshot(self):
        self.transcript.start_response("footer")
        with patch("axio_analyst.ui.transcript.MAX_LIVE_RESPONSE_CHARS", 16), \
                patch.object(self.transcript, "render", wraps=self.transcript.render) as render:
            for _ in range(15_625):
                self.transcript.stream("x" * 512)
            render.assert_not_called()
        self.assertLess(len(self.browser.toPlainText()), 200)
        self.assertEqual(self.transcript.messages[0].body, "")
        self.assertEqual(self.transcript.snapshot()[0].body, "x" * 8_000_000)
        self.transcript.complete("Canonical response", "usage")
        self.assertEqual(self.transcript.snapshot()[0].body, "Canonical response")

    def test_html_and_incomplete_markdown_are_literal_until_completion(self):
        self.transcript.start_response("footer")
        source = "**bold** <img src=x onerror=bad()> <script>bad()</script>"
        self.transcript.stream(source)
        self.assertIn(source, self.browser.toPlainText())
        self.transcript.complete(source, "footer")
        self.assertIn("<img src=x onerror=bad()>", self.browser.toPlainText())
        self.assertIn("<script>bad()</script>", self.browser.toPlainText())
        self.assertNotIn("<img src=\"x\"", self.browser.toHtml())

    def test_completion_replaces_stream_with_canonical_result_once(self):
        self.transcript.start_response("footer")
        self.transcript.stream("draft")
        with patch.object(self.transcript, "render", wraps=self.transcript.render) as render:
            self.transcript.complete("**Canonical answer**", "usage")
            render.assert_called_once()
        self.assertNotIn("draft", self.browser.toPlainText())
        self.assertIn("Canonical answer", self.browser.toPlainText())
        self.assertFalse(self.transcript.stream("late"))

    def test_cancel_and_failure_keep_partial_text_and_reject_late_stream(self):
        for terminal in ("cancel", "fail"):
            with self.subTest(terminal=terminal):
                self.transcript.reset()
                self.transcript.start_response("footer")
                self.transcript.stream("partial")
                with patch.object(self.transcript, "render", wraps=self.transcript.render) as render:
                    if terminal == "cancel":
                        self.transcript.cancel()
                    else:
                        self.transcript.fail("diagnostic")
                    render.assert_called_once()
                self.assertIn("partial", self.browser.toPlainText())
                self.assertFalse(self.transcript.stream("late"))

    def test_reset_discards_stream_range_and_old_content(self):
        self.transcript.start_response("footer")
        self.transcript.stream("old")
        self.transcript.reset()
        self.assertFalse(self.transcript.stream("late"))
        self.assertEqual(self.browser.toPlainText(), "")
        self.transcript.start_response("new-footer")
        self.transcript.stream("new")
        self.assertNotIn("old", self.browser.toPlainText())
        self.assertTrue(self.browser.toPlainText().endswith("new-footer"))

    def test_stream_filters_controls_without_escaping_code(self):
        self.transcript.start_response("footer")
        self.transcript.stream("a\x00")
        self.transcript.stream("< > &&\x07\n\tb")
        self.assertIn("a< > &&\n\tb", self.browser.toPlainText())
        self.assertNotIn("\x00", self.browser.toPlainText())
        self.assertNotIn("&lt;", self.browser.toPlainText())

    def test_completion_without_active_response_renders_once(self):
        with patch.object(self.transcript, "render", wraps=self.transcript.render) as render:
            self.transcript.complete("answer", "usage")
            render.assert_called_once()
        self.assertEqual(len(self.transcript.messages), 1)

    def _recording_transcript(self):
        """A transcript whose browser records every resource Qt asks for."""
        requests = []

        class RecordingBrowser(self.QtWidgets.QTextBrowser):
            def loadResource(self, kind, name):
                requests.append(name.toString())
                return super().loadResource(kind, name)

        browser = RecordingBrowser()
        browser.resize(400, 300)
        self.addCleanup(browser.deleteLater)
        return self.Transcript(browser), requests

    def _red_picture(self):
        from PySide6 import QtGui

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "red.png"
        image = QtGui.QImage(40, 40, QtGui.QImage.Format.Format_RGB32)
        image.fill(QtGui.QColor(255, 0, 0))
        self.assertTrue(image.save(str(path)))
        return path

    @staticmethod
    def _shows_red(browser):
        image = browser.grab().toImage()
        return any(
            image.pixelColor(x, y).getRgb()[:3] == (255, 0, 0)
            for x in range(0, image.width(), 4)
            for y in range(0, image.height(), 4)
        )

    def test_pictures_in_an_answer_load_nothing(self):
        import base64

        picture = self._red_picture()
        encoded = base64.b64encode(picture.read_bytes()).decode("ascii")
        for source in (
            "http://127.0.0.1:9/picture.png",
            "https://127.0.0.1:9/picture.png",
            picture.as_uri(),
            str(picture),
            "picture.png",
            "//127.0.0.1/share/picture.png",
            "file://127.0.0.1/share/picture.png",
            r"\\\\127.0.0.1\share\picture.png",
            f"data:image/png;base64,{encoded}",
            "qrc:/qt-project.org/styles/commonstyle/images/file-16.png",
        ):
            with self.subTest(source=source[:40]):
                transcript, requests = self._recording_transcript()
                transcript.start_response("footer")
                transcript.stream(f"before ![chart]({source}) after")
                transcript.complete(f"before ![chart]({source}) after", "footer")
                self.assertFalse(self._shows_red(transcript.browser))
                self.assertEqual(requests, [])
                self.assertIn(
                    "before [picture not loaded: chart] after",
                    transcript.browser.toPlainText(),
                )

    def test_pictures_load_nothing_anywhere_in_the_conversation(self):
        from axio_analyst.application.conversations import ConversationMessage

        picture = self._red_picture()
        body = (
            f"![one]({picture})![one]({picture})\n\n- ![list]({picture})\n\n"
            f"| a | b |\n| --- | --- |\n| ![cell]({picture}) | text |\n\n"
            f"[![linked]({picture})](https://example.com/)\n\n![named][ref]\n\n"
            f"![]({picture})\n\n[ref]: {picture}\n"
        )

        def cancelled(transcript):
            transcript.start_response("footer")
            transcript.stream(body)
            transcript.cancel()

        def failed(transcript):
            transcript.start_response("footer")
            transcript.stream(body)
            transcript.fail(body)

        for name, show in (
            ("appended", lambda transcript: transcript.append("You", body)),
            ("completed", lambda transcript: transcript.complete(body, "footer")),
            ("restored", lambda transcript: transcript.load(
                (ConversationMessage(role="Axio Analyst", body=body),)
            )),
            ("cancelled", cancelled),
            ("failed", failed),
        ):
            with self.subTest(path=name):
                transcript, requests = self._recording_transcript()
                show(transcript)
                self.assertFalse(self._shows_red(transcript.browser))
                self.assertEqual(requests, [])
                text = transcript.browser.toPlainText()
                for label in ("one", "list", "cell", "linked", "named"):
                    self.assertIn(f"[picture not loaded: {label}]", text)
                self.assertNotIn("\ufffc", text)
                self.assertIn(str(picture), transcript.snapshot()[0].body)

    def _document_changes(self, body):
        """How often the hidden document reports a change while it is prepared."""
        from PySide6 import QtGui

        changes = []

        class CountingDocument(QtGui.QTextDocument):
            def __init__(self):
                super().__init__()
                self.contentsChanged.connect(lambda: changes.append(1))

        self.transcript.reset()
        with patch("axio_analyst.ui.transcript.QtGui.QTextDocument", CountingDocument):
            self.transcript.append("You", body)
        return len(changes)

    def test_many_pictures_are_replaced_in_one_change(self):
        # One change per picture takes minutes on the UI thread.
        few = self._document_changes("![a](b.png) " * 2)
        many = self._document_changes("![a](b.png) " * 300)
        self.assertEqual(self.browser.toPlainText().count("[picture not loaded: a]"), 300)
        self.assertGreater(few, 0)
        self.assertEqual(many, few)

    @staticmethod
    def _links_and_tooltips(browser):
        found = []
        block = browser.document().begin()
        while block.isValid():
            iterator = block.begin()
            while not iterator.atEnd():
                form = iterator.fragment().charFormat()
                if form.isAnchor() or form.anchorHref() or form.toolTip():
                    found.append((
                        iterator.fragment().text(), form.anchorHref(), form.toolTip()
                    ))
                iterator += 1
            block = block.next()
        return found

    def test_only_our_own_address_links_can_be_clicked(self):
        body = (
            "Misleading [0x401000](axio://address/402000), "
            "[**bold** page](https://example.com/ \"<b>title</b>\"), "
            "https://example.com/bare and [named][ref].\n\n"
            "| a |\n| --- |\n| [cell](axio://address/403000) |\n\n"
            "[ref]: axio://address/404000 'title'\n"
        )
        self.transcript.append("Axio Analyst", body, evidence=(0x401000,))
        text = self.browser.toPlainText()
        self.assertIn("Misleading 0x401000, bold page, ", text)
        self.assertIn("https://example.com/bare and named.", text)
        self.assertIn("cell", text)
        self.assertEqual(
            self._links_and_tooltips(self.browser),
            [("0x401000", "axio://address/401000", "")],
        )

    def _click(self, browser, word):
        """Click the last place that shows the word; the widget stays hidden."""
        from PySide6 import QtCore, QtGui

        cursor = browser.textCursor()
        cursor.movePosition(QtGui.QTextCursor.MoveOperation.End)
        cursor = browser.document().find(
            word, cursor, QtGui.QTextDocument.FindFlag.FindBackward
        )
        cursor.setPosition(cursor.selectionStart() + 1)
        point = QtCore.QPointF(browser.cursorRect(cursor).center())
        left, none = QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.MouseButton.NoButton
        for kind, held in ((QtCore.QEvent.Type.MouseButtonPress, left),
                           (QtCore.QEvent.Type.MouseButtonRelease, none)):
            self.app.sendEvent(browser.viewport(), QtGui.QMouseEvent(
                kind, point, point, left, held, QtCore.Qt.KeyboardModifier.NoModifier,
            ))

    def test_a_click_follows_our_own_address_only(self):
        clicked = []
        self.browser.setOpenLinks(False)
        self.browser.resize(600, 300)
        self.browser.anchorClicked.connect(lambda url: clicked.append(url.toString()))
        self.transcript.append(
            "Axio Analyst", "See [this place](axio://address/402000).",
            evidence=(0x401000,),
        )
        self.browser.grab()  # Lays out a widget that is never shown.
        self._click(self.browser, "place")
        self.assertEqual(clicked, [])
        self._click(self.browser, "0x401000")
        self.assertEqual(clicked, ["axio://address/401000"])

    def test_many_links_are_removed_in_one_change(self):
        few = self._document_changes("[a](https://b.c/) " * 2)
        many = self._document_changes("[a](https://b.c/) " * 300)
        self.assertEqual(self._links_and_tooltips(self.browser), [])
        self.assertEqual(many, few)

    def test_error_text_is_shown_letter_by_letter(self):
        for detail in (
            "could not read <b>x</b> &lt; &amp; a && b",
            "no HLIL for __init__ or *ptr or `tick` or ~~gone~~",
            "# not a title",
            "1. not a list",
            "- not a list",
            "    indented",
            "see [this](https://example.com/) or https://example.com/ or www.example.com",
            r"C:\\folder\*\_x_",
            "| a | b |\n| --- | --- |\n| 1 | 2 |",
            "first line\nsecond line\n\nthird line\\",
        ):
            with self.subTest(detail=detail):
                transcript, requests = self._recording_transcript()
                transcript.start_response("")
                transcript.fail(detail)
                shown = transcript.browser.toPlainText().replace("\xa0", " ")
                expected = detail.replace("\n\n", "\n")
                self.assertEqual(shown, f"Request failed\n{expected}")
                transcript.start_response("")
                transcript.stream("partial")
                transcript.fail(detail)
                shown = transcript.browser.toPlainText().replace("\xa0", " ")
                self.assertTrue(shown.endswith(f"Request failed: {expected}"), shown)
                self.assertEqual(requests, [])

    def test_the_stand_in_answer_shows_no_picture(self):
        from tests.integration.test_stand_in import load_stand_in

        transcript, requests = self._recording_transcript()
        transcript.complete(load_stand_in().answer(""), "footer")
        self.assertFalse(self._shows_red(transcript.browser))
        self.assertEqual(requests, [])
        for label in ("local file", "data address", "web address"):
            self.assertIn(
                f"[picture not loaded: {label}]", transcript.browser.toPlainText()
            )

    def test_the_rest_of_the_markdown_is_kept(self):
        from PySide6 import QtGui
        from axio_analyst.ui.transcript import MARKDOWN_FEATURES

        body = (
            "# Title\n\n**bold** and `code` and *slanted* ~~gone~~\n\n"
            "1. one\n2. two\n   - nested\n\n> quote\n\n"
            "```c\nif (a < b && b > 0) { return 1; }\n```\n\n"
            "| a | b |\n| --- | --- |\n| 1 | 2 |\n\nlast line"
        )
        expected = self.QtWidgets.QTextBrowser()
        self.addCleanup(expected.deleteLater)
        cursor = expected.textCursor()
        cursor.insertText("Axio Analyst")
        cursor.insertBlock()
        start = cursor.position()
        cursor.insertMarkdown(body, MARKDOWN_FEATURES)
        self.Transcript(expected)._relax_code_blocks(
            start, cursor.position(), expected.palette()
        )

        self.transcript.complete(body, "")

        def shape(browser):
            document = browser.document()
            shapes = []
            block = document.begin()
            while block.isValid():
                iterator = block.begin()
                fragments = []
                while not iterator.atEnd():
                    fragment = iterator.fragment()
                    form = fragment.charFormat()
                    fragments.append((
                        fragment.text(), form.anchorHref(), form.fontWeight(),
                        form.fontFixedPitch(), form.fontItalic(),
                    ))
                    iterator += 1
                form = block.blockFormat()
                shapes.append((
                    fragments, form.headingLevel(), form.leftMargin(),
                    form.nonBreakableLines(),
                    block.textList().itemNumber(block) if block.textList() else None,
                    QtGui.QTextCursor(block).currentTable() is not None,
                ))
                block = block.next()
            # The first line is the speaker, which the transcript styles itself.
            return shapes[1:]

        self.assertEqual(shape(self.browser), shape(expected))
