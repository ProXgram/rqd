"""Command line interface for the RQD health plan comparison suite."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .comparator import compare_plans, summarize_comparison
from .health_plan import HealthPlan
from .summary_parser import parse_summary_file


def _load_json(path: str | Path) -> Mapping[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _load_plan(path: str | Path) -> HealthPlan:
    data = _load_json(path)
    return HealthPlan.from_dict(data)


def _load_usage(path: str | Path) -> Mapping[str, float]:
    data = _load_json(path)
    if not isinstance(data, Mapping):  # pragma: no cover - defensive
        raise ValueError("Usage profile must be a JSON object")
    return data  # type: ignore[return-value]


def _cmd_estimate(args: argparse.Namespace) -> int:
    plan = _load_plan(args.plan)
    usage = _load_usage(args.usage)
    summary = plan.estimate_yearly_cost(usage)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    plans = [_load_plan(path) for path in args.plans]
    usage = _load_usage(args.usage)
    table = compare_plans(plans, usage)
    if args.json:
        print(json.dumps(table, indent=2, sort_keys=True))
    else:
        print(summarize_comparison(table))
    return 0


def _cmd_from_sob(args: argparse.Namespace) -> int:
    plan = parse_summary_file(args.sob)
    if args.name:
        plan = plan.update(name=args.name)
    if args.export:
        Path(args.export).write_text(json.dumps(plan.to_dict(), indent=2), encoding="utf-8")
    if args.usage:
        usage = _load_usage(args.usage)
        summary = plan.estimate_yearly_cost(usage)
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(json.dumps(plan.to_dict(), indent=2, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    estimate_parser = subparsers.add_parser("estimate", help="Estimate yearly cost for a single plan")
    estimate_parser.add_argument("plan", help="Path to a JSON plan definition")
    estimate_parser.add_argument("usage", help="Path to a JSON usage profile")
    estimate_parser.set_defaults(func=_cmd_estimate)

    compare_parser = subparsers.add_parser("compare", help="Compare multiple plans")
    compare_parser.add_argument("plans", nargs="+", help="Plan JSON files to compare")
    compare_parser.add_argument("--usage", required=True, help="Usage profile JSON file")
    compare_parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    compare_parser.set_defaults(func=_cmd_compare)

    sob_parser = subparsers.add_parser("from-sob", help="Parse a Summary of Benefits text file")
    sob_parser.add_argument("sob", help="Path to the Summary of Benefits text file")
    sob_parser.add_argument("--usage", help="Optional usage profile JSON to immediately estimate costs")
    sob_parser.add_argument("--name", help="Override the plan name from the SOB")
    sob_parser.add_argument("--export", help="Write the parsed plan definition to a JSON file")
    sob_parser.set_defaults(func=_cmd_from_sob)

    return parser


def main(argv: Iterable[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover - CLI hook
    raise SystemExit(main())
