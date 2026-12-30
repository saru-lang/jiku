"""Shows that jiku writes a result before it reads on, and that many inputs take no more memory than few.

A pipe gets one input at a time, and the next only when the result of the last has come out. Each wait has LIMIT seconds.
"""

import argparse
import os
import re
import select
import subprocess
import sys
import tempfile
from pathlib import Path

LIMIT = 5
MOST = 3


def answers(command, steps):
    """What comes out for each input, before the next one goes in."""
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    out = process.stdout.fileno()
    try:
        for given, wanted in steps:
            os.write(process.stdin.fileno(), given.encode())
            got = b""
            while len(got) < len(wanted):
                if not select.select([out], [], [], LIMIT)[0]:
                    return f"{command[1:]} gives {got!r} for {given!r} and not yet {wanted!r}"
                part = os.read(out, 1 << 16)
                if not part:
                    break
                got += part
            if got != wanted.encode():
                return f"{command[1:]} gives {got!r} for {given!r} and not {wanted!r}"
    finally:
        process.kill()
        process.wait()
    return None


def memory(command):
    """The most that was resident, in bytes."""
    if sys.platform == "darwin":
        told = subprocess.run(["/usr/bin/time", "-l", *command], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True).stderr
        return int(re.search(r"(\d+)\s+maximum resident", told)[1])
    pid = os.posix_spawn(command[0], command, os.environ, file_actions=[(os.POSIX_SPAWN_OPEN, 1, "/dev/null", os.O_WRONLY, 0)])
    return os.wait4(pid, 0)[2].ru_maxrss * 1024


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jiku", required=True)
    jiku = str(Path(parser.parse_args().jiku).resolve())
    long = "[" + "1," * 100_000 + "1]"
    failed = [
        answers([jiku, "-c", "."], [("1\n", "1\n"), ('{"a":', ""), ("[2]}", '{"a":[2]}\n'), (" 3 4", "3\n"), ("\n", "4\n")]),
        answers([jiku, "-c", "[.,input]"], [("1 2\n", "[1,2]\n"), ("3\n", ""), ("4\n", "[3,4]\n")]),
        answers([jiku, "-nc", "inputs"], [("1\n", "1\n"), ('"a"', '"a"\n')]),
        answers([jiku, "-Rc", "."], [("a\n", '"a"\n'), ("b", ""), ("c\n", '"bc"\n')]),
        answers([jiku, "length"], [(long[:70_000], ""), (long[70_000:], "100001\n"), ("[]", "0\n")]),
        answers([jiku, "-c", "--stream", "."], [("[1]\n", "[[0],1]\n[[0]]\n"), ("2\n", "[[],2]\n")]),
    ]
    with tempfile.TemporaryDirectory() as directory:
        few, many = Path(directory, "few.json"), Path(directory, "many.json")
        row = '{"id": 1, "tags": ["a", "b"], "text": "' + "x" * 200 + '"}\n'
        few.write_text(row * 4_000)
        many.write_text(row * 200_000)
        for arguments in (["-c", "."], ["-nc", "reduce inputs as $x (0; . + 1)"], ["-Rr", "."]):
            a, b = (memory([jiku, *arguments, str(file)]) for file in (few, many))
            if b > MOST * a:
                failed.append(f"{arguments} takes {b / 1e6:.0f} MB for 200,000 inputs and {a / 1e6:.0f} MB for 4,000")
    failed = [line for line in failed if line]
    print("\n".join(failed) or "jiku follows its input")
    sys.exit(1 if failed else 0)


main()
