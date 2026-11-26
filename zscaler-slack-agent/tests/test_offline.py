"""Fast offline tests: no Gemini, Slack or network calls.

    python -m pytest -q
"""

from google.adk.models import LlmRequest
from google.genai import types

from slack_bridge.formatting import markdown_to_slack, split_for_slack
from tech_scout.callbacks import block_secrets
from tech_scout.tools.scoring import score_options


# --- score_options -----------------------------------------------------------
def test_scoring_ranks_and_normalises_weights():
    result = score_options(
        options=["Envoy", "HAProxy"],
        criteria=["Performance", "Extensibility"],
        weights=[1, 3],
        scores=[[4, 5], [5, 3]],
    )
    assert result["status"] == "success"
    assert result["ranking"] == ["Envoy", "HAProxy"]
    assert result["weighted_scores"] == {"Envoy": 4.75, "HAProxy": 3.5}
    assert "Weighted score /5" in result["table"]
    assert result["close_call"] is False


def test_scoring_flags_close_calls():
    result = score_options(["A", "B"], ["X"], [1], [[4], [4]])
    assert result["close_call"] is True


def test_scoring_rejects_bad_shapes_with_helpful_message():
    result = score_options(["A", "B"], ["X", "Y"], [1], [[4, 4], [3, 3]])
    assert result["status"] == "error"
    assert "weights" in result["message"]
    assert score_options(["A", "B"], ["X"], [1], [[9], [3]])["status"] == "error"


# --- secrets guardrail ---------------------------------------------------------
def _request(text: str) -> LlmRequest:
    return LlmRequest(contents=[types.Content(role="user", parts=[types.Part(text=text)])])


def test_guardrail_blocks_credentials():
    response = block_secrets(None, _request("compare these, my key is AKIAABCDEFGHIJKLMNOP"))
    assert response is not None and "AWS access key" in response.content.parts[0].text


def test_guardrail_allows_normal_questions():
    assert block_secrets(None, _request("Envoy vs HAProxy?")) is None


# --- Slack formatting -----------------------------------------------------------
def test_markdown_to_slack():
    md = "## **Decision**\nUse **Envoy** and *test* it. See [docs](https://envoyproxy.io).\n- one\n* two"
    out = markdown_to_slack(md)
    assert out.splitlines()[0] == "*Decision*"
    assert "Use *Envoy* and _test_ it." in out
    assert "<https://envoyproxy.io|docs>" in out
    assert "• one" in out and "• two" in out


def test_code_blocks_are_untouched_and_tables_wrapped():
    md = "```\nA  **B**\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |"
    out = markdown_to_slack(md)
    assert "A  **B**" in out
    assert out.count("```") == 4


def test_split_never_breaks_code_blocks():
    text = "intro\n\n```\n" + "\n\n".join(["row"] * 50) + "\n```\n\noutro"
    chunks = split_for_slack(text, limit=60)
    assert all(c.count("```") % 2 == 0 for c in chunks)


def test_blank_lines_survive_headings():
    out = markdown_to_slack("## Title\n\nBody\n\n### Next\n```\nx\n```")
    assert out == "*Title*\n\nBody\n\n*Next*\n```\nx\n```"
