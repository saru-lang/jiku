# jiku

jiku reads JSON and changes, selects and prints parts of it, with the language and the options of [jq](https://jqlang.org). It is for people and scripts that use jq today, and has no ties to that project.

It is written in [Saru](https://github.com/saru-lang/saru), whose compiler proves for every input and every filter that

- what jiku writes is, byte for byte, what [its spec](spec.sa) says,
- each filter ends,
- nothing outside of the data is read, and no number overflows unnoticed.

That jq gives the same is no proof but [a comparison](tests/compare.py), of 482 commands on 73 inputs each and of jq's own tests.

## Install

On macOS with Apple silicon, and on Linux:

```sh
brew install saru-lang/tap/jiku
```

[The releases](https://github.com/saru-lang/jiku/releases) have the programs themselves, which need nothing else on the machine.

## Use

```console
$ cat shop.json
[{"name":"tea","price":3.50},{"name":"salt","price":1.20}]
$ jiku -c '.[] | select(.price > 2)' shop.json
{"name":"tea","price":3.50}
$ jiku -r 'sort_by(.price) | map(.name) | join(", ")' shop.json
salt, tea
```

`jiku --help` lists the options. The exit status is that of jq: 2 for wrong options and files that cannot be read, 3 for a filter with a mistake, 5 when the last input failed.

## What it knows of jq

- `.a`, `.[0]`, `.[1:3]`, `.[]`, `..`, `?`, `,`, `|`, `( )`, `[ ]`, `{ }`, texts with `\( )`
- `+ - * / %`, comparisons, `and`, `or`, `not`, `//`
- `=`, `|=`, `+=`, `-=`, `*=`, `/=`, `%=`, `//=`
- `if`, `try`, `catch`, `error`, `. as $x`, `. as [$a, {b: $c}]`, `?//`, `reduce`, `foreach`, `$x` from `--arg` and `--argjson`
- `abs acos add all any arrays ascii_downcase ascii_upcase asin atan atan2 booleans bsearch cbrt ceil contains cos cosh del delpaths empty endswith exp exp10 exp2 explode fabs first flatten floor fmax fmin fmod from_entries fromjson getpath group_by has implode IN in INDEX index indices infinite inside isempty isinfinite isnan isnormal iterables join keys keys_unsorted last length limit log log10 log2 ltrim ltrimstr map map_values max max_by min min_by nan nearbyint nth nulls numbers objects path paths pick pow range recurse reverse rindex rint round rtrim rtrimstr scalars select setpath sin sinh skip sort sort_by split sqrt startswith strings tan tanh to_entries toboolean tojson tonumber tostring transpose trim trimstr trunc type unique unique_by utf8bytelength values with_entries`
- `@text @json @csv @tsv @html @uri @urid @sh @base64 @base64d`, also before a text

`def`, functions that need it such as `walk` and `until`, regular expressions, and dates are not there yet. A filter that uses them is refused.

## Where it differs on purpose

- `NaN` in an input is refused, since it is no JSON.
- The message for a text that is no JSON is another one.
- The whole input is read before the first result is written, so jiku cannot follow a stream that goes on.
- jq stops with an error at values that nest 10,000 levels deep, and jiku goes on.
- `path(. as [$a] | .b)` and an assignment to such a filter work. jq refuses them.
- A whole number of more than 15 digits is compared by all its digits, as in jq, but one that was computed is not.
- The last digit of `sin`, `exp` and the like can be another one, as it can between two builds of jq.
- A range has at most 100,000,000 numbers. Inputs nest at most 1000 levels deep, and brackets in a filter about 500.

## Speed

Milliseconds and megabytes for 200,000 records in 32 MB, on an Apple silicon Mac, with jq 1.8.2 and jaq 3.2.0:

| Filter | jiku | jq | jaq |
| --- | --- | --- | --- |
| `.` | 309 ms, 470 MB | 946 ms, 353 MB | 348 ms, 411 MB |
| `.[].owner.login` | 348 ms, 542 MB | 472 ms, 338 MB | 270 ms, 411 MB |
| `map(select(.active)) \| length` | 359 ms, 542 MB | 494 ms, 347 MB | 258 ms, 414 MB |
| `map(.price) \| add` | 297 ms, 542 MB | 492 ms, 350 MB | 246 ms, 418 MB |
| `group_by(.owner.login) \| map({login: .[0].owner.login, count: length})` | 1034 ms, 850 MB | 853 ms, 362 MB | 418 ms, 452 MB |
| `sort_by(.name) \| .[0]` | 807 ms, 748 MB | 829 ms, 374 MB | 427 ms, 443 MB |

Objects that serve as tables with thousands of members are [much slower than in jq](https://github.com/saru-lang/jiku/issues/4). So is a `reduce` that adds to an array or an object one step at a time, since [each step copies it](https://github.com/saru-lang/jiku/issues/1): 10,000 steps take about a second, and 100,000 more than a minute.

## Development

[AGENTS.md](AGENTS.md) says how behaviour changes and what is easily broken.

```sh
git config core.hooksPath .githooks
saru check --strict .
saru build -o jiku .
python3 tests/compare.py --jiku ./jiku
tests/measure.sh ./jiku
```

The last two need jq 1.8.2, and `measure.sh` also jaq and hyperfine.

## License

[Apache 2.0](LICENSE)
