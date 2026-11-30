from bughound_agent import BugHoundAgent
from llm_client import MockClient


def test_workflow_runs_in_offline_mode_and_returns_shape():
    agent = BugHoundAgent(client=None)  # heuristic-only
    code = "def f():\n    print('hi')\n    return True\n"
    result = agent.run(code)

    assert isinstance(result, dict)
    assert "issues" in result
    assert "fixed_code" in result
    assert "risk" in result
    assert "logs" in result

    assert isinstance(result["issues"], list)
    assert isinstance(result["fixed_code"], str)
    assert isinstance(result["risk"], dict)
    assert isinstance(result["logs"], list)
    assert len(result["logs"]) > 0


def test_offline_mode_detects_print_issue():
    agent = BugHoundAgent(client=None)
    code = "def f():\n    print('hi')\n    return True\n"
    result = agent.run(code)

    assert any(issue.get("type") == "Code Quality" for issue in result["issues"])


def test_offline_mode_proposes_logging_fix_for_print():
    agent = BugHoundAgent(client=None)
    code = "def f():\n    print('hi')\n    return True\n"
    result = agent.run(code)

    fixed = result["fixed_code"]
    assert "logging" in fixed
    assert "logging.info(" in fixed


def test_mock_client_forces_llm_fallback_to_heuristics_for_analysis():
    # MockClient returns non-JSON for analyzer prompts, so agent should fall back.
    agent = BugHoundAgent(client=MockClient())
    code = "def f():\n    print('hi')\n    return True\n"
    result = agent.run(code)

    assert any(issue.get("type") == "Code Quality" for issue in result["issues"])
    # Ensure we logged the fallback path
    assert any("Falling back to heuristics" in entry.get("message", "") for entry in result["logs"])


class BrokenSyntaxClient:
    """Offline mock client that returns valid issues JSON but broken Python syntax for fixes."""

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        if "JSON" in system_prompt or "json" in system_prompt:
            return '[{"type": "Code Quality", "severity": "Low", "msg": "Replace print with logging."}]'
        return "def f(:\n    return True\n"  # Invalid Python syntax


def test_syntax_error_in_proposed_fix_blocks_autofix():
    agent = BugHoundAgent(client=BrokenSyntaxClient())
    code = "def f():\n    print('hi')\n    return True\n"
    result = agent.run(code)

    risk = result["risk"]
    assert risk["level"] == "high"
    assert risk["should_autofix"] is False
    assert any("SyntaxError" in reason for reason in risk["reasons"])
