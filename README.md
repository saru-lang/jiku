# jiku

jiku reads JSON and changes, selects and prints parts of it, with the language and the options of [jq](https://jqlang.org). It is for people and scripts that use jq today, and has no ties to that project.

It is written in [Saru](https://github.com/saru-lang/saru), whose compiler proves for every input and every filter that

- what jiku writes is, byte for byte, what [its spec](spec.sa) says,
- each filter ends,
- nothing outside of the data is read, and no number overflows unnoticed.

That jq gives the same is no proof but [a comparison](tests/jq.sa), of 750 commands on 73 inputs each and of jq's own tests.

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
- `if`, `try`, `catch`, `error`, `. as $x`, `. as [$a, {b: $c}]`, `?//`, `reduce`, `foreach`, `$x` from `--arg`, `--argjson`, `--slurpfile` and `--rawfile`, `$ARGS` from `--args` and `--jsonargs`, `$ENV` and `env`, `$__loc__`
- `def`, also within another one, with filters or `$values` as arguments, and calling itself
- `abs acos acosh add all any arrays ascii_downcase ascii_upcase asin asinh atan atan2 atanh booleans bsearch builtins capture cbrt ceil combinations contains copysign cos cosh del delpaths drem empty endswith erf erfc exp exp10 exp2 explode expm1 fabs fdim finites first flatten floor fmax fmin fmod format frexp from_entries fromdate fromdateiso8601 fromjson fromstream gamma getpath gmtime group_by gsub has hypot implode IN in INDEX index indices infinite inside isempty isfinite isinfinite isnan isnormal iterables j0 j1 jn JOIN join keys keys_unsorted last ldexp length lgamma lgamma_r limit localtime log log10 log1p log2 logb ltrim ltrimstr map map_values match max max_by min min_by mktime modf nan nearbyint nextafter nexttoward normals now nth nulls numbers objects path paths pick pow range recurse remainder repeat reverse rindex rint round rtrim rtrimstr scalars scalb scalbln scan select setpath significand sin sinh skip sort sort_by split splits sqrt startswith strflocaltime strftime strings strptime sub tan tanh test tgamma to_entries toboolean todate todateiso8601 tojson tonumber tostream tostring transpose trim trimstr trunc truncate_stream type unique unique_by until utf8bytelength values walk while with_entries y0 y1 yn`
- `@text @json @csv @tsv @html @uri @urid @sh @base64 @base64d`, also before a text

`label` and `break`, `input`, `debug` and `halt` are not there yet. A filter that uses them is refused.

## Where it differs on purpose

- `NaN` in an input is refused, since it is no JSON.
- The message for a text that is no JSON is another one.
- The whole input is read before the first result is written, so jiku cannot follow a stream that goes on, and `--unbuffered` changes nothing.
- An argument that is no UTF-8 is refused. jq puts `�` in place of what it cannot read.
- jq stops with an error at values that nest 10,000 levels deep, and jiku goes on.
- `path(. as [$a] | .b)`, `path(reduce …)` and `path(foreach …)` work, as does an assignment to such a filter. jq refuses most of them.
- Within `path(…)`, a value that a filter has made stands nowhere. jq takes it for what stands at the path if both are the same, as in `null | path(1 | null)`. It also refuses to take such a value apart where jiku does not mind, as in `path(1 | .a?)`, which gives nothing here, and `path(error([.] | map(.)))`, which fails with the message.
- `reduce` goes through its input for each value that it may begin with. jq knows the input only for the first, so `[5] | reduce .[] as $x ((1, 2); . + $x)` fails there.
- A whole number of more than 15 digits is compared by all its digits, as in jq, but one that was computed is not.
- `gamma` is the logarithm of the gamma function on every system, as in jq on Linux, and there is no `fma`.
- `ldexp(1; infinite)` and `ldexp(1; nan)` give on every system what jq gives on ARM. With jq on Intel both are 0.
- `--seq` takes each mark RS in the input as a space. `--stream` reads a whole value before its first event. So a key that an object has twice comes once, and a value that ends too soon gives nothing. There is no `--stream-errors`.
- The last digit of `sin`, `exp`, `hypot` and the like can be another one, as it can between two builds of jq.
- A range has at most 100,000,000 numbers. Inputs nest at most 1000 levels deep, and brackets in a filter about 500.
- Calls nest until 3,000,000 filters wait for a result, and then end with `Too many nested calls`. `def f: 1 + f; f` has taken 0.3 GB of memory by then, `def f($n): [f($n + 1)]; f(0)` 0.9 GB, and `def f: (.a |= f); f` 1.4 GB. What a filter does last waits for nothing, so `def f: if . > 1000000 then . else . + 1 | f end; 0 | f` may go on for as long as it likes. A call with arguments keeps the names of its caller even then: `def f($n): f($n + 1); f(0)` takes more and more memory, and once some 5,000,000 of these calls end together, jiku stops with `the stack ran out`.

### Regular expressions

`test`, `match`, `capture`, `scan`, `split`, `splits`, `sub` and `gsub` search in time that grows with the text and never faster, also for expressions from others. That is why look-ahead, look-behind and `\1` are refused. Apart from that:

- `\w`, `\d`, `\s`, `\b` and `[[:alpha:]]` know only ASCII. `\p{L}` stands for the letters of all languages.
- An empty match directly after another match is left out: `"b" | gsub("b*"; "X")` gives `"X"`, and with jq `"XX"`.
- `$` stands for the end of the text, and not also for the place ahead of a line break at the end.
- The flag `l` is refused. `n` leaves out empty matches, and does not look for a longer one in their place.
- The messages for a wrong expression are others.

### Dates

- Years go from 1 to 9999.
- `strftime` writes `UTC` for `%Z` on every system. jq writes `GMT` on Linux.
- `strflocaltime` tells the hour that comes twice, when clocks go back, by the time that it is given. jq takes one of the two.
- After the year 2101 the clocks of a zone change no more.
- `now` is the time at which jiku began, and the same everywhere in a run.
- `strptime` reads `%z` and `%Z` and leaves the offset out, as jq does on Linux.
- `strptime` refuses `%s` and the letters for weeks.

## Speed

Milliseconds and megabytes for 200,000 records in 32 MB, on an Apple silicon Mac, with jq 1.8.2 and jaq 3.2.0:

| Filter | jiku | jq | jaq |
| --- | --- | --- | --- |
| `.` | 166 ms, 343 MB | 978 ms, 353 MB | 348 ms, 411 MB |
| `.[].owner.login` | 148 ms, 276 MB | 464 ms, 343 MB | 267 ms, 411 MB |
| `map(select(.active)) \| length` | 144 ms, 264 MB | 496 ms, 349 MB | 252 ms, 414 MB |
| `map(.price) \| add` | 134 ms, 270 MB | 494 ms, 355 MB | 245 ms, 418 MB |
| `group_by(.owner.login) \| map({login: .[0].owner.login, count: length})` | 325 ms, 328 MB | 854 ms, 362 MB | 413 ms, 452 MB |
| `sort_by(.name) \| .[0]` | 311 ms, 329 MB | 832 ms, 373 MB | 416 ms, 443 MB |

Counted in instructions, functions that call themselves, `reduce`, `foreach`, `[ ]`, `{ }`, `path` and assignments take less than with jaq, and many of them less than half. `python3 tests/cost.py` shows it for each filter of [costs.txt](tests/costs.txt). A few take more:

- `walk(.)` two fifths more. Here `walk` is a function in the language of jq, with two calls for each value, and in jaq it is part of the program. With a filter that changes something it takes a quarter of what jaq does.
- `todate | fromdate` a sixth more, since each date goes through its layout letter by letter.
- `.[].a += 1` a tenth more. The list of places holds each object until its turn, so the change copies it once.

## Development

[AGENTS.md](AGENTS.md) says how behaviour changes and what is easily broken.

```sh
git config core.hooksPath .githooks
saru check --strict .
saru build -o jiku .
saru test .
python3 tests/cost.py --jiku ./jiku --beside jq --beside jaq
tests/measure.sh ./jiku
```

The last three need jq 1.8.2, the last two also jaq, and `measure.sh` hyperfine.

## License

[Apache 2.0](LICENSE)
