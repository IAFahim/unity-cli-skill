import re
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree


def read_tests(path):
    result = ElementTree.parse(path).getroot()
    if result.tag != "test-run":
        raise ValueError("expected an NUnit test-run")
    counts = {
        key: int(result.attrib[key])
        for key in ("total", "passed", "failed", "skipped", "inconclusive")
    }
    outcomes = Counter(test.get("result") for test in result.iter("test-case"))
    expected = {key.capitalize(): value for key, value in counts.items() if key != "total" and value}
    if dict(outcomes) != expected or sum(expected.values()) != counts["total"]:
        raise ValueError("NUnit test cases and summary disagree")
    unresolved = [
        f"{case.get('result')} {case.get('fullname') or case.get('name') or '(unnamed)'}"
        for case in result.iter("test-case") if case.get("result") in {"Failed", "Inconclusive"}
    ]
    return counts, result.get("result"), unresolved


def validate(op, exit_code, log_path, results_path):
    csharp = re.compile(r"\berror CS\d+\b", re.IGNORECASE)
    burst = re.compile(r"\berror BC\d+\b", re.IGNORECASE)
    own_warning = re.compile(r"(?:^|[/\\])(?:Assets|Packages|libs)[/\\].*\bwarning [A-Z]+\d+\b")
    failure = re.compile(r"scripts have compiler errors|aborting batchmode due to failure|no valid Unity Editor licen[cs]e", re.IGNORECASE)
    errors = Counter()
    logged = False
    completed = False
    problems = []
    fields = [f"{op} exit={exit_code}"]
    if exit_code != 0:
        problems.append("Unity exited unsuccessfully")
    try:
        with Path(log_path).open(encoding="utf-8", errors="replace") as log:
            for line in log:
                logged = True
                errors["C#"] += bool(csharp.search(line))
                errors["Burst"] += bool(burst.search(line))
                errors["warning"] += bool(own_warning.search(line))
                errors["failure"] += bool(failure.search(line))
                completed |= (
                    "Exiting batchmode successfully now!" in line
                    or "Batchmode quit successfully invoked - shutting down!" in line
                )
                if op.startswith("method:"):
                    completed |= line.strip() == "Cleanup CoreCLR"
            if not logged:
                problems.append("empty Unity log")
    except OSError as error:
        problems.append(f"missing or unreadable Unity log ({error.strerror})")

    fields.extend((f"errorCS={errors['C#']}", f"errorBurst={errors['Burst']}", f"warnings={errors['warning']}"))
    if errors["C#"] or errors["Burst"] or errors["failure"]:
        problems.append("Unity logged errors")
    if errors["warning"]:
        problems.append("Unity logged project warnings")

    if op in {"EditMode", "PlayMode"}:
        try:
            counts, outcome, unresolved = read_tests(results_path)
            fields.extend(f'{key}="{value}"' for key, value in counts.items())
            if counts["passed"] < 1:
                problems.append("no tests passed")
            if unresolved:
                problems.extend(unresolved[:10])
            if outcome not in {"Passed", "Skipped", "Skipped:Ignored"}:
                problems.append(f"NUnit reported {outcome}")
        except (ElementTree.ParseError, OSError, KeyError, ValueError) as error:
            problems.append(f"missing or invalid NUnit results ({error})")
        fields.append(f"results={results_path}")
    elif not completed:
        problems.append("Unity did not record a completed batch run")

    if problems:
        fields.append("failed: " + ", ".join(problems))
    fields.append(f"log={log_path}")
    print(" ".join(fields))
    return 1 if problems else 0


if __name__ == "__main__":
    op, exit_code, log_path, results_path = sys.argv[1:]
    sys.exit(validate(op, int(exit_code), log_path, results_path))
