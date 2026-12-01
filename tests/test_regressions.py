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


@pytest.mark.parametrize("style", sorted(DOTTED))
def test_cache_isolated_from_caller_mutation(style):
    """Mutating a returned Parsed object must not poison the cache."""
    parser_cls = type(DOTTED[style][0])
    parser = parser_cls()
    doc = DOTTED[style][1]

    p1 = parser.parse(doc)
    p1.SUMMARY.section.append("INJECTED")
    p1.Args.section[0].more.append("INJECTED")
    p1["EXTRA"] = "INJECTED"

    p2 = parser.parse(doc)
    assert "INJECTED" not in p2.SUMMARY.section
    assert "INJECTED" not in p2.Args.section[0].more
    assert "EXTRA" not in p2

    p2.SUMMARY.section.append("INJECTED_2")
    p3 = parser.parse(doc)
    assert "INJECTED_2" not in p3.SUMMARY.section


def test_cache_reuses_entry_and_evicts_lru():
    """Cache hits avoid _parse, refresh recency, and evict LRU entries."""
    from pardoc.google import GoogleParser

    parser = GoogleParser()
    parser.CACHE_MAXSIZE = 2
    orig_parse = parser._parse
    calls = []

    def counting_parse(text):
        calls.append(text)
        return orig_parse(text)

    parser._parse = counting_parse

    parser.parse("Doc 1")
    parser.parse("Doc 2")
    assert len(calls) == 2

    # Hit on Doc 1 refreshes it so Doc 2 becomes least recently used.
    parser.parse("Doc 1")
    assert len(calls) == 2

    parser.parse("Doc 3")
    assert len(parser._cached) == 2
    assert len(calls) == 3

    parser.parse("Doc 1")
    assert len(calls) == 3

    parser.parse("Doc 2")
    assert len(calls) == 4


def test_cache_default_bound_and_disabled():
    """Default cache stays bounded at CACHE_MAXSIZE; 0 disables caching."""
    from pardoc.google import GoogleParser

    parser = GoogleParser()
    for i in range(parser.CACHE_MAXSIZE + 5):
        parser.parse(f"Doc {i}")
    assert len(parser._cached) == parser.CACHE_MAXSIZE

    uncached = GoogleParser()
    uncached.CACHE_MAXSIZE = 0
    orig_parse = uncached._parse
    calls = []
    uncached._parse = lambda text: (calls.append(1), orig_parse(text))[1]
    uncached.parse("Doc A")
    uncached.parse("Doc A")
    assert len(uncached._cached) == 0
    assert len(calls) == 2


@pytest.mark.parametrize("target", ["html", "md", "rst", "", None])
def test_format_rejects_unknown_target(target):
    """format() should fail loudly on unknown targets instead of markdown."""
    with pytest.raises(ValueError, match="Unsupported format target"):
        pardoc.google_parser.format("Summary", to=target)


def test_concrete_parsers_override_format_section():
    """Parser._format_section is an abstract stub returning None.

    Every concrete parser must override it, or format() emitted None.
    Pin that so a future parser cannot silently inherit the stub.
    """
    from pardoc.default import Parser
    from pardoc.google import GoogleParser
    from pardoc.numpy import NumpyParser
    from pardoc.liquidpy import LiquidpyParser
    from pardoc import google_parser, numpy_parser, liquidpy_parser

    assert Parser()._format_section(None, "") is None, (
        "the base stub is expected to return None; if it now raises, "
        "update this test and drop the override assertion"
    )
    for cls, instance in (
        (GoogleParser, google_parser),
        (NumpyParser, numpy_parser),
        (LiquidpyParser, liquidpy_parser),
    ):
        assert cls._format_section is not Parser._format_section, (
            f"{cls.__name__} does not override _format_section"
        )
        assert type(instance)._format_section is not Parser._format_section
