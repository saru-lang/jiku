# jiku

jiku reads JSON and changes, selects and prints parts of it, with the language and the options of [jq](https://jqlang.org). It is for people and scripts that use jq today, and has no ties to that project.

It is written in [Saru](https://github.com/saru-lang/saru), whose compiler proves for every input and every filter that

- what jiku writes is, byte for byte, what [its spec](spec.sa) says,
- each filter ends,
- nothing outside of the data is read, and no number overflows unnoticed.

That jq gives the same is no proof but [a comparison](tests/compare.py), of 547 commands on 73 inputs each and of jq's own tests.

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
- `def`, also within another one, with filters or `$values` as arguments, and calling itself
- `abs acos add all any arrays ascii_downcase ascii_upcase asin atan atan2 booleans bsearch cbrt ceil combinations contains cos cosh del delpaths empty endswith exp exp10 exp2 explode fabs finites first flatten floor fmax fmin fmod from_entries fromjson fromstream getpath group_by has implode IN in INDEX index indices infinite inside isempty isinfinite isnan isnormal iterables join keys keys_unsorted last length limit log log10 log2 ltrim ltrimstr map map_values max max_by min min_by nan nearbyint normals nth nulls numbers objects path paths pick pow range recurse repeat reverse rindex rint round rtrim rtrimstr scalars select setpath sin sinh skip sort sort_by split sqrt startswith strings tan tanh to_entries toboolean tojson tonumber tostream tostring transpose trim trimstr trunc truncate_stream type unique unique_by until utf8bytelength values walk while with_entries`
- `@text @json @csv @tsv @html @uri @urid @sh @base64 @base64d`, also before a text

`label` and `break`, regular expressions, dates, `input`, `debug`, `env` and `halt` are not there yet. A filter that uses them is refused.

## Where it differs on purpose

- `NaN` in an input is refused, since it is no JSON.
- The message for a text that is no JSON is another one.
- The whole input is read before the first result is written, so jiku cannot follow a stream that goes on.
- jq stops with an error at values that nest 10,000 levels deep, and jiku goes on.
- `path(. as [$a] | .b)` and an assignment to such a filter work. jq refuses them.
- A whole number of more than 15 digits is compared by all its digits, as in jq, but one that was computed is not.
- The last digit of `sin`, `exp` and the like can be another one, as it can between two builds of jq.
- A range has at most 100,000,000 numbers, and all are made before the first is used: `limit(3; range(1; infinite))` gives the right answer and takes 6 GB. Inputs nest at most 1000 levels deep, and brackets in a filter about 500.
- Calls of functions nest at most 1000 levels deep, counted with the filters around them, so `walk` ends with an error at values of some 400 levels. A call that comes last does not count: `def f: if . > 1000000 then . else . + 1 | f end; 0 | f` works.

## Speed

Milliseconds and megabytes for 200,000 records in 32 MB, on an Apple silicon Mac, with jq 1.8.2 and jaq 3.2.0:

| Filter | jiku | jq | jaq |
| --- | --- | --- | --- |
| `.` | 172 ms, 330 MB | 1111 ms, 353 MB | 349 ms, 411 MB |
| `.[].owner.login` | 154 ms, 257 MB | 471 ms, 340 MB | 267 ms, 411 MB |
| `map(select(.active)) \| length` | 147 ms, 251 MB | 503 ms, 342 MB | 256 ms, 414 MB |
| `map(.price) \| add` | 137 ms, 257 MB | 492 ms, 350 MB | 247 ms, 418 MB |
| `group_by(.owner.login) \| map({login: .[0].owner.login, count: length})` | 303 ms, 315 MB | 854 ms, 367 MB | 412 ms, 452 MB |
| `sort_by(.name) \| .[0]` | 285 ms, 316 MB | 813 ms, 365 MB | 403 ms, 443 MB |

jiku loses where a long text grows by a few letters at each step of a `reduce`, since each step copies it: to add three letters 30,000 times takes 30 ms, and jq less than 5 ms.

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
