# jiku

jiku reads JSON and changes, selects and prints parts of it, with the language and the options of [jq](https://jqlang.org). It is for people and scripts that use jq today, and has no ties to that project.

It is written in [Saru](https://github.com/saru-lang/saru), whose compiler proves for every input and every filter that

- what jiku writes is, byte for byte, what [its spec](spec.sa) says,
- each filter ends,
- nothing outside of the data is read, and no number overflows unnoticed.

That jq gives the same is no proof but [a comparison](tests/compare.py), of 245 commands on 57 inputs each and of jq's own tests.

## Build

No version has been released yet. With Saru 0.4.1:

```sh
git clone https://github.com/saru-lang/jiku.git
cd jiku
saru build -o jiku .
```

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
- `if`, `try`, `catch`, `error`, `. as $x`, `$x` from `--arg` and `--argjson`
- `add all any arrays abs ascii_downcase ascii_upcase booleans ceil contains empty endswith explode first flatten floor from_entries fromjson group_by has implode in inside isempty iterables join keys keys_unsorted last length ltrim ltrimstr map max max_by min min_by nth nulls numbers objects range recurse reverse round rtrim rtrimstr scalars select sort sort_by split sqrt startswith strings to_entries tojson tonumber tostring trim type unique unique_by utf8bytelength values with_entries`

Assignments such as `=` and `|=`, `reduce`, `def`, regular expressions, and formats such as `@csv` are not there yet. A filter that uses them is refused.

## Where it differs on purpose

- `NaN` in an input is refused, since it is no JSON.
- The message for a text that is no JSON is another one.
- All inputs are read before the first result is written, so it cannot follow a stream that goes on.
- A range has at most 100,000,000 numbers, and values and filters nest at most 1000 levels deep.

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
