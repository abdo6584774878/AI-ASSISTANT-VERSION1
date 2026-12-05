import pytest
import json
from assistant.tools.policy import PolicyContext, PolicyEngine


@pytest.fixture
def engine():
    return PolicyEngine()


def test_calculator_expression_allowed(engine):
    decision = engine.check(
        "calculator",
        {"expression": "2 + 5"},
        PolicyContext(),
    )

    assert decision.allowed is True


def test_datetime_without_arguments_allowed(engine):
    decision = engine.check(
        "datetime",
        {},
        PolicyContext(),
    )

    assert decision.allowed is True


def test_web_search_with_valid_query_allowed(engine):
    decision = engine.check(
        "web_search",
        {"query": "Python security"},
        PolicyContext(),
    )

    assert decision.allowed is True


def test_unknown_tool_denied(engine):
    decision = engine.check(
        "unknown_tool",
        {},
        PolicyContext(),
    )

    assert decision.allowed is False


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os')",
        "open('file.txt')",
        "2 + unknown",
        "x.y",
    ],
)
def test_unsafe_calculator_expression_denied(engine, expression):
    decision = engine.check(
        "calculator",
        {"expression": expression},
        PolicyContext(),
    )

    assert decision.allowed is False


def test_missing_calculator_argument_denied(engine):
    decision = engine.check("calculator", {}, PolicyContext())

    assert decision.allowed is False


def test_unexpected_argument_denied(engine):
    decision = engine.check(
        "datetime",
        {"unexpected": "value"},
        PolicyContext(),
    )

    assert decision.allowed is False


@pytest.mark.parametrize("query", ["", "   ", "x" * 301])
def test_invalid_web_search_query_denied(engine, query):
    decision = engine.check(
        "web_search",
        {"query": query},
        PolicyContext(),
    )

    assert decision.allowed is False


def test_call_limit_is_shared_within_context(engine):
    context = PolicyContext()

    for _ in range(20):
        decision = engine.check(
            "calculator",
            {"expression": "1 + 1"},
            context,
        )
        assert decision.allowed is True

    decision = engine.check(
        "calculator",
        {"expression": "1 + 1"},
        context,
    )

    assert decision.allowed is False
    assert "limit" in decision.reason.lower()


def test_new_context_has_independent_call_limit(engine):
    first_context = PolicyContext()
    second_context = PolicyContext()

    for _ in range(20):
        engine.check(
            "calculator",
            {"expression": "1 + 1"},
            first_context,
        )

    decision = engine.check(
        "calculator",
        {"expression": "1 + 1"},
        second_context,
    )

    assert decision.allowed is True


def test_rejects_unsupported_version(tmp_path):
    policy = {"version": 2, "tools": {}}
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(policy))

    with pytest.raises(ValueError):
        PolicyEngine(path)


def test_rejects_boolean_call_limit(tmp_path):
    policy = {
        "version": 1,
        "tools": {
            "calculator": {
                "allowed": True,
                "max_calls": True,
                "arguments": {},
            }
        },
    }
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(policy))

    with pytest.raises(ValueError):
        PolicyEngine(path)


def test_rejects_invalid_argument_type(tmp_path):
    policy = {
        "version": 1,
        "tools": {
            "calculator": {
                "allowed": True,
                "max_calls": 10,
                "arguments": {
                    "expression": {
                        "type": "arbitrary_code",
                        "required": True,
                    }
                },
            }
        },
    }
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(policy))

    with pytest.raises(ValueError):
        PolicyEngine(path)


def test_unknown_tool_is_denied():
    engine = PolicyEngine()
    decision = engine.check(
        "unknown_tool",
        {},
        PolicyContext(),
    )

    assert decision.allowed is False


def test_unexpected_argument_is_denied():
    engine = PolicyEngine()
    decision = engine.check(
        "datetime",
        {"command": "something"},
        PolicyContext(),
    )

    assert decision.allowed is False


def test_missing_required_argument_is_denied():
    engine = PolicyEngine()
    decision = engine.check(
        "calculator",
        {},
        PolicyContext(),
    )

    assert decision.allowed is False


def test_call_limit_is_enforced():
    engine = PolicyEngine()
    context = PolicyContext()

    for _ in range(20):
        decision = engine.check(
            "calculator",
            {"expression": "2 + 2"},
            context,
        )
        assert decision.allowed is True

    decision = engine.check(
        "calculator",
        {"expression": "2 + 2"},
        context,
    )

    assert decision.allowed is False


def test_call_limits_are_isolated_between_tasks():
    engine = PolicyEngine()

    context_a = PolicyContext()
    context_b = PolicyContext()

    for _ in range(20):
        decision = engine.check(
            "calculator",
            {"expression": "2 + 2"},
            context_a,
        )
        assert decision.allowed is True

    # Task A has exhausted its quota.
    assert not engine.check(
        "calculator",
        {"expression": "2 + 2"},
        context_a,
    ).allowed

    # Task B must have its own independent quota.
    assert engine.check(
        "calculator",
        {"expression": "2 + 2"},
        context_b,
    ).allowed


def test_quota_persists_across_tool_call_rounds():
    from assistant.tools.policy import PolicyContext, PolicyEngine

    engine = PolicyEngine()
    context = PolicyContext()

    # Calculator quota is 20 calls per request.
    for _ in range(20):
        decision = engine.check(
            "calculator",
            {"expression": "2+3"},
            context,
        )
        assert decision.allowed is True

    # The 21st call must be rejected.
    decision = engine.check(
        "calculator",
        {"expression": "2+3"},
        context,
    )

    assert decision.allowed is False
    assert context.call_counts["calculator"] == 20


def test_math_expression_rejects_nan():
    engine = PolicyEngine()
    context = PolicyContext()

    decision = engine.check(
        "calculator",
        {"expression": "1e999"},
        context,
    )

    assert decision.allowed is False


def test_math_expression_rejects_infinity():
    engine = PolicyEngine()
    context = PolicyContext()

    decision = engine.check(
        "calculator",
        {"expression": "1e999 + 1"},
        context,
    )

    assert decision.allowed is False


def test_math_expression_rejects_non_finite_float():
    engine = PolicyEngine()
    context = PolicyContext()

    decision = engine.check(
        "calculator",
        {"expression": "1e999"},
        context,
    )

    assert decision.allowed is False
    assert "finite" in decision.reason.lower()
