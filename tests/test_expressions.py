"""Typed, bounded expression contracts, independent of a YAML document."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from rulebreak.dsl.expressions import BOOL, INT, TypeSpec, parse_expression

MODE = TypeSpec("enum", ("idle", "ready"))
SYMBOLS = {"n": INT, "flag": BOOL, "mode": MODE}
ENV = {"n": 4, "flag": False, "mode": "ready"}


@pytest.mark.parametrize(
    "source,expected,result",
    [
        ("n + 4 - 5", INT, 3),
        ("not flag and n >= 4 or false", BOOL, True),
        ("'idle' != mode", BOOL, True),
        ('mode == "ready"', BOOL, True),
        ("mode", MODE, "ready"),
        ("'idle'", MODE, "idle"),
        ("-2147483648", INT, -2147483648),
        (False, BOOL, False),
        (2147483647, INT, 2147483647),
        ("0 < n <= 4", BOOL, True),
        ("1 < n < 0", BOOL, False),
        ("n != 3 and n > 1 and n >= 0", BOOL, True),
        ("true or n + 2147483647 == 0", BOOL, True),
        ("false and -(-2147483648) == 0", BOOL, False),
    ],
)
def test_values(source, expected, result):
    expr = parse_expression(source, SYMBOLS, expected)
    assert expr.kind == expected
    assert expr.evaluate(ENV) == result


@pytest.mark.parametrize(
    "source,expected",
    [
        ("n + flag", INT),
        ("flag and 1", BOOL),
        ("1 == true", BOOL),
        ("flag < true", BOOL),
        ("not 0", BOOL),
        ("n and n", BOOL),
        ("unknown", INT),
        ("'idle'", INT),
        ("mode == 'absent'", BOOL),
        ("n == 'ready'", BOOL),
        ("n", BOOL),
        ("true", INT),
        ("1 - false", INT),
        ("2147483648", INT),
        ("-2147483649", INT),
        ("a" * 1025, INT),
        ("(" * 50 + "n" + ")" * 50, INT),
        ("+".join(["1"] * 100), INT),
        ("n // 2", INT),
        ("n.__class__", BOOL),
        ("abs(n)", INT),
        ("[n]", INT),
        ("n if flag else 1", INT),
        ("n; n", INT),
        ("n # trailing", INT),
        ("", INT),
        ("n << 1", INT),
        ("mode == 'r' 'eady'", BOOL),
        ("0xF", INT),
        ("０", INT),
        ("true == 1", BOOL),
        ("n in [0]", BOOL),
    ],
)
def test_invalid_is_a_diagnostic(source, expected):
    with pytest.raises(ValueError):
        parse_expression(source, SYMBOLS, expected)


def test_canonical_key_and_static_references():
    first = parse_expression("mode == 'ready' and not flag", SYMBOLS, BOOL)
    alternate = parse_expression(' ( mode == "ready" ) and (not flag)', SYMBOLS, BOOL)
    assert first.key == alternate.key
    assert first.refs == {"mode", "flag"}
    assert hash(first.key) == hash(alternate.key)
    assert parse_expression(True, {}, BOOL).key != parse_expression(1, {}, INT).key


@pytest.mark.parametrize("source", ["2147483647 + 1 - 1", "-(-2147483648)"])
def test_intermediate_overflow_is_reported(source):
    with pytest.raises(ValueError, match="32"):
        parse_expression(source, {}, INT).evaluate({})


@pytest.mark.parametrize(
    "name,bad", [("n", True), ("n", 2**31), ("mode", "other"), ("flag", 0)]
)
def test_runtime_domain_checked(name, bad):
    expr = parse_expression(name, SYMBOLS, SYMBOLS[name])
    with pytest.raises(ValueError):
        expr.evaluate({name: bad})
    with pytest.raises(ValueError):
        expr.evaluate({})


@given(st.integers(-1000, 1000), st.integers(-1000, 1000))
def test_pure_integer_arithmetic(n, offset):
    expr = parse_expression(f"n + ({offset})", SYMBOLS, INT)
    snapshot = {"n": n}
    assert expr.evaluate(snapshot) == n + offset
    assert snapshot == {"n": n}


def test_enum_domains_bound_in_comparison_and_assignment():
    other = TypeSpec("enum", ("ready", "finished"))
    symbols = {**SYMBOLS, "task": other}
    assert parse_expression("'ready' == task", symbols, BOOL).evaluate(
        {"task": "ready"}
    )
    with pytest.raises(ValueError):
        parse_expression("task == mode", symbols, BOOL)
    with pytest.raises(ValueError):
        parse_expression("'finished' == mode", symbols, BOOL)
    with pytest.raises(ValueError):
        parse_expression("'ready' == 'ready'", symbols, BOOL)
    assert parse_expression("'idle' != 'ready'", SYMBOLS, BOOL).evaluate({})


@given(st.text(alphabet="n012()<>_!=+ -@'\nß", max_size=80))
def test_arbitrary_text_has_bounded_diagnostics(text):
    try:
        result = parse_expression(text, SYMBOLS, BOOL)
    except ValueError:
        return
    assert result.kind == BOOL and result.refs <= SYMBOLS.keys()
