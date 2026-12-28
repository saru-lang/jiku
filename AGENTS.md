# jiku

jq, written again in [Saru](https://github.com/saru-lang/saru). Saru looks like Python and means something else, so read `saru doc guide` before you write it.

## How behaviour changes

The `spec.sa` files say what jiku does, and the compiler proves that the code does it. A mistake in behaviour is repaired in the spec first, and then in the code. There are no tests of what a promise can say.

What no promise can say is that jq does the same. `tests/jq.sa` runs both on `tests/inputs.json`, and `saru test .` names each difference. A run of either that takes too long is a failure and never the same as another. A filter or option that is new gets a line in `tests/filters.txt` or `tests/commands.txt`. `tests/jq.test` is jq's own suite, as jq 1.8.2 has it, and `tests/differences.txt` has the filters there where jiku differs on purpose.

## What is easily broken

- `value.Value` has its members in a list, so finding one takes time in proportion to how many there are. A `Map` can hold them since Saru 0.4.2 (saru-lang/jiku#4).
- Arrays and objects are in a `Share` (`value/items.sa`). One with a single owner is changed in place, and any other is copied by the first change. So a clone that is still alive while a value changes makes a `reduce` take quadratic time, and no proof shows it. `reduce range(100000) as $i ([]; . + [$i])` takes a few hundredths of a second when all is well.
- `saru check` finds the proof of a function too long when much is known at once. A part with a name and a promise of its own helps, as `withPartChanged` in `functions/paths.sa`.
- The spec is written for the proof, and following it literally takes quadratic time in many places. The `impl` is where a function is fast, so measure with `tests/measure.sh` after a change.

## Handbook

Types: none
Stage: development
Facts: compared with jq 1.8.2
Preview: none, because it is a command
Exceptions: project/spec-folder and project/pre-commit-hook, because spec.sa holds what `spec/` would, and bstack-lint reads its settings from there
