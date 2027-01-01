"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from recurve import demo
from recurve.metrics import Metrics, UnknownAccount, WarehouseNotReady
from recurve.transform import BuildFailed, build
from recurve.warehouse import ROOT, load_raw, warehouse_path

SNAPSHOT = ROOT / "web" / "src" / "data" / "demo.json"
STRIPE_ACCOUNT = "stripe"


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        args.run(args)
    except (BuildFailed, WarehouseNotReady, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    except UnknownAccount as exc:
        print(f"No data for account {exc}.", file=sys.stderr)
        return 1
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="recurve", description="Subscription revenue metrics.")
    commands = parser.add_subparsers(required=True, metavar="command")

    command = commands.add_parser("demo", help="load the demo company and build its metrics")
    command.set_defaults(run=_demo)

    command = commands.add_parser("import-stripe", help="load a Stripe test account and build")
    command.add_argument("--currency", help="which currency to report, if there are several")
    command.set_defaults(run=_import_stripe)

    command = commands.add_parser("build", help="rebuild the metrics from loaded data")
    command.set_defaults(run=lambda _: build(warehouse_path()))

    command = commands.add_parser("export", help="write one account's metrics to a JSON file")
    command.add_argument("--account", default=demo.ACCOUNT_ID)
    command.add_argument("--out", type=Path, default=SNAPSHOT)
    command.set_defaults(run=_export)

    command = commands.add_parser("serve", help="run the API")
    command.add_argument("--port", type=int, default=8000)
    command.set_defaults(run=_serve)
    return parser


def _demo(_: argparse.Namespace) -> None:
    _load(demo.ACCOUNT_ID, demo.build_demo())


def _import_stripe(args: argparse.Namespace) -> None:
    from recurve.stripe_import import fetch, make_client

    client = make_client(os.environ.get("STRIPE_API_KEY", ""))
    data, warnings = fetch(client, args.currency)
    for warning in warnings:
        print(f"Note: {warning}", file=sys.stderr)
    _load(STRIPE_ACCOUNT, data)


def _load(account_id: str, data: dict) -> None:
    path = warehouse_path()
    counts = load_raw(path, account_id, data)
    print(f"Loaded {counts['customers']} customers and {counts['invoices']} invoices.")
    build(path)
    latest = Metrics(path).revenue(account_id)
    if latest:
        now = latest[-1]
        print(f"MRR is {now['ending_mrr']:,.2f} from {now['ending_customers']} customers.")
    else:
        print("No paid subscriptions yet, so there is no revenue to report.")


def _export(args: argparse.Namespace) -> None:
    snapshot = Metrics(warehouse_path()).snapshot(args.account)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(snapshot, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")


def _serve(args: argparse.Namespace) -> None:
    import uvicorn

    uvicorn.run("recurve.api:create_app", factory=True, port=args.port)


if __name__ == "__main__":
    sys.exit(main())
