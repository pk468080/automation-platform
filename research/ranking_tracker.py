
import os
import json
import argparse
import requests

from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse
from dotenv import load_dotenv
from research.search_simulator import load_experiment


BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

load_dotenv(BASE_DIR / ".env")

API_URL = (
    "https://api.dataforseo.com/v3/"
    "serp/google/organic/live/advanced"
)


def normalize_domain(value):

    value = value.strip().lower()

    if "://" not in value:
        value = "https://" + value

    domain = urlparse(value).hostname

    if not domain:
        raise ValueError("Invalid website domain")

    return domain.removeprefix("www.")


def check_ranking(experiment_id):

    config = load_experiment(experiment_id)

    login = os.getenv("DATAFORSEO_LOGIN")
    password = os.getenv("DATAFORSEO_PASSWORD")

    if not login or not password:
        raise ValueError("Missing DataForSEO credentials")

    target = normalize_domain(config["target_url"])

    keyword = config["keyword"]
    country = config["country"]

    print("\nGoogle Ranking Monitor")
    print("=" * 45)
    print(f"Website: {target}")
    print(f"Keyword: {keyword}")
    print(f"Country: {country}")

    payload = [{
        "keyword": keyword,
        "location_name": country,
        "language_code": "en",
        "device": "desktop",
        "depth": 10
    }]

    response = requests.post(
        API_URL,
        auth=(login, password),
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    if data.get("status_code") != 20000:
        raise RuntimeError(
            data.get("status_message", "API error")
        )

    tasks = data.get("tasks") or []

    if not tasks:
        raise RuntimeError("No API task returned")

    task = tasks[0]

    if task.get("status_code") != 20000:
        raise RuntimeError(
            task.get("status_message", "Task failed")
        )

    results = task.get("result") or []

    if not results:
        raise RuntimeError("No search results returned")

    organic_results = []
    matches = []

    for result in results:

        for item in result.get("items") or []:

            if item.get("type") != "organic":
                continue

            row = {
                "position": item.get("rank_group"),
                "title": item.get("title"),
                "domain": item.get("domain"),
                "url": item.get("url")
            }

            organic_results.append(row)

            if row["domain"]:

                domain = normalize_domain(row["domain"])

                if domain == target:

                    matches.append(row)

    positions = [
        row["position"]
        for row in matches
        if isinstance(row["position"], int)
    ]

    best_position = min(positions) if positions else None

    report = {
        "experiment_id": experiment_id,
        "created_at": datetime.now().astimezone().isoformat(),
        "source": "DataForSEO",
        "website": target,
        "keyword": keyword,
        "country": country,
        "language": "en",
        "device": "desktop",
        "requested_depth": 10,
        "organic_results_count": len(organic_results),
        "best_position": best_position,
        "matching_results": matches,
        "organic_results": organic_results,
        "api_cost_usd": data.get("cost"),
        "generated_clicks": 0
    }

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    path = REPORT_DIR / (
        f"ranking_{experiment_id}_{timestamp}.json"
    )

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nOrganic Search Results")
    print("=" * 45)

    for row in organic_results:
        print(f"{row['position']}. {row['domain']}")

    if best_position is not None:
        print(f"\nWebsite ranking: {best_position}")
    else:
        print("\nWebsite not found in returned organic results")

    print(f"API cost: ${data.get('cost')}")
    print(f"Report saved: {path}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--experiment",
        required=True
    )

    args = parser.parse_args()

    try:
        check_ranking(args.experiment)

    except (ValueError, RuntimeError, OSError,
            requests.RequestException) as error:

        print(f"Ranking check failed: {error}")
        raise SystemExit(1)

