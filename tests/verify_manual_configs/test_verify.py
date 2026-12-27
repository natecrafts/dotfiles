import pytest

from verify_manual_configs import Issue, verify


@pytest.mark.parametrize("value", ["dark", 1, 2.5, False, None, [], {"name": "dark"}])
def test_any_accepts_every_value_type(value: object) -> None:
    assert verify({"tui": {"theme": "<any>"}}, {"tui": {"theme": value}}) == []


def test_any_still_requires_the_field() -> None:
    assert verify({"tui": {"theme": "<any>"}}, {"tui": {}}) == [
        Issue(("tui", "theme"), "<any>", missing=True)
    ]


def test_any_in_target_does_not_override_source() -> None:
    assert verify({"theme": "dark"}, {"theme": "<any>"}) == [
        Issue(("theme",), "dark", "<any>")
    ]


def test_extra_fields_are_allowed_at_every_level() -> None:
    source = {"tui": {"notifications": True}, "empty": {}}
    target = {
        "tui": {"notifications": True, "theme": "dark"},
        "empty": {"key": 1},
        "projects": {},
    }
    assert verify(source, target) == []


def test_collects_all_missing_and_different_fields() -> None:
    source = {"tui": {"mode": "vim", "notifications": True}, "model": "a"}
    target = {"tui": {"mode": "normal"}, "model": "b"}
    assert verify(source, target) == [
        Issue(("tui", "mode"), "vim", "normal"),
        Issue(("tui", "notifications"), True, missing=True),
        Issue(("model",), "a", "b"),
    ]


def test_missing_parent_is_reported_once() -> None:
    settings = {"mode": "vim", "notifications": True}
    assert verify({"tui": settings}, {}) == [Issue(("tui",), settings, missing=True)]


def test_wrong_parent_type_is_reported_once() -> None:
    assert verify({"tui": {}}, {"tui": False}) == [Issue(("tui",), {}, False)]


def test_null_is_distinct_from_missing() -> None:
    assert verify({"key": None}, {"key": None}) == []
    assert verify({"key": None}, {}) == [Issue(("key",), None, missing=True)]
    assert verify({"key": True}, {}) == [Issue(("key",), True, missing=True)]
    assert verify({"key": True}, {"key": None}) == [Issue(("key",), True, None)]


@pytest.mark.parametrize(
    ("expected", "actual"),
    [
        (True, 1),
        (0, False),
        (1, 1.0),
        ("1", 1),
        ([1, 2], [2, 1]),
        ([1], [1, 2]),
        ([{"enabled": True}], [{"enabled": 1}]),
        ([{"key": 1}], [{"key": 1, "extra": 2}]),
    ],
)
def test_values_must_match_exactly(expected: object, actual: object) -> None:
    assert verify({"key": expected}, {"key": actual}) == [
        Issue(("key",), expected, actual)
    ]


def test_equal_lists_with_nested_objects() -> None:
    assert verify([{"a": 1, "b": True}], [{"b": True, "a": 1}]) == []


def test_root_type_mismatch() -> None:
    assert verify({}, []) == [Issue((), {}, [])]
