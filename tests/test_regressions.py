"""Regression tests for the defects fixed on audit/small-fixes."""
import pytest
import pardoc


DOTTED = {
    "google": (
        pardoc.google_parser,
        "S\n\nArgs:\n    param.one: desc\n",
        "desc",
    ),
    "numpy": (
        pardoc.numpy_parser,
        "S\n\nArgs\n----\nparam.one: int\n    desc\n",
        "",
    ),
    "liquidpy": (
        pardoc.liquidpy_parser,
        "S\n\n@Args:\n    param.one: desc\n",
        "desc",
    ),
}


@pytest.mark.parametrize("style", sorted(DOTTED))
def test_dotted_item_name(style):
    """The grammar always allowed '.', the transformer regex did not.

    Before: VisitError('NoneType' object has no attribute 'group').
    """
    parser, doc, desc = DOTTED[style]
    item = parser.parse(doc).Args.section[0]
    assert item.name == "param.one"
    assert item.desc == desc


@pytest.mark.parametrize("style", ["google", "numpy", "liquidpy"])
@pytest.mark.parametrize("doc", ["", "   ", "\n\n\n"])
def test_blank_docstring(style, doc):
    """Whitespace-only docstrings parsed as empty, not as UnexpectedToken."""
    parser = getattr(pardoc, f"{style}_parser")
    parser._cached.clear()
    parsed = parser.parse(doc)
    if style == "liquidpy":
        assert list(parsed.keys()) == ["API"]
        assert not parsed.API
    else:
        assert len(parsed) == 0


def test_liquidpy_api_header_only():
    """'@API' with nothing after it parsed as empty instead of raising."""
    pardoc.liquidpy_parser._cached.clear()
    parsed = pardoc.liquidpy_parser.parse("@API")
    assert parsed.API
    assert list(parsed.keys()) == ["API"]
