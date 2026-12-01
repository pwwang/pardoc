"""The compiled Lark grammar must be built once, not once per parse."""
import pytest
import pardoc
from pardoc.google import GoogleParser
from pardoc.liquidpy import LiquidpyParser
from pardoc.numpy import NumpyParser


DOCS = {
    "google": [
        "Sum\n\nArgs:\n    a (int): first\n",
        "Other\n\nReturns:\n    bool: ok\n",
        "Third\n\nArgs:\n    b (str): second\n",
    ],
    "numpy": [
        "Sum\n\nArgs\n----\na : int\n    first\n",
        "Other\n\nReturns\n-------\nbool\n    ok\n",
        "Third\n\nArgs\n----\nb : str\n    second\n",
    ],
    "liquidpy": [
        "Sum\n\n@Args:\n    a (int): first\n",
        "Other\n\n@Returns:\n    bool: ok\n",
        "Third\n\n@Args:\n    b (str): second\n",
    ],
}

PARSERS = {
    "google": GoogleParser,
    "numpy": NumpyParser,
    "liquidpy": LiquidpyParser,
}


@pytest.mark.parametrize("style", sorted(PARSERS))
def test_grammar_compiled_once(style):
    """Building Lark is ~8.8 ms; parsing is ~0.05 ms.

    Before the fix this rebuilt the grammar on every parse() miss and
    dominated the runtime. Count the builds instead of timing them, so
    the test is not flaky on a loaded machine.

    LiquidpyParser overrides _parse, so it needs its own case: a fix in
    the base class does not reach an override. All active parsers go
    through pardoc.default.Lark now, so one patch point covers them.
    """
    builds = []
    original = pardoc.default.Lark

    def counting_lark(*args, **kwargs):
        builds.append(1)
        return original(*args, **kwargs)

    parser = PARSERS[style]()
    pardoc.default.Lark = counting_lark
    try:
        for doc in DOCS[style]:
            parser.parse(doc)
    finally:
        pardoc.default.Lark = original

    assert len(builds) == 1, f"grammar compiled {len(builds)} times, expected 1"


def test_cached_grammar_same_result_as_fresh():
    """A reused parser must give the same tree as a freshly built one."""
    doc = "Sum\n\nArgs:\n    a (int): first\n        more\n\n        para two\n"
    parser = GoogleParser()
    pre = parser._preprocess(doc)
    reused = parser._get_lark().parse(pre)
    fresh = pardoc.default.Lark(
        GoogleParser.GRAMMER, parser="lalr", postlex=GoogleParser.POSTLEX()
    ).parse(pre)
    assert reused.pretty() == fresh.pretty()
