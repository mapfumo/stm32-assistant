from __future__ import annotations

from pygments.lexers import CLexer, CppLexer, RustLexer
from pygments.token import Token
from PySide6.QtGui import QFont, QSyntaxHighlighter, QTextCharFormat


class CodeSyntaxHighlighter(QSyntaxHighlighter):
    def __init__(self, parent=None, language: str = "C"):
        super().__init__(parent)
        self.lexer = CLexer()
        self._formats = self._build_formats()
        self.set_language(language)

    def set_language(self, language: str) -> None:
        lexers = {
            "C": CLexer,
            "C++": CppLexer,
            "Rust": RustLexer,
        }
        self.lexer = lexers.get(language, CLexer)()
        self.rehighlight()

    def _build_formats(self) -> dict:
        formats = {}

        keyword_fmt = QTextCharFormat()
        keyword_fmt.setFontWeight(QFont.Weight.Bold)
        keyword_fmt.setForeground(self._color("#569cd6"))
        formats[Token.Keyword] = keyword_fmt

        type_fmt = QTextCharFormat()
        type_fmt.setForeground(self._color("#4ec9b0"))
        formats[Token.Keyword.Type] = type_fmt

        string_fmt = QTextCharFormat()
        string_fmt.setForeground(self._color("#ce9178"))
        formats[Token.String] = string_fmt
        formats[Token.String.Double] = string_fmt
        formats[Token.String.Single] = string_fmt

        comment_fmt = QTextCharFormat()
        comment_fmt.setForeground(self._color("#6a9955"))
        comment_fmt.setFontItalic(True)
        formats[Token.Comment] = comment_fmt
        formats[Token.Comment.Single] = comment_fmt
        formats[Token.Comment.Multiline] = comment_fmt

        number_fmt = QTextCharFormat()
        number_fmt.setForeground(self._color("#b5cea8"))
        formats[Token.Number] = number_fmt
        formats[Token.Number.Hex] = number_fmt

        func_fmt = QTextCharFormat()
        func_fmt.setForeground(self._color("#dcdcaa"))
        formats[Token.Name.Function] = func_fmt

        preproc_fmt = QTextCharFormat()
        preproc_fmt.setForeground(self._color("#c586c0"))
        formats[Token.Comment.Preproc] = preproc_fmt

        return formats

    def _color(self, hex_color: str):
        from PySide6.QtGui import QColor

        return QColor(hex_color)

    def highlightBlock(self, text: str) -> None:
        if not text:
            return

        for position, token_type, value in self.lexer.get_tokens_unprocessed(text):
            fmt = self._find_format(token_type)
            if fmt:
                self.setFormat(position, len(value), fmt)

    def _find_format(self, token_type) -> QTextCharFormat | None:
        t = token_type
        while t is not None:
            if t in self._formats:
                return self._formats[t]
            t = t.parent
        return None


CSyntaxHighlighter = CodeSyntaxHighlighter
