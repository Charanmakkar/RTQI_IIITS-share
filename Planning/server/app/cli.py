"""Management CLI for database initialization, admin seeding, and OpenAPI export."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .bootstrap import seed_initial_admin
from .config import SERVER_ROOT, get_settings
from .database import create_all_tables, get_engine, get_session_factory
from .main import app


def cmd_init_db() -> int:
    cfg = get_settings()
    cfg.evidence_root_path.mkdir(parents=True, exist_ok=True)
    create_all_tables(get_engine())
    print(f"Initialized database schema at {cfg.DATABASE_URL}")
    return 0


def cmd_seed_admin() -> int:
    cfg = get_settings()
    create_all_tables(get_engine())
    session_factory = get_session_factory()
    db = session_factory()
    try:
        user = seed_initial_admin(db, cfg)
        if user is None:
            print("INIT_ADMIN_USERNAME or INIT_ADMIN_PASSWORD not set; skipped.")
            return 0
        print(f"Admin user ready: username={user.username} id={user.id}")
        return 0
    finally:
        db.close()


def cmd_export_openapi(output_path: Path) -> int:
    schema = app.openapi()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
    print(f"Exported OpenAPI schema to {output_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="RTQI Central Server CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="Create database tables")
    sub.add_parser("seed-admin", help="Idempotently seed initial admin user")
    oa_parser = sub.add_parser(
        "export-openapi", help="Export app.openapi() to server/openapi.json"
    )
    oa_parser.add_argument(
        "--output",
        type=Path,
        default=SERVER_ROOT / "openapi.json",
        help="Output JSON path (default: server/openapi.json)",
    )

    args = parser.parse_args()
    if args.command == "init-db":
        return cmd_init_db()
    if args.command == "seed-admin":
        return cmd_seed_admin()
    if args.command == "export-openapi":
        return cmd_export_openapi(args.output)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
