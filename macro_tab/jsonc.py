"""Tiny JSONC reader: JSON that may contain // and /* */ comments and trailing commas.

Pure Python, no dependencies (Blender's bundled Python may lack some standard modules).
"""
import json


def _strip(text):
    """Remove comments and trailing commas that are outside of string literals."""
    out = []
    i = 0
    n = len(text)
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] not in "\r\n":
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            if end < 0:
                raise ValueError("comment is not closed (missing */)")
            # keep line breaks so that error line numbers stay correct
            out.append("\n" * text.count("\n", i, end))
            i = end + 2
        else:
            out.append(ch)
            i += 1
    stripped = "".join(out)
    return _drop_trailing_commas(stripped)


def _drop_trailing_commas(text):
    out = []
    in_string = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
        elif ch == ",":
            j = i + 1
            while j < n and text[j] in " \t\r\n":
                j += 1
            if j < n and text[j] in "]}":
                pass  # trailing comma: drop it
            else:
                out.append(ch)
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def loads(text):
    """Parse JSONC text. Raises ValueError (with line/column when known) on bad input."""
    if text.startswith("\ufeff"):
        text = text[1:]
    try:
        return json.loads(_strip(text))
    except json.JSONDecodeError as exc:
        raise ValueError(f"line {exc.lineno}, column {exc.colno}: {exc.msg}") from None
