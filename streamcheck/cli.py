"""StreamCheck command-line interface. 0 = passed, 1 = difference, 2 = usage/input error."""

from __future__ import annotations

import argparse
import contextlib
import math
import sys
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

from . import __version__
from .adapter import Adapter
from .chunks import DEFAULT_MATRIX, Plan
from .compare import compare_runs
from .engine import Result, analyze, minimize
from .model import FORMATS, MAX_FILE, MAX_INPUT, PARSERS, Case, loads, normalize
from .reports import (
    catalog,
    dump,
    example,
    export_repro,
    html_report,
    json_summary,
    junit,
    verify_corpus,
    write_text,
)
from .sweep import groups, partitions, summarize


def _count(n: int, noun: str) -> str:
    return f"{n} {noun}{'' if n == 1 else 's'}"


def _reports(p: argparse.ArgumentParser) -> None:
    p.add_argument("--json", metavar="FILE", help="JSON report, or - for stdout")
    p.add_argument("--html", metavar="FILE", type=Path, help="standalone interactive HTML report")
    p.add_argument("--junit", metavar="FILE", type=Path, help="JUnit XML for CI")
    p.add_argument("--quiet", "-q", action="store_true", help="print only failures and totals")


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="streamcheck", description="Offline debugger for streamed LLM tool calls."
    )
    p.add_argument("--version", action="version", version=f"StreamCheck {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    ui = sub.add_parser("ui", help="start the loopback-only browser debugger")
    ui.add_argument("--port", type=int, default=0, help="default: choose a free loopback port")
    ui.add_argument("--open", action="store_true", help="open the default browser")
    examples = sub.add_parser("examples", help="list or copy offline fixtures")
    examples.add_argument("--export", type=Path, metavar="DIR")
    corpus = sub.add_parser("corpus", help="verify built-in diagnoses against the case catalog")
    _reports(corpus)
    diff = sub.add_parser(
        "diff", help="compare two versioned cases with identical input and baseline"
    )
    diff.add_argument("before", help="*.case.json file or built-in example ID")
    diff.add_argument("after", help="*.case.json file or built-in example ID")
    diff.add_argument(
        "--allow-rechunk", action="store_true", help="explicitly allow different chunk boundaries"
    )
    diff.add_argument("--json", metavar="FILE", help="JSON diff, or - for stdout")
    diff.add_argument("--html", type=Path, metavar="FILE", help="portable comparison report")
    replay = sub.add_parser(
        "replay", help="reproduce a saved run and verify its diagnostic signature"
    )
    replay.add_argument("files", nargs="+", type=Path)
    _reports(replay)
    check = sub.add_parser("check", help="check raw model text, SSE, NDJSON or *.case.json")
    check.add_argument(
        "files", type=Path, nargs="*", help="file(s), case directory, or - for stdin"
    )
    check.add_argument(
        "--example", action="append", default=[], metavar="ID", help="use a bundled case"
    )
    check.add_argument("--format", choices=FORMATS)
    check.add_argument(
        "--expect", type=Path, help="independent non-streaming response or expected call array"
    )
    check.add_argument(
        "--require-baseline", action="store_true", help="fail wire-only consistency checks"
    )
    check.add_argument(
        "--ignore-ids", action="store_true", help="ignore ID differences across separate requests"
    )
    check.add_argument(
        "--parser",
        choices=PARSERS,
        help="native reference parser, or a single/merge fault simulation",
    )
    runs = check.add_mutually_exclusive_group()
    runs.add_argument(
        "-s",
        "--strategy",
        action="append",
        metavar="SPEC",
        help="repeatable: full, char, chars:N, bytes:N, random:MAX:SEED, cuts:A,B",
    )
    runs.add_argument("--matrix", action="store_true", help="exercise six chunk strategies")
    runs.add_argument(
        "--sweep", action="store_true", help="full + every single byte cut (up to 1024 bytes)"
    )
    check.add_argument(
        "--adapter", type=Path, help="explicitly execute a trusted local Python parser adapter"
    )
    check.add_argument(
        "--adapter-python", default=sys.executable, help="isolated interpreter for --adapter"
    )
    check.add_argument(
        "--timeout", type=float, default=20, help="adapter timeout per run (seconds)"
    )
    check.add_argument(
        "--repro", type=Path, metavar="DIR", help="save failing cases and unittest reproductions"
    )
    check.add_argument(
        "--record",
        type=Path,
        metavar="FILE.case.json",
        help="save one run, including successful runs",
    )
    check.add_argument(
        "--minimize", action="store_true", help="reduce cuts in --repro, preserving the failure"
    )
    check.add_argument("--budget", type=int, default=64, help="maximum shrink attempts per failure")
    _reports(check)
    return p


def _cases(args: argparse.Namespace) -> Iterator[Case]:
    for slug in args.example:
        yield example(slug)
    stdin_read = False
    for path in args.files:
        if str(path) == "-":
            if stdin_read:
                raise ValueError("stdin may be used only once")
            stdin_read = True
            yield Case(sys.stdin.buffer.read(MAX_INPUT + 1), "stdin")
        elif path.is_dir():
            found = sorted(path.rglob("*.case.json"))
            if not found:
                raise ValueError(f"no *.case.json files in {path}")
            for item in found:
                yield Case.read(item)
        else:
            yield Case.read(path)


def _plans(case: Case, args: argparse.Namespace) -> Iterator[Plan]:
    if args.sweep:
        yield from partitions(case)
    elif args.matrix or args.strategy:
        for spec in DEFAULT_MATRIX if args.matrix else args.strategy:
            yield case.plan(spec)
    else:
        yield case.plan()


def _run_checks(args: argparse.Namespace) -> list[Result]:
    cases = list(_cases(args))
    if not cases:
        raise ValueError("provide a path, - or --example ID")
    if args.expect:
        if len(cases) != 1 or args.expect.stat().st_size > MAX_FILE:
            raise ValueError("--expect requires one input and a baseline up to 16 MiB")
        expected = normalize(loads(args.expect.read_text(encoding="utf-8-sig")))
        cases[0] = replace(cases[0], expected=expected)
    if args.minimize and not args.repro:
        raise ValueError("--minimize requires --repro DIR")
    if not 1 <= args.budget <= 500 or not math.isfinite(args.timeout) or args.timeout <= 0:
        raise ValueError("invalid timeout or shrink budget")
    if args.record and not args.record.name.endswith(".case.json"):
        raise ValueError("--record file must end with .case.json")
    if args.adapter and args.parser not in (None, "native"):
        raise ValueError("choose --adapter or a simulated parser")
    adapter = Adapter(args.adapter, args.adapter_python, args.timeout) if args.adapter else None
    results = []
    for original in cases:
        if (
            original.recording
            and (args.matrix or args.sweep or args.strategy)
            and not (adapter or args.parser)
        ):
            raise ValueError(
                "recorded deltas have fixed boundaries. Use --parser native or --adapter SCRIPT to re-parse"
            )
        baseline = original.expected
        if original.recording and args.parser and not adapter and baseline is None:
            # Match the UI when re-parsing a recording with the reference parser.
            # Validating the recording also checks its original byte boundaries.
            baseline = analyze(original, trace=False).expected
        case = replace(
            original,
            expected=baseline,
            format=args.format or original.format,
            parser=args.parser or ("native" if adapter else original.parser),
            recording=None if args.parser or adapter else original.recording,
        )
        for plan in _plans(case, args):
            result = analyze(
                case,
                plan=plan,
                adapter=adapter,
                ignore_ids=args.ignore_ids,
                require_baseline=args.require_baseline,
                # Keep field locations identical for JSON, JUnit and HTML, even
                # when the same invocation writes more than one report format.
                trace=not args.sweep or bool(args.html or args.json or args.junit),
            )
            results.append(result)
            if not result.ok and args.repro:
                best, attempts = (
                    minimize(result, adapter=adapter, budget=args.budget)
                    if args.minimize
                    else (result, 0)
                )
                path = export_repro(best, args.repro)
                shrink = (
                    f" · {len(plan.ends)} → {_count(len(best.plan.ends), 'chunk')}, "
                    f"{_count(attempts, 'trial')}"
                    if attempts
                    else ""
                )
                print(f"Repro  {path}{shrink}", file=sys.stderr)
    if args.record:
        if len(results) != 1:
            raise ValueError("--record requires exactly one case and strategy")
        write_text(args.record, dump(results[0].reproduction()))
    return results


def _saved_run(case: Case) -> Result:
    return analyze(
        case,
        ignore_ids=case.reproduction.get("ignore_ids") is True,
        require_baseline=case.reproduction.get("require_baseline") is True,
    )


def _diff(args: argparse.Namespace) -> int:
    def load_case(name: str) -> Result:
        return _saved_run(Case.read(Path(name)) if Path(name).exists() else example(name))

    left, right = load_case(args.before), load_case(args.after)
    comparison = compare_runs(left, right, allow_rechunk=args.allow_rechunk)
    if args.json:
        if args.json == "-":
            sys.stdout.write(dump(comparison))
        else:
            write_text(Path(args.json), dump(comparison))
    if args.html:
        write_text(args.html, html_report([left, right]))
    if args.json != "-":
        print(
            f"{comparison['status'].upper()}  {len(left.out.calls)} → "
            f"{_count(len(right.out.calls), 'call')}"
        )
        for sign, result in (("-", left), ("+", right)):
            codes = ", ".join(f["code"] for f in result.out.findings) or "PASS"
            print(f"{sign} {result.engine} {result.version} · {result.plan.spec} · {codes}")
    return int(not right.ok)


def _replay(paths: list[Path]) -> tuple[list[Result], dict[int, str]]:
    results = []
    errors: dict[int, str] = {}
    for path in paths:
        case = Case.read(path)
        repro = case.reproduction
        if "signature" not in repro:
            raise ValueError(f"{path} has no saved diagnosis. Use check instead")
        result = _saved_run(case)
        results.append(result)
        if (
            repro["signature"] != [list(row) for row in result.signature]
            or repro.get("sha256") != result.report(trace=False)["sha256"]
        ):
            errors[len(results) - 1] = f"{path}: input or diagnostic signature changed"
    return results, errors


def _source_summary(source: dict) -> str:
    label = {
        "value": "Value",
        "parent_close": "Parent closing delimiter",
        "syntax": "JSON error position",
        "end": "Last argument character",
    }[source["kind"]]
    locations = []
    for part in source["ranges"][:3]:
        first, last = part["first_chunk"], part["last_chunk"]
        chunks = f"#{first}" if first == last else f"#{first}–#{last}"
        locations.append(f"[{part['start']}, {part['end']}) {chunks}")
    if source["total_ranges"] > len(locations):
        locations.append(f"+{source['total_ranges'] - len(locations)} more")
    return f"{label} · bytes and chunks · " + " · ".join(locations)


def _output(args: argparse.Namespace, results: list[Result], errors: dict[int, str]) -> None:
    checking = args.command == "check"
    sweeping = checking and args.sweep
    scans = [summarize(group) for group in groups(results)] if sweeping else []
    if args.json:
        report = json_summary(results, trace=not sweeping)
        if scans:
            report["scans"] = scans
        if not checking:
            report["verification_errors"] = list(errors.values())
        if args.json == "-":
            sys.stdout.write(dump(report))
        else:
            write_text(Path(args.json), dump(report))
    if args.junit:
        write_text(args.junit, junit(results, None if checking else errors))
    if args.html:
        write_text(args.html, html_report(results, sweep=sweeping, demo=args.command == "corpus"))
    if args.json != "-":
        for scan in scans:
            print(
                f"Split scan · {scan['name']} · {scan['splits']} splits · {scan['passed']} passed · "
                f"{scan['failed']} failed · {scan['changed']} differ from the one-chunk diagnosis"
            )
            if not args.quiet:
                for band in scan["bands"][:16]:
                    label = str(band["first"])
                    if band["first"] != band["last"]:
                        label += f"–{band['last']}"
                    print(f"      Split after byte {label}  {', '.join(band['codes']) or 'PASS'}")
                if len(scan["bands"]) > 16:
                    print("      More intervals available in --json or --html")
        for i, r in enumerate(results):
            if sweeping and len(r.plan.ends) > 1:
                continue
            if args.quiet and (r.ok if checking else i not in errors):
                continue
            calls = _count(len(r.out.calls), "call")
            if r.expected is not None:
                calls = f"{len(r.out.calls)}/{_count(len(r.expected), 'call')}"
            print(
                f"{'PASS' if r.ok else 'FAIL'}  {r.case.name} · {r.engine} {r.version} · {r.plan.label} · "
                f"{_count(len(r.plan.ends), 'chunk')} · {calls} · {r.oracle}"
            )
            for finding in r.out.findings[:8]:
                print(
                    f"      {finding['code']} @ chunk {finding['chunk']}, byte {finding['end']}  "
                    f"{finding['message']}"
                )
                if "argument_source" in finding:
                    print("        " + _source_summary(finding["argument_source"]))
            if r.out.issue_count > 8:
                print(f"      … {r.out.issue_count - 8} more")
        n = len(results)
        failed = sum(not r.ok for r in results)
        print(f"{_count(n, 'run')} · {n - failed} passed · {failed} with findings")
        if not checking:
            print(f"Verified diagnoses: {n - len(errors)}/{n}")
        elif any(r.oracle == "wire-replay" for r in results):
            print(
                "wire-replay: packetization consistency only. Use --expect to detect upstream omissions."
            )
    for message in errors.values():
        print(message, file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "ui":
            from .server import serve

            serve(args.port, args.open)
            return 0
        if args.command == "examples":
            for item in catalog():
                print(f"{item['id']:<22} {item['format']:<9} {item['category']:<12} {item['name']}")
                if args.export:
                    target = args.export / (item["id"] + ".case.json")
                    if target.exists():
                        raise ValueError(f"refusing to overwrite {target}")
                    write_text(target, dump(example(item["id"]).as_dict()))
            return 0
        if args.command == "diff":
            return _diff(args)
        errors: dict[int, str] = {}
        if args.command == "corpus":
            results, errors = verify_corpus()
        elif args.command == "replay":
            results, errors = _replay(args.files)
        else:
            results = _run_checks(args)
        _output(args, results, errors)
        return int(bool(errors) or (args.command == "check" and any(not r.ok for r in results)))
    except BrokenPipeError:
        with contextlib.suppress(OSError):
            sys.stdout.close()
        return 2
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        print(f"streamcheck: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
