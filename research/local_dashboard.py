from flask import Blueprint, render_template, request
from research.local_config import LocalTestConfig

local_lab = Blueprint("local_lab", __name__)

@local_lab.route("/local-lab", methods=["GET", "POST"])
def settings():
    values = dict(keyword="", sessions="1", concurrency="1",
                  duration_seconds="3", browser_mode="visible")
    config = None
    error = None
    if request.method == "POST":
        values.update({key: request.form.get(key, "") for key in values})
        try:
            config = LocalTestConfig(
                keyword=values["keyword"].strip(),
                sessions=int(values["sessions"]),
                concurrency=int(values["concurrency"]),
                duration_seconds=int(values["duration_seconds"]),
                browser_mode=values["browser_mode"])
        except ValueError as exc:
            error = str(exc)
    return render_template("local_lab.html", values=values,
                           config=config, error=error), 400 if error else 200
