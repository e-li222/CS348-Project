from flask import Flask, render_template, request, redirect, url_for
from sqlalchemy import create_engine, text, event

app = Flask(__name__)
engine = create_engine("sqlite:///project.db")

@event.listens_for(engine, "connect")
def on_connect(dbapi_conn, _):
    dbapi_conn.isolation_level = None
    dbapi_conn.execute("PRAGMA foreign_keys = ON")
    dbapi_conn.execute("PRAGMA journal_mode = WAL")

@event.listens_for(engine, "begin")
def on_begin(conn):
    conn.exec_driver_sql("BEGIN")

@app.route("/")
def hello():
    return "Hello, World! CS348 Project stage 1"

@app.route("/builds")
def list_builds():
    # with engine.connect() as connection:
    #     rows = connection.execute(text("SELECT * FROM Build")).mappings().all()
    # return str([dict(r) for r in rows])
      
    with engine.connect() as connection:
        rows = connection.execute(text("""
            SELECT b.build_id, b.curr_status, b.started_at, b.duration_in_sec,
                   b.commit_id, br.branch_name, r.repo_name
            FROM Build b
            JOIN Branch br ON b.branch_id = br.branch_id
            JOIN Repository r ON br.repo_id = r.repo_id
            ORDER BY b.started_at DESC
        """)).mappings().all()
    return render_template("builds.html", rows=rows)

@app.route("/builds/add", methods=["GET", "POST"])
def add_builds():
    if request.method == "POST":
        status = request.form["curr_status"]
        start = request.form["started_at"]
        duration = request.form["duration_in_sec"]
        commit = request.form["commit_id"]
        branch = request.form["branch_id"]
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO Build (curr_status, started_at, duration_in_sec, commit_id, branch_id) " \
                    "VALUES (:status, :start, :dur, :commit, :branch)"),
                {"status": status, "start": start, "dur":duration, "commit":commit, "branch":branch}
            )
        return redirect(url_for("list_builds"))
    
    with engine.connect() as connection:
        branches = connection.execute(text("SELECT branch_id, branch_name FROM Branch")).mappings().all()
    return render_template("build_form.html", branches=branches)

@app.route("/builds/<int:build_id>/edit", methods=["GET", "POST"])
def edit_builds(build_id):
    if request.method == "POST":
        status = request.form["curr_status"]
        start = request.form["started_at"]
        duration = request.form["duration_in_sec"]
        commit = request.form["commit_id"]
        branch = request.form["branch_id"]
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE Build " \
                    "SET curr_status = :status, started_at = :start, duration_in_sec = :dur, commit_id = :commit, branch_id = :branch " \
                    "WHERE build_id = :id"),
                {"status": status, "start": start, "dur":duration, "commit":commit, "branch":branch, "id":build_id}
            )
        return redirect(url_for("list_builds"))

    with engine.connect() as connection:
        build = connection.execute(
            text("SELECT * FROM Build WHERE build_id = :id"), {"id": build_id}
        ).mappings().first()
        branches = connection.execute(
            text("SELECT branch_id, branch_name FROM Branch")
        ).mappings().all()
    return render_template("build_form.html", branches=branches, build=build)

@app.route("/builds/<int:build_id>/delete", methods=["POST"])
def delete_builds(build_id):
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM Build WHERE build_id = :id"), {"id": build_id})
    return redirect(url_for("list_builds"))

@app.route("/report")
def report():

    repo_id   = request.args.get("repo_id", "")
    branch_id = request.args.get("branch_id", "")
    status    = request.args.get("status", "")
    start     = request.args.get("start", "")
    end       = request.args.get("end", "")

    where = " WHERE 1=1"
    params = {}
    if repo_id:
        where += " AND r.repo_id = :repo_id"
        params["repo_id"] = repo_id
    if branch_id:
        where += " AND br.branch_id = :branch_id"
        params["branch_id"] = branch_id
    if status:
        where += " AND b.curr_status = :status"
        params["status"] = status
    if start:
        where += " AND b.started_at >= :start"
        params["start"] = start
    if end:
        where += " AND b.started_at < date(:end, '+1 day')"
        params["end"] = end

    joins = """
        FROM Build b
        JOIN Branch br ON b.branch_id = br.branch_id
        JOIN Repository r ON br.repo_id = r.repo_id
    """

    with engine.connect() as connection:
        # dropdown options
        repos = connection.execute(text(
            "SELECT repo_id, repo_name FROM Repository ORDER BY repo_name")).mappings().all()
        branches = connection.execute(text(
            "SELECT branch_id, branch_name FROM Branch ORDER BY branch_name")).mappings().all()

        # matching rows 
        rows = connection.execute(text(
            "SELECT b.build_id, r.repo_name, br.branch_name, b.curr_status, "
            "b.started_at, b.duration_in_sec, b.commit_id"
            + joins + where + " ORDER BY b.started_at DESC"), params).mappings().all()

        # summary statistics 
        stats = connection.execute(text(
            "SELECT COUNT(*) AS total, "
            "ROUND(100.0 * AVG(b.curr_status = 'success'), 1) AS pass_rate, "
            "ROUND(AVG(b.duration_in_sec), 1) AS avg_duration"
            + joins + where), params).mappings().first()

        # failure hotspots section
        hotspots = connection.execute(text(
            "SELECT r.repo_name, br.branch_name, COUNT(*) AS failures"
            + joins + where + " AND b.curr_status = 'failed'"
            " GROUP BY br.branch_id ORDER BY failures DESC"), params).mappings().all()

    return render_template("report.html", rows=rows, stats=stats, hotspots=hotspots,
                           repos=repos, branches=branches, f=request.args)

if __name__ == "__main__":
    app.run(debug=True)
