from flask import Blueprint, request, render_template
from research.search.analyzer import analyze_results

search = Blueprint("search", __name__)


@search.route("/search", methods=["GET", "POST"])
def search_dashboard():

    report = None
    error = None

    keyword = request.form.get("keyword", "").strip()
    website = request.form.get("website", "").strip()
    raw_results = request.form.get("results", "").strip()

    if request.method == "POST":
        try:
            urls = [
                line.strip()
                for line in raw_results.splitlines()
                if line.strip()
            ]

            if not keyword or not website or not urls:
                raise ValueError("Complete all fields.")

            report = analyze_results(
                keyword,
                website,
                urls
            )

        except Exception as exc:
            error = str(exc)

    return render_template(
        "search.html",
        keyword=keyword,
        website=website,
        raw_results=raw_results,
        report=report,
        error=error
    )
