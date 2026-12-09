#!/usr/bin/env python3
import argparse
import copy
import json
import shlex
import subprocess
import sys
from pathlib import Path

VECTORS = Path(__file__).resolve().parent / "vectors"
SUITES = ("documents", "compatibility", "canonicalization", "signatures")


def pointer(path: str) -> list[str]:
    return [part.replace("~1", "/").replace("~0", "~") for part in path[1:].split("/")]


def apply_patch(document, operations):
    result = copy.deepcopy(document)
    for operation in operations:
        *parents, last = pointer(operation["path"])
        target = result
        for key in parents:
            target = target[int(key)] if isinstance(target, list) else target[key]
        op = operation["op"]
        if isinstance(target, list):
            index = len(target) if last == "-" else int(last)
            if op == "add":
                target.insert(index, operation["value"])
            elif op == "remove":
                del target[index]
            else:
                target[index] = operation["value"]
        elif op == "remove":
            del target[last]
        else:
            target[last] = operation["value"]
    return result


def requests(suites):
    for suite in suites:
        data = json.loads((VECTORS / f"{suite}.json").read_text())
        for vector in data["vectors"]:
            request = {"suite": suite, "id": vector["id"]}
            if suite == "documents":
                request |= {"kind": vector["kind"], "document": vector["document"]}
            elif suite == "compatibility":
                after = apply_patch(data["base"], vector["patch"])
                request |= {"before": data["base"], "after": after}
            elif suite == "canonicalization":
                request |= {"input": vector["input"]}
            else:
                request |= {
                    "payload": vector["payload"],
                    "signature": vector["signature"],
                    "keys": vector["keys"],
                }
            yield vector, request


def judge(suite, expect, answer):
    if not isinstance(answer, dict):
        return ["the answer is not a JSON object"], []
    if "error" in answer:
        return [f"the adapter answered with an error: {answer['error']}"], []
    failures: list[str] = []
    notes: list[str] = []
    if suite == "documents":
        if answer.get("valid") is not expect["valid"]:
            failures.append(f"valid: expected {expect['valid']}, got {answer.get('valid')!r}")
        elif not expect["valid"]:
            wanted = {p["path"] for p in expect["problems"]}
            got = {p.get("path") for p in answer.get("problems", []) if isinstance(p, dict)}
            if not wanted <= got:
                notes.append(f"problem paths: expected {sorted(wanted)}, got {sorted(got)}")
    elif suite == "compatibility":
        for key in ("class", "bump", "notice"):
            if answer.get(key) != expect[key]:
                failures.append(f"{key}: expected {expect[key]!r}, got {answer.get(key)!r}")
    elif suite == "canonicalization":
        if answer.get("canonical") != expect["canonical"]:
            failures.append(
                f"canonical: expected {expect['canonical']!r}, got {answer.get('canonical')!r}"
            )
    else:
        for key in ("ok", "kid", "reason"):
            if key in expect and answer.get(key) != expect[key]:
                failures.append(f"{key}: expected {expect[key]!r}, got {answer.get(key)!r}")
    return failures, notes


def run(adapter: str, suites, out) -> int:
    process = subprocess.Popen(
        shlex.split(adapter),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    assert process.stdin and process.stdout
    passed = failed = 0
    try:
        for vector, request in requests(suites):
            process.stdin.write(json.dumps(request) + "\n")
            process.stdin.flush()
            line = process.stdout.readline()
            if not line:
                print(
                    f"FAIL {request['suite']}/{vector['id']}: the adapter stopped answering",
                    file=out,
                )
                failed += 1
                break
            try:
                answer = json.loads(line)
            except json.JSONDecodeError:
                answer = None
            failures, notes = judge(request["suite"], vector["expect"], answer)
            label = f"{request['suite']}/{vector['id']}"
            if failures:
                failed += 1
                print(f"FAIL {label}: {vector['description']}", file=out)
                for failure in failures:
                    print(f"     {failure}", file=out)
            else:
                passed += 1
                print(f"ok   {label}", file=out)
            for note in notes:
                print(f"     note: {note}", file=out)
    finally:
        process.stdin.close()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
    print(f"\n{passed} passed, {failed} failed", file=out)
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Lithos Interchange conformance suite")
    parser.add_argument("--adapter", required=True, help="the command that runs your adapter")
    parser.add_argument("--suite", action="append", choices=SUITES, help="run only this suite")
    args = parser.parse_args()
    return run(args.adapter, args.suite or SUITES, sys.stdout)


if __name__ == "__main__":
    sys.exit(main())
