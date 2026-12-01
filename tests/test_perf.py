"""The compiled Lark grammar must be built once, not once per parse."""
import pardoc
from pardoc.google import GoogleParser


def test_grammar_compiled_once():
    """Building Lark is ~8.8 ms; parsing is ~0.05 ms.

    Before the fix this rebuilt the grammar on every parse() miss and
    dominated the runtime. Count the builds instead of timing them, so
    the test is not flaky on a loaded machine.
    """
    builds = []
    original = pardoc.default.Lark

    def counting_lark(*args, **kwargs):
        builds.append(1)
        return original(*args, **kwargs)

    parser = GoogleParser()
    pardoc.default.Lark = counting_lark
    try:
        parser.parse("Sum\n\nArgs:\n    a (int): first\n")
        parser.parse("Other\n\nReturns:\n    bool: ok\n")
        parser.parse("Third\n\nArgs:\n    b (str): second\n")
    finally:
        pardoc.default.Lark = original

    assert len(builds) == 1, f"grammar compiled {len(builds)} times, expected 1"


def test_cached_grammar_same_result_as_fresh():
    """A reused parser must give the same tree as a freshly built one."""
    doc = "Sum\n\nArgs:\n    a (int): first\n        more\n\n        para two\n"
    parser = GoogleParser()
    pre = parser._preprocess(doc)
    reused = parser._get_lark().parse(pre)
    from pardoc.default import Lark

    fresh = Lark(
        GoogleParser.GRAMMER, parser="lalr", postlex=GoogleParser.POSTLEX()
    ).parse(pre)
    assert reused.pretty() == fresh.pretty()
