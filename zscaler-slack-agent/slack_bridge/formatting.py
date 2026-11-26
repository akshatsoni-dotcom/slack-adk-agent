"""Converts the agent's Markdown into Slack's own text format, "mrkdwn".

The agent writes standard Markdown, so the same agent looks right in `adk web`,
in the terminal, or in any other channel. Slack uses a different syntax, so
the bridge converts at the edge:

    Markdown            Slack mrkdwn
    ## Heading      ->  *Heading*
    **bold**        ->  *bold*
    *italic*        ->  _italic_
    [text](url)     ->  <url|text>
    - item / * item ->  • item
    | table |       ->  wrapped in a ``` code block (Slack has no tables)
"""

import re

_FENCE = re.compile(r"```[a-zA-Z0-9_-]*\n?(.*?)```", re.DOTALL)
_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")
_ITALIC = re.compile(r"(?<![*\w])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![*\w])")
_HEADING = re.compile(r"^#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)
_BULLET = re.compile(r"^([ \t]*)[-*+][ \t]+", re.MULTILINE)

SLACK_CHUNK_LIMIT = 3500  # stay well under Slack's per-message display limit


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _wrap_tables(text: str) -> str:
    """Wraps runs of Markdown table lines in a code block."""
    out, table = [], []
    for line in text.split("\n"):
        if line.strip().startswith("|"):
            table.append(line)
            continue
        if table:
            out.append("```\n" + "\n".join(table) + "\n```")
            table = []
        out.append(line)
    if table:
        out.append("```\n" + "\n".join(table) + "\n```")
    return "\n".join(out)


def _convert_prose(text: str) -> str:
    text = _escape(_wrap_tables(text))
    # Tables were just wrapped in fences, so protect those too.
    blocks: list[str] = []

    def stash(m: re.Match) -> str:
        blocks.append(m.group(0))
        return f"\x00{len(blocks) - 1}\x00"

    text = _FENCE.sub(stash, text)
    text = _LINK.sub(lambda m: f"<{m.group(2)}|{m.group(1)}>", text)
    text = _HEADING.sub(lambda m: f"\x01{m.group(1)}\x01", text)
    text = _BOLD.sub(lambda m: f"\x01{m.group(1) or m.group(2)}\x01", text)
    text = _BULLET.sub(lambda m: f"{m.group(1)}• ", text)
    text = _ITALIC.sub(lambda m: f"_{m.group(1)}_", text)
    # "## **Title**" produces nested markers; collapse them into one bold run.
    text = re.sub("\x01+", "\x01", text).replace("\x01", "*")
    return re.sub(r"\x00(\d+)\x00", lambda m: blocks[int(m.group(1))], text)


def markdown_to_slack(markdown: str) -> str:
    """Converts Markdown to Slack mrkdwn, leaving code blocks untouched."""
    parts, last = [], 0
    for m in _FENCE.finditer(markdown):
        parts.append(_convert_prose(markdown[last : m.start()]))
        parts.append("```\n" + _escape(m.group(1).rstrip("\n")) + "\n```")
        last = m.end()
    parts.append(_convert_prose(markdown[last:]))
    return "".join(parts).strip()


def split_for_slack(text: str, limit: int = SLACK_CHUNK_LIMIT) -> list[str]:
    """Splits a long message on paragraph breaks, never inside a code block."""
    paragraphs, current, in_code = [], [], False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
        current.append(line)
        if not in_code and line.strip() == "":
            paragraphs.append("\n".join(current))
            current = []
    if current:
        paragraphs.append("\n".join(current))

    chunks, chunk = [], ""
    for para in paragraphs:
        if chunk and len(chunk) + len(para) + 1 > limit:
            chunks.append(chunk.rstrip())
            chunk = ""
        chunk += para + "\n"
    if chunk.strip():
        chunks.append(chunk.rstrip())
    return chunks or [""]
