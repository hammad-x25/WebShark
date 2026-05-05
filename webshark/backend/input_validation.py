from __future__ import annotations

from backend.config import (
    DEFAULT_SESSION_NAME,
    MAX_CAPTURE_FILTER_LENGTH,
    MAX_DISPLAY_FILTER_LENGTH,
    MAX_SESSION_NAME_LENGTH,
)


def validate_session_name(value: str | None) -> str:
    text = str(value or "").strip()
    if not text:
        return DEFAULT_SESSION_NAME
    _ensure_printable(text, "Session name")
    if len(text) > MAX_SESSION_NAME_LENGTH:
        raise ValueError(f"Session name must be {MAX_SESSION_NAME_LENGTH} characters or less")
    return text


def validate_capture_filter(value: str | None) -> str:
    text = str(value or "").strip()
    if not text:
        return ""

    _ensure_printable(text, "Capture filter")
    if len(text) > MAX_CAPTURE_FILTER_LENGTH:
        raise ValueError(f"Capture filter must be {MAX_CAPTURE_FILTER_LENGTH} characters or less")
    _ensure_balanced(text, "Capture filter")
    return text


def validate_display_filter(value: str | None) -> str:
    text = str(value or "").strip()
    if not text:
        return ""

    _ensure_printable(text, "Display filter")
    if len(text) > MAX_DISPLAY_FILTER_LENGTH:
        raise ValueError(f"Display filter must be {MAX_DISPLAY_FILTER_LENGTH} characters or less")
    _ensure_balanced(text, "Display filter")
    return text


def _ensure_printable(value: str, label: str) -> None:
    for char in value:
        codepoint = ord(char)
        if codepoint < 32 or codepoint == 127:
            raise ValueError(f"{label} contains unsupported control characters")


def _ensure_balanced(value: str, label: str) -> None:
    stack: list[str] = []
    pairs = {")": "(", "]": "[", "}": "{"}
    quote_state: str | None = None

    for char in value:
        if char in {"'", '"'}:
            if quote_state == char:
                quote_state = None
            elif quote_state is None:
                quote_state = char
            continue

        if quote_state is not None:
            continue

        if char in {"(", "[", "{"}:
            stack.append(char)
        elif char in pairs:
            if not stack or stack[-1] != pairs[char]:
                raise ValueError(f"{label} has mismatched brackets or parentheses")
            stack.pop()

    if quote_state is not None:
        raise ValueError(f"{label} has an unclosed quote")
    if stack:
        raise ValueError(f"{label} has unclosed brackets or parentheses")
