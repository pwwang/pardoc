# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0] - 2026-12-01

### Changed

- **Breaking:** `Parser.format(to=...)` now raises `ValueError` for any target
  other than `"text"` or `"markdown"`. Previously every other value silently
  produced markdown.
- **Breaking:** `Parser.parse()` now returns an isolated copy of the cached
  result. Mutating a returned `Parsed` object no longer affects later parses
  of the same docstring. Callers that relied on identity
  (`parse(x) is parse(x)`) will observe distinct objects.

### Fixed

- Parsing an item whose name contains a dot (`param.one`) raised
  `VisitError` in all three styles. The grammars already accepted the dot;
  the transformer regexes did not.
- Parsing a docstring that contained only whitespace raised
  `UnexpectedToken` instead of producing an empty result.
- A liquidpy docstring consisting only of the `@API` header raised
  `UnexpectedToken` instead of producing an empty result with `API = True`.
- The parser cache grew without bound. It is now an LRU bounded at
  `Parser.CACHE_MAXSIZE` (128), configurable, and disabled when set to `0`.

### Performance

- The Lark grammar is now compiled once per parser instance instead of on
  every parse. Building it cost about 8.8 ms against about 0.05 ms to parse a
  typical docstring, so recompilation dominated parse time.
  A single parse drops from 9.633 ms to 0.159 ms (60x); a measured
  parse-and-format workload drops from 1.783 s to 0.109 s (16x).
- `LiquidpyParser` overrides `_parse` and kept its own grammar construction,
  so it needed the same fix separately.

### Documentation

- The README used `parser(docstring)`, but parser instances are not callable.
  It now documents `parser.parse(docstring)`.

### Internal

- CI tests Python 3.9 through 3.14. The 3.9 leg runs on `ubuntu-24.04`,
  because the actions `python-versions` manifest publishes no 3.9 build for
  Ubuntu 26.04, which `ubuntu-latest` now resolves to.
- Added `tests/test_perf.py` and `tests/test_regressions.py`. The suite grows
  from 18 to 46 tests with coverage held at 100%.

[0.3.0]: https://github.com/pwwang/pardoc/compare/0.2.0...0.3.0
