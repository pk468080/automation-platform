import threading

from flask import Blueprint, request, render_template
from research.online.website_test import run_test

online = Blueprint("online", __name__)
test_lock = threading.Lock()


@online.route("/online", methods=["GET", "POST"])
def online_dashboard():
    result = None
    error = None

    website = request.form.get("website", "").strip()
    keyword = request.form.get("keyword", "").strip()
    mode = request.form.get("mode", "visible")

    if request.method == "POST":
        if not website or not keyword:
            error = "Enter website and keyword."

        elif not test_lock.acquire(blocking=False):
            error = "A website test is already running."

        else:
            try:
                result = run_test(
                    url=website,
                    keyword=keyword,
                    visible=(mode == "visible")
                )
            except Exception as exc:
                error = str(exc)
            finally:
                test_lock.release()

    return render_template(
        "online.html",
        result=result,
        error=error,
        website=website,
        keyword=keyword,
        mode=mode
    )
