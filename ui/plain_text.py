"""Show text that is not our own letter by letter.

Function names, paths, model names and error messages come from the analysed
binary or another program. Qt guesses whether a label or a tooltip holds rich
text, and an ``<img>`` in a function name would then open a file.
"""

import html

from PySide6 import QtCore, QtWidgets


def literal_tooltip(text: str) -> str:
    """Escaped rich text, because a tooltip cannot be told to be plain."""
    if not text:
        return ""
    return f'<span style="white-space: pre-wrap">{html.escape(text)}</span>'


def literal_button_text(text: str) -> str:
    """A button drops a single ``&`` and underlines the next letter."""
    return text.replace("&", "&&")


class PlainLabel(QtWidgets.QLabel):
    """The only label class in this plugin; it never guesses the format."""

    def __init__(self, text: str = "", parent: QtWidgets.QWidget | None = None):
        super().__init__(parent)
        self.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        self.setText(text)

    def setToolTip(self, text: str) -> None:
        super().setToolTip(literal_tooltip(text))
