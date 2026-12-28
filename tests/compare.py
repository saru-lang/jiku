"""Runs jq and jiku on the same inputs, and names each difference in what they print and exit with."""

import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
COMPILE_ERROR = 3


def run(program, arguments, text):
    try:
        done = subprocess.run([program, *arguments], input=text, capture_output=True, timeout=5)
    except subprocess.TimeoutExpired:
        return b"", ["timeout"], None
    return done.stdout, messages(done.stderr), done.returncode


def messages(errors):
    """What went wrong, without the place, and without why a text is no JSON, which each says in its way."""
    found = []
    for line in errors.decode("utf-8", "replace").splitlines():
        line = re.sub(r"^(jq|jiku): ", "", line)
        line = re.sub(r"^error \(at [^)]*\)", "error", line)
        if line.startswith("parse error"):
            line = "parse error"
        found.append(re.sub(r"^error: .* \(while parsing .*", "error: not JSON", line))
    return found


def lines(name):
    return [line for line in (HERE / name).read_text().splitlines() if line]


def compare(options, case):
    arguments, text = case
    theirs = run(options.jq, arguments, text)
    ours = run(options.jiku, arguments, text)
    if theirs[2] is None:
        return f"{' '.join(arguments)}\n  jq takes too long, so this compares nothing"
    if theirs[2] in (2, COMPILE_ERROR):
        theirs, ours = theirs[::2], ours[::2]
    if theirs == ours:
        return None
    return f"{' '.join(arguments)}\n  jq:   {theirs}\n  jiku: {ours}"


def suite(path):
    """The cases of jq's own tests: a filter, an input and the outputs, with empty lines between."""
    for block in re.split(r"\n\s*\n", path.read_text()):
        case = [line for line in block.splitlines() if not line.startswith("#")]
        if len(case) >= 2 and not case[0].startswith("%%"):
            yield case[0], case[1], case[2:]


def check(options, case):
    program, text, wanted = case
    out, _, status = run(options.jiku, ["-c", "--", program], text.encode())
    if status == COMPILE_ERROR:
        return "left out", program
    expected = "\n".join(wanted).encode()
    if normal(options, out) == normal(options, expected):
        return "same", program
    return "other", f"{program}\n  input:  {text}\n  wanted: {expected}\n  jiku:   {out}"


def normal(options, text):
    """The suite asks for equal values, so 2.0 is 2 and members have no order."""
    return run(options.jq, ["-cS", 'walk(if type == "number" then . + 0 end)'], text)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jq", default="jq")
    parser.add_argument("--jiku", required=True)
    parser.add_argument("--suite", type=Path, help="tests/jq.test of the source of jq")
    options = parser.parse_args()
    inputs = (HERE / "inputs.json").read_bytes()
    cases = [(["-c", program], inputs) for program in lines("filters.txt")]
    cases += [(line.split(" "), inputs) for line in lines("commands.txt")]
    with ThreadPoolExecutor(4) as pool:
        differences = [d for d in pool.map(lambda case: compare(options, case), cases) if d]
        print(f"{len(cases) - len(differences)} of {len(cases)} commands give the same")
        if options.suite:
            results = list(pool.map(lambda case: check(options, case), suite(options.suite)))
            known = set(lines("differences.txt"))
            for kind in ("same", "other", "left out"):
                print(f"jq.test, {kind}: {sum(k == kind for k, _ in results)}")
            differences += [
                text for kind, text in results if kind == "other" and text.split("\n")[0] not in known
            ]
    print("\n".join(differences))
    sys.exit(1 if differences else 0)


main()
