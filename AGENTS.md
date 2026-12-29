# jiku

jq, written again in [Saru](https://github.com/saru-lang/saru). Saru looks like Python and means something else, so read `saru doc guide` before you write it.

## How behaviour changes

The `spec.sa` files say what jiku does, and the compiler proves that the code does it. A mistake in behaviour is repaired in the spec first, and then in the code. There are no tests of what a promise can say.

What no promise can say is that jq does the same. `tests/jq.sa` runs both on `tests/inputs.json`, and `saru test .` names each difference. A run of either that takes too long is a failure and never the same as another. A filter or option that is new gets a line in `tests/filters.txt`, `tests/commands.txt` or `tests/streams.txt`. `tests/jq.test` is jq's own suite, as jq 1.8.2 has it, and `tests/differences.txt` has the filters there where jiku differs on purpose.

## What runs a filter

Two things do, until [the machine](https://github.com/saru-lang/jiku/issues/25) knows `Descendants`, `PathsOf`, `SetPath` and `Update`. `isKnown` in `evaluation/spec.sa` says whether a filter has none of these. The machine in `machine/` runs such a filter, and the evaluator any other. Both are proved to give `run`. So a change of what another kind means is made in `run`, in `codeOf`, in `machine/` and in the evaluator, and a filter of `tests/` reaches the evaluator only with one of these four somewhere in it, as in `(..|empty), FILTER`.

A filter means a `Trace` to the machine, and each round of its loops takes a `Step` or a result off it. That is why they end, and why the proofs are equations: a new kind says in `traced` where its steps are. What its first step leads to is a `Moved`: `Going` on with code or a value that never touches the list of work, `Stopped` where the list has what comes next, `Entering` a level, or `Failing`. A level is work that others wait for until it ends, as `[ ]` and `reduce` do, and its `Kind` says what becomes of each result.

The names that a filter sees are one list, `Entries` to `run` and `Env` to the machine, and `envOf` leads from the first to the second. A call pays for the filters that wait around it, which `codeOf` knows beforehand, so the machine counts nothing else.

## What is easily broken

- Arrays and objects are in a `Shared` (`value/items.sa`). One with a single owner is changed in place, and any other is copied by the first change. So a clone that is still alive while a value changes makes a `reduce` take quadratic time, and no proof shows it. `tests/cost.py` finds it, for the filters of `tests/costs.txt`: it counts the instructions at a size and at four times that size. A filter that builds something gets a line there.
- `saru check` finds the proof of a function too long when much is known at once. A part with a name and a promise of its own helps, as `withPartChanged` in `functions/paths.sa`.
- `saru check` finds most invariants by itself. For half of the functions that costs under 0.1 seconds, and for the others up to 4, which its count of steps shows. So an invariant is written only where `saru check --json --only FUNCTION .` counts over 100,000 steps more without it.
- The spec is written for the proof, and following it literally takes quadratic time in many places. The `impl` is where a function is fast, so run `tests/cost.py` after a change, with the jiku before it as `--jq`.

## Release

A tag such as `v0.4.4` makes a draft of the release, and compares the programs for Linux with jq. GitHub often has no macOS machine for hours, so the program for macOS is compared here, with the archive of the draft:

```sh
gh release download v0.4.4 --pattern '*-macos-arm64.tar.gz' --output - | tar -xz jiku
saru test --strict --program ./jiku .
gh release edit v0.4.4 --draft=false --latest
```

The formula in saru-lang/homebrew-tap comes last.

## Handbook

Types: none
Stage: development
Facts: compared with jq 1.8.2
Preview: none, because it is a command
Exceptions: project/spec-folder and project/pre-commit-hook, because spec.sa holds what `spec/` would, and bstack-lint reads its settings from there
