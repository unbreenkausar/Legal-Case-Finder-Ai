"""Snippets and keyword highlighting (HTML-safe)."""
import html
import re

from preprocess import stem

_WORD = re.compile(r"[A-Za-z]+")


def mark(text: str, stems: set[str]) -> str:
    """Escape text and wrap every word whose stem is in `stems` in <mark>."""
    out, last = [], 0
    for m in _WORD.finditer(text):
        if stem(m.group().lower()) in stems:
            out.append(html.escape(text[last:m.start()]))
            out.append(f"<mark>{html.escape(m.group())}</mark>")
            last = m.end()
    out.append(html.escape(text[last:]))
    return "".join(out)


def snippet(text: str, stems: set[str], width: int = 260) -> str:
    flat = " ".join(text.split())
    first = next((m.start() for m in _WORD.finditer(flat)
                  if stem(m.group().lower()) in stems), None)
    if first is None:
        return html.escape(flat[:width]) + ("…" if len(flat) > width else "")
    start = max(0, first - width // 3)
    if start > 0:
        sp = flat.find(" ", start)
        if 0 <= sp < first:
            start = sp + 1
    end = min(len(flat), start + width)
    return ("…" if start > 0 else "") + mark(flat[start:end], stems) + ("…" if end < len(flat) else "")
