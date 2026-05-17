from __future__ import annotations

import argparse
from pathlib import Path

from satlution_mail.config import ensure_runtime_directories, load_config, validate_external_paths
from satlution_mail.evaluate import evaluate_solver
from satlution_mail.rules import check_compliance, check_rule_placeholders
from satlution_mail.runner import run


def main() -> None:
    parser = argparse.ArgumentParser(prog="satlution-mail")
    parser.add_argument("--config", default="configs/runtime.toml")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("run")

    evaluate_parser = subparsers.add_parser("evaluate")
    evaluate_parser.add_argument("solver_dir")

    rules_parser = subparsers.add_parser("audit-rules")
    rules_parser.add_argument("solver_dir")

    args = parser.parse_args()
    config = load_config(Path(args.config))
    ensure_runtime_directories(config)

    if args.command == "run":
        run(config)
    elif args.command == "evaluate":
        validate_external_paths(config)
        evaluate_solver(config, Path(args.solver_dir))
    elif args.command == "audit-rules":
        check_rule_placeholders(config)
        check_compliance(config, Path(args.solver_dir))
    else:
        raise ValueError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()

