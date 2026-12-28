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
| `.` | 172 ms, 330 MB | 1111 ms, 353 MB | 349 ms, 411 MB |
| `.[].owner.login` | 154 ms, 257 MB | 471 ms, 340 MB | 267 ms, 411 MB |
| `map(select(.active)) \| length` | 147 ms, 251 MB | 503 ms, 342 MB | 256 ms, 414 MB |
| `map(.price) \| add` | 137 ms, 257 MB | 492 ms, 350 MB | 247 ms, 418 MB |
| `group_by(.owner.login) \| map({login: .[0].owner.login, count: length})` | 303 ms, 315 MB | 854 ms, 367 MB | 412 ms, 452 MB |
| `sort_by(.name) \| .[0]` | 285 ms, 316 MB | 813 ms, 365 MB | 403 ms, 443 MB |

jiku loses where an object serves as a table with thousands of members, since [it looks for a name one by one](https://github.com/saru-lang/jiku/issues/4). To fill one with 5,000 members takes 60 ms and jq 5 ms, and the gap grows with the size. A long text that grows by a few letters at each step of a `reduce` is copied each time.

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
