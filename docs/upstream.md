# Upstream source provenance

This project evaluates against the same independently implemented OKF
consumers as OKF-Bench (`../okf-bench`), pinned at the same commits so that
known-answer tests (Section 5 of `research-plan.md`) reproduce the same
trigger documents OKF-Bench found by hand.

Canonical specification: https://github.com/GoogleCloudPlatform/open-knowledge-format
Pinned commit: `ad30107c31c06aec8a7d5636e0d1058118604e6f`. Version 0.2, `SPEC.md`, Apache 2.0.

## Consumers

- **Python reference** — the specification repository above; parser and
  serializer used as the reference path (`G_0` in OKF-Bench's notation).
- **Rust `okf-toolkit`** — `https://github.com/galkleinman/okf-toolkit`,
  pinned at `c7c29e678f37c990fb0b04ca08411bb2e5bdf3bf`, Apache 2.0. Validator
  only; does not expose a parsed mapping.
- **Node `okf-conformance`** — `https://github.com/Sudhakaran88/okf-conformance`,
  pinned at `3e958ae965bf9673fc291859a44feb05a60a9748`, MIT. This is the
  validator with the wrapped-scalar/colon-continuation bug that motivates
  this project (see `research-plan.md`, Section 1). Validator only.
- **Ruby `okf-gem`** — `https://github.com/serradura/okf-gem`, v2.2.0.
  Exposes a parsed mapping (contributes to exact-transport checks, not just
  acceptance), via `okf-bench`'s `tools/okf_gem_exact_transport.rb`.

## Public operational corpus

- CISA KEV GitHub mirror: `https://github.com/cisagov/kev-data`, pinned at
  `d98075f22b11ca60ede428f4397966d3523dc692`, CC0 1.0.

## Fetching

Not vendored into this repository. Clone each pinned commit locally under
`data/upstream/` (git-ignored here, same convention as `okf-bench`) before
running any oracle queries. `okf-bench` already has working local checkouts
at these same commits — point at those instead of re-cloning if working on
the same machine.
