# jiku

jq, written again in [Saru](https://github.com/saru-lang/saru). Saru looks like Python and means something else, so read `saru doc guide` before you write it.

## How behaviour changes

The `spec.sa` files say what jiku does, and the compiler proves that the code does it. A mistake in behaviour is repaired in the spec first, and then in the code. There are no tests of what a promise can say.

What no promise can say is that jq does the same. `tests/jq.sa` runs both on `tests/inputs.json`, and `saru test .` names each difference. A run of either that takes too long is a failure and never the same as another. A filter or option that is new gets a line in `tests/filters.txt`, `tests/commands.txt` or `tests/streams.txt`, and one that asks for inputs in `tests/readings.txt`. No test in Saru can talk to a program while it runs, so `tests/follow.py` shows that a result comes before the next input is read, and that many inputs take no more memory than few. `tests/jq.test` is jq's own suite, as jq 1.8.2 has it, and `tests/differences.txt` has the filters there where jiku differs on purpose.

## What runs a filter

`run` in `evaluation/spec.sa` is the one meaning of a filter. `codeOf` makes the code for it, and the machine in `machine/` runs that code. A new kind is a case in each of the three, and the proof in `evaluation/code.sa` says that they agree.

A filter means a `Trace` to the machine, and each round of its loops takes a `Step` or a result off it. That is why they end, and why the proofs are equations: a new kind says in `traced` where its steps are. Where a filter asks for an input the trace is `Asked`, with how it goes on after any number of inputs that were taken before. So a trace is known before anything is read. The inputs that it speaks of are a `Supply`, which only the proofs have. What its first step leads to is a `Moved`: `Going` on with code or a value that never touches the list of work, `Stopped` where the list has what comes next, `Entering` a level, or `Failing`. A level is work that others wait for until it ends, as `[ ]` and `reduce` do, and its `Kind` says what becomes of each result.

A filter within `path(…)`, or ahead of `|=`, runs on places instead of values. A place is a value too: an array of the keys that lead there, and behind them what is there. So the machine knows nothing of paths, and only a few functions in `functions/places.sa` do. `ofPlaces` says which of the two `run` and `codeOf` mean. A function and an argument have the code for both, because the same `f` may be called from either side.

An `Expression` is a filter that gives one result at once, without the list of work. Most of what is fast is fast because `codeOf` could make one, so a new kind that can be one gets a case there.

The names that a filter sees are one list, `Entries` to `run` and `Env` to the machine, and `envOf` leads from the first to the second. A call pays for the filters that wait around it, which `codeOf` knows beforehand, so the machine counts nothing else.

## What reads and writes

`answerAll` in `spec.sa` runs the filter for one input after another. Its promise speaks of any `foreseen` supply: if what was read is what was foreseen, then what was written is the `reply` to it. It also holds for a reading that broke off, which is how it says that nothing waits for a later input. The text is parsed in windows, a `Step` for each, because no law of `std::encoding::json` says that a value is read the same when more text follows. `files.sa` is what stands behind the promises: it opens the files, repairs their UTF-8 and counts lines.

## What is easily broken

- Arrays and objects are in a `Shared` (`value/items.sa`). One with a single owner is changed in place, and any other is copied by the first change. So a clone that is still alive while a value changes makes a `reduce` take quadratic time, and no proof shows it. `tests/cost.py` finds it, for the filters of `tests/costs.txt`: it counts the instructions at a size and at four times that size. A filter that builds something gets a line there.
- `passAll` in `machine/items.sa` takes the items of a list through short code and into `[ ]`, `|=` or `reduce` without the list of work, which is most of the speed of `map` and `.[].a += 1`. What `near` cannot run is handed to the machine where it stands. A new kind of `Code` that only leads on to other code gets a case in `isShort` and `oneOn`.
- `match` compares the cases one after another, so in `begin`, `keep` and `deliver` the frequent ones stand first.
- Saru puts a function in the place of its call as long as little code comes together that way. `step` is just below that limit, and above it every result costs 50 to 100 instructions more, which `tests/cost.py` shows on nearly all lines at once. What helps is to call a function in one place only, and `if` in place of a `match` whose `case _` stands for many cases, since its code is made for each of them.
- A `Task` and a `Level` are copied word by word in each step. So what only a rare `Kind` needs is behind one `Shared`.
- `saru check` finds the proof of a function too long when much is known at once. A part with a name and a promise of its own helps, as `withPartChanged` in `functions/paths.sa`.
- `saru check` finds most invariants by itself. For half of the functions that costs under 0.1 seconds, and for the others up to 4, which its count of steps shows. So an invariant is written only where `saru check --json --only FUNCTION .` counts over 100,000 steps more without it.
- The spec is written for the proof, and following it literally takes quadratic time in many places. The `impl` is where a function is fast, so run `tests/cost.py` after a change, with `--beside` and the jiku before it.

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
