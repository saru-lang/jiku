# jiku

jq, written again in [Saru](https://github.com/saru-lang/saru). Saru looks like Python and means something else, so read `saru doc guide` before you write it.

## How behaviour changes

The `spec.sa` files say what jiku does, and the compiler proves that the code does it. A mistake in behaviour is repaired in the spec first, and then in the code. There are no tests of what a promise can say.

What no promise can say is that jq does the same. `tests/compare.py` runs both on `tests/inputs.json` and names each difference. A filter or option that is new gets a line in `tests/filters.txt` or `tests/commands.txt`. `tests/differences.txt` has the filters of jq's own suite where jiku differs on purpose.

## What is easily broken

- `value.Value` has its members in a list, so finding one takes time in proportion to how many there are. A `Map` can hold them since Saru 0.4.2 (saru-lang/jiku#4).
- `rest` and `restFirst` in `evaluation/spec.sa` do what a function that takes a function could do, which is not found to end (saru-lang/saru#337).
- A law has one computed claim. With several, the kernel of Saru 0.4.2 rejects the proof (saru-lang/saru#340).
- The spec is written for the proof, and following it literally takes quadratic time in many places. The `impl` is where a function is fast, so measure with `tests/measure.sh` after a change.

## Handbook

Types: none
Stage: development
Facts: compared with jq 1.8.2
Preview: none, because it is a command
Exceptions: project/spec-folder and project/pre-commit-hook, because spec.sa holds what `spec/` would, and bstack-lint reads its settings from there
