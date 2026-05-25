from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from typing import Any

from sqlalchemy import text
from sqlmodel import Session


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.db.session import engine


def parse_args():
    parser = ArgumentParser(
        description="Demonstrate optimistic alert status concurrency with alerts.version."
    )
    parser.add_argument("--alert-id", type=int, default=None)
    parser.add_argument("--status-a", default="investigating")
    parser.add_argument("--status-b", default="dismissed")
    parser.add_argument(
        "--no-restore",
        action="store_true",
        help="Leave the successful A update in place instead of restoring original values.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    restore = not args.no_restore
    evidence: dict[str, Any] = {"restore_enabled": restore}

    original = _select_alert(args.alert_id)
    evidence["alert_selected"] = original
    alert_id = int(original["alert_id"])

    read_a = _read_alert(alert_id)
    read_b = _read_alert(alert_id)
    evidence["session_a_read"] = read_a
    evidence["session_b_read"] = read_b

    try:
        update_a = _try_update_status(
            alert_id=alert_id,
            expected_version=int(read_a["version"]),
            new_status=args.status_a,
        )
        update_b = _try_update_status(
            alert_id=alert_id,
            expected_version=int(read_b["version"]),
            new_status=args.status_b,
        )
        final_before_restore = _read_alert(alert_id)

        evidence["update_a"] = update_a
        evidence["update_b_stale"] = update_b
        evidence["final_before_restore"] = final_before_restore
        evidence["stale_update_rejected"] = update_b["affected_rows"] == 0
        evidence["final_is_consistent"] = (
            update_a["affected_rows"] == 1
            and update_b["affected_rows"] == 0
            and final_before_restore["status"] == args.status_a
            and int(final_before_restore["version"]) == int(read_a["version"]) + 1
        )
    finally:
        if restore:
            restored = _restore_alert(original)
            evidence["restored"] = restored

    print(json.dumps(evidence, default=str, indent=2, sort_keys=True))


def _select_alert(alert_id: int | None) -> dict[str, Any]:
    if alert_id is not None:
        sql = """
            select alert_id, status, severity, version, updated_at
            from alerts
            where alert_id = :alert_id
        """
        params = {"alert_id": alert_id}
    else:
        sql = """
            select alert_id, status, severity, version, updated_at
            from alerts
            where status = 'open'
              and severity = 'critical'
            order by alert_id
            limit 1
        """
        params = {}

    with Session(engine) as session:
        row = session.execute(text(sql), params).first()
        if row is None:
            raise RuntimeError("no matching alert found for optimistic concurrency demo")
        return dict(row._mapping)


def _read_alert(alert_id: int) -> dict[str, Any]:
    with Session(engine) as session:
        row = session.execute(
            text(
                """
                select alert_id, status, severity, version, updated_at
                from alerts
                where alert_id = :alert_id
                """
            ),
            {"alert_id": alert_id},
        ).one()
        return dict(row._mapping)


def _try_update_status(*, alert_id: int, expected_version: int, new_status: str) -> dict[str, Any]:
    with Session(engine) as session:
        with session.begin():
            rows = (
                session.execute(
                    text(
                        """
                        update alerts
                        set status = :new_status,
                            version = version + 1,
                            updated_at = now()
                        where alert_id = :alert_id
                          and version = :expected_version
                        returning alert_id, status, severity, version, updated_at
                        """
                    ),
                    {
                        "alert_id": alert_id,
                        "expected_version": expected_version,
                        "new_status": new_status,
                    },
                )
                .mappings()
                .all()
            )
            return {
                "alert_id": alert_id,
                "attempted_status": new_status,
                "expected_version": expected_version,
                "affected_rows": len(rows),
                "returned_rows": [dict(row) for row in rows],
            }


def _restore_alert(original: dict[str, Any]) -> dict[str, Any]:
    with Session(engine) as session:
        with session.begin():
            row = session.execute(
                text(
                    """
                    update alerts
                    set status = :status,
                        version = :version,
                        updated_at = :updated_at
                    where alert_id = :alert_id
                    returning alert_id, status, severity, version, updated_at
                    """
                ),
                {
                    "alert_id": original["alert_id"],
                    "status": original["status"],
                    "version": original["version"],
                    "updated_at": original["updated_at"],
                },
            ).one()
            return dict(row._mapping)


if __name__ == "__main__":
    main()
