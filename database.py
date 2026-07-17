import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from flask import g

DB_PATH = Path(__file__).parent / "softtennis.db"


def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.execute("PRAGMA foreign_keys = ON")
        db.row_factory = sqlite3.Row
    return db


def close_db(exception=None):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def today_utc():
    return datetime.now(timezone.utc).date().isoformat()


def finalize_due_practices(conn, as_of=None):
    """キャンセル期限(cancel_deadline)を過ぎてまだ status が未確定の練習について、
    その時点の出欠集計から一度だけ status を確定する。

    第3課題フィードバックで指摘された「date('now','localtime')をビューに埋め込むと
    問い合わせのたびに判定が変わってしまう」問題への対応。判定はここで一度だけ行い
    Practices.status / status_fixed_on に書き込むことで、確定後は出欠が変更されても
    判定が後から覆らないようにする。
    """
    as_of = as_of or today_utc()
    due = conn.execute(
        """
        SELECT practice_id, live_participant_count
        FROM View_PracticeLiveCount
        WHERE fixed_status IS NULL AND cancel_deadline <= ?
        """,
        (as_of,),
    ).fetchall()

    for row in due:
        status = "開催確定" if row["live_participant_count"] >= 6 else "キャンセル待ち"
        conn.execute(
            "UPDATE Practices SET status = ?, status_fixed_on = ? WHERE practice_id = ?",
            (status, as_of, row["practice_id"]),
        )
    if due:
        conn.commit()
    return len(due)
