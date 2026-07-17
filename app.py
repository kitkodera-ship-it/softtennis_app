from flask import Flask, render_template, request, redirect, url_for, flash

from database import get_db, close_db, finalize_due_practices, today_utc

app = Flask(__name__)
app.secret_key = "softtennis-dev-secret"
app.teardown_appcontext(close_db)

WEEKDAY_NAMES = ["日", "月", "火", "水", "木", "金", "土"]
STATUS_CHOICES = ["参加", "欠席", "遅刻"]


@app.route("/")
def index():
    conn = get_db()
    finalize_due_practices(conn)
    today = today_utc()
    practices = conn.execute(
        "SELECT * FROM View_PracticeLiveCount WHERE practice_date >= ? ORDER BY practice_date",
        (today,),
    ).fetchall()
    return render_template("index.html", practices=practices, today=today)


@app.route("/members")
def members_list():
    conn = get_db()
    members = conn.execute("SELECT * FROM Members ORDER BY member_id").fetchall()
    return render_template("members.html", members=members)


@app.route("/members/new", methods=["GET", "POST"])
def members_new():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            "INSERT INTO Members (member_id, name, join_year, role) VALUES (?, ?, ?, ?)",
            (
                request.form["member_id"].strip(),
                request.form["name"].strip(),
                int(request.form["join_year"]),
                request.form["role"].strip(),
            ),
        )
        conn.commit()
        flash("メンバーを登録しました。")
        return redirect(url_for("members_list"))
    return render_template("member_form.html")


@app.route("/courts")
def courts_list():
    conn = get_db()
    courts = conn.execute("SELECT * FROM Courts ORDER BY court_id").fetchall()
    return render_template("courts.html", courts=courts)


@app.route("/courts/new", methods=["GET", "POST"])
def courts_new():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            "INSERT INTO Courts (court_id, court_name, surface, cancel_days) VALUES (?, ?, ?, ?)",
            (
                request.form["court_id"].strip(),
                request.form["court_name"].strip(),
                request.form["surface"].strip(),
                int(request.form["cancel_days"]),
            ),
        )
        conn.commit()
        flash("コートを登録しました。")
        return redirect(url_for("courts_list"))
    return render_template("court_form.html")


@app.route("/day_chiefs")
def day_chiefs_list():
    conn = get_db()
    rows = conn.execute(
        """
        SELECT D.day_of_week,
               D.head_chief_id, H.name AS head_chief_name,
               D.assistant_chief_id, S.name AS assistant_chief_name
        FROM DayChiefs D
        JOIN Members H ON D.head_chief_id = H.member_id
        JOIN Members S ON D.assistant_chief_id = S.member_id
        ORDER BY D.day_of_week
        """
    ).fetchall()
    return render_template("day_chiefs.html", rows=rows)


@app.route("/day_chiefs/new", methods=["GET", "POST"])
def day_chiefs_new():
    conn = get_db()
    if request.method == "POST":
        conn.execute(
            "INSERT INTO DayChiefs (day_of_week, head_chief_id, assistant_chief_id) VALUES (?, ?, ?)",
            (
                request.form["day_of_week"].strip(),
                request.form["head_chief_id"],
                request.form["assistant_chief_id"],
            ),
        )
        conn.commit()
        flash("曜日チーフを登録しました。")
        return redirect(url_for("day_chiefs_list"))
    members = conn.execute("SELECT * FROM Members ORDER BY member_id").fetchall()
    return render_template("day_chief_form.html", members=members)


@app.route("/practices/new", methods=["GET", "POST"])
def practices_new():
    conn = get_db()
    if request.method == "POST":
        conn.execute(
            """INSERT INTO Practices (practice_id, practice_date, start_time, end_time, court_id)
               VALUES (?, ?, ?, ?, ?)""",
            (
                request.form["practice_id"].strip(),
                request.form["practice_date"],
                request.form["start_time"],
                request.form["end_time"],
                request.form["court_id"],
            ),
        )
        conn.commit()
        flash("練習日程を登録しました。")
        return redirect(url_for("index"))
    courts = conn.execute("SELECT * FROM Courts ORDER BY court_id").fetchall()
    return render_template("practice_form.html", courts=courts)


@app.route("/practices/<practice_id>")
def practice_detail(practice_id):
    conn = get_db()
    finalize_due_practices(conn)
    practice = conn.execute(
        "SELECT * FROM View_PracticeLiveCount WHERE practice_id = ?", (practice_id,)
    ).fetchone()
    attendance = conn.execute(
        """
        SELECT M.member_id, M.name, A.status
        FROM Members M
        LEFT JOIN Attendance A ON M.member_id = A.member_id AND A.practice_id = ?
        ORDER BY M.member_id
        """,
        (practice_id,),
    ).fetchall()
    return render_template(
        "practice_detail.html",
        practice=practice,
        attendance=attendance,
        status_choices=STATUS_CHOICES,
    )


@app.route("/practices/<practice_id>/attendance", methods=["POST"])
def update_attendance(practice_id):
    conn = get_db()
    for member_id, status in request.form.items():
        if not status:
            continue
        conn.execute(
            """
            INSERT INTO Attendance (practice_id, member_id, status) VALUES (?, ?, ?)
            ON CONFLICT (practice_id, member_id) DO UPDATE SET status = excluded.status
            """,
            (practice_id, member_id, status),
        )
    conn.commit()
    flash("出欠を更新しました(開催確定/キャンセル待ちの判定は確定後は変わりません)。")
    return redirect(url_for("practice_detail", practice_id=practice_id))


@app.route("/stats")
def stats():
    conn = get_db()
    rows = conn.execute(
        """
        SELECT M.member_id, M.name,
               strftime('%w', P.practice_date) AS wd,
               A.status
        FROM Members M
        LEFT JOIN Attendance A ON M.member_id = A.member_id
        LEFT JOIN Practices P ON A.practice_id = P.practice_id
        ORDER BY M.member_id
        """
    ).fetchall()

    summary = {}
    for r in rows:
        entry = summary.setdefault(
            r["member_id"], {"name": r["name"], "total": 0, "by_day": {}}
        )
        if r["wd"] is not None and r["status"] in ("参加", "遅刻"):
            entry["total"] += 1
            day = WEEKDAY_NAMES[int(r["wd"])]
            entry["by_day"][day] = entry["by_day"].get(day, 0) + 1

    return render_template("stats.html", summary=summary)


if __name__ == "__main__":
    app.run(debug=True)
