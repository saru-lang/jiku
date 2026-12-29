"""Counts the instructions of jiku for each filter of costs.txt, at a size N and at 4 N.

A line has N, a filter that makes the input or "-" for none, and the filter. A filter that takes more than GROWTH times
as much for 4 N does not grow in step with N, and fails. One that is known to do so has the number of its issue at the
end of the line, and fails when it is repaired, so that the number goes.

With --beside, other programs are counted too, such as jq, jaq or the jiku before a change. They decide nothing, and are
stopped after LIMIT seconds, shown as "-".
"""

import argparse
import os
import re
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
GROWTH = 5.5
LIMIT = 20
RUNS = 3 if sys.platform == "darwin" else 1


def instructions(program, arguments, limit=None):
    """Counted, so other work on the machine changes nothing. Linux on a virtual machine has no counter but valgrind."""
    if sys.platform == "darwin":
        command, pattern = ["/usr/bin/time", "-l"], r"(\d+)\s+instructions retired"
    else:
        command, pattern = ["valgrind", "--tool=cachegrind", "--cache-sim=no", "--cachegrind-out-file=/dev/null"], r"I\s+refs:\s+([\d,]+)"
    # A session of its own, so that the program ends with the one that counts for it.
    done = subprocess.Popen(
        [*command, program, *arguments],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, start_new_session=True,
    )
    try:
        _, told = done.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(done.pid, signal.SIGKILL)
        done.communicate()
        return None
    found = re.search(pattern, told)
    if done.returncode or not found:
        return None
    return int(found[1].replace(",", ""))


def least(program, arguments):
    """A busy machine adds some to a run on macOS, so the least of several counts. valgrind always counts the same."""
    counts = [instructions(program, arguments) for _ in range(RUNS)]
    return None if None in counts else min(counts)


def cost(options, directory, case, program, size):
    number, (_, source, text, _) = case
    arguments = ["-nc", text.replace("N", str(size))]
    if source != "-":
        path = directory / f"{number}-{size}.json"
        arguments = ["-c", arguments[1], str(path)]
    return least(program, arguments) if program == options.jiku else instructions(program, arguments, LIMIT)


def prepare(options, directory, case):
    number, (size, source, _, _) = case
    if source != "-":
        for each in (size, 4 * size):
            with open(directory / f"{number}-{each}.json", "wb") as file:
                subprocess.run([options.jq, "-nc", source.replace("N", str(each))], stdout=file, check=True)


def measure(options, directory, idle, case):
    prepare(options, directory, case)
    size, _, text, known = case[1]
    few = cost(options, directory, case, options.jiku, size)
    many = {name: cost(options, directory, case, name, 4 * size) for name in idle}
    jiku = options.jiku
    if few is None or many[jiku] is None:
        return f"{text}: no result", True
    growth = (many[jiku] - idle[jiku]) / max(few - idle[jiku], idle[jiku] / 10)
    counts = " | ".join("-" if many[name] is None else f"{many[name] / 1e6:.1f}" for name in idle)
    shown = text.replace("|", "\\|")
    return f"| `{shown}` | {4 * size} | {counts} | {growth:.1f} {known} |", (growth > GROWTH) != bool(known)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jiku", required=True)
    parser.add_argument("--jq", default="jq", help="makes the inputs")
    parser.add_argument("--beside", action="append", default=[], metavar="PROGRAM")
    options = parser.parse_args()
    lines = [line.split("\t") for line in (HERE / "costs.txt").read_text().splitlines() if line]
    cases = list(enumerate((int(size), source, text, "".join(known)) for size, source, text, *known in lines))
    programs = [options.jiku, *options.beside]
    idle = {name: least(name, ["-n", "1"]) for name in programs}
    with tempfile.TemporaryDirectory() as directory, ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda case: measure(options, Path(directory), idle, case), cases))
    print("Millions of instructions, and how many times those of a quarter of the size\n")
    print("| Filter | N | " + " | ".join(["jiku", *(Path(name).name for name in options.beside)]) + " | grows |")
    print("| --- " * (len(programs) + 3) + "|")
    print(f"| start | | {' | '.join(f'{count / 1e6:.1f}' for count in idle.values())} | |")
    print("\n".join(line for line, _ in results))
    failed = [line for line, isBad in results if isBad]
    print(f"\n{len(cases) - len(failed)} of {len(cases)} are as costs.txt says")
    print("\n".join(failed))
    sys.exit(1 if failed else 0)


main()
