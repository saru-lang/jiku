#!/bin/sh
# Measures jiku, jq and jaq on a file of 200,000 records: tests/measure.sh PATH_OF_JIKU
set -e
jiku=$1
directory=$(mktemp -d)
trap 'rm -rf "$directory"' EXIT
python3 - "$directory/records.json" <<'PYTHON'
import json, random, sys

random.seed(1)
words = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda".split()
records = [
    {
        "id": i,
        "name": " ".join(random.choices(words, k=3)),
        "price": round(random.random() * 1000, 2),
        "tags": random.choices(words, k=3),
        "active": random.random() < 0.5,
        "owner": {"login": random.choice(words) + str(i % 997), "email": None},
    }
    for i in range(200_000)
]
with open(sys.argv[1], "w") as file:
    json.dump(records, file)
PYTHON
for filter in '.' '.[].owner.login' 'map(select(.active)) | length' 'map(.price) | add' \
    'group_by(.owner.login) | map({login: .[0].owner.login, count: length})' 'sort_by(.name) | .[0]'; do
    hyperfine --shell none --warmup 1 --runs 3 --style none --export-json "$directory/result.json" \
        "$jiku -c '$filter' $directory/records.json" \
        "jq -c '$filter' $directory/records.json" \
        "jaq -c '$filter' $directory/records.json"
    jq -r --arg filter "$filter" '
        [($filter | gsub("\\|"; "\\|"))] + [.results[].summary
            | "\(.time_wall_clock.median * 1000 | round) ms, \(.memory_peak_resident.max / 1e6 | round) MB"]
        | "| `\(.[0])` | \(.[1]) | \(.[2]) | \(.[3]) |"' "$directory/result.json"
done
