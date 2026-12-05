
import argparse
import json
import statistics
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent
EXPERIMENT_DIR = BASE_DIR / "experiments"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


def load_experiment(experiment_id):

    if not experiment_id.isalnum():
        raise ValueError("Invalid experiment ID")

    path = EXPERIMENT_DIR / f"{experiment_id}.json"

    if not path.exists():
        raise FileNotFoundError("Experiment not found")

    config = json.loads(path.read_text(encoding="utf-8"))

    if config.get("simulation_environment") != "local_only":
        raise ValueError("Only local simulations are supported")

    return config


def simulate(experiment_id):

    config = load_experiment(experiment_id)

    print("\nLocal SEO Experiment")
    print("=" * 45)

    print(f"Website: {config['target_url']}")
    print(f"Keyword: {config['keyword']}")
    print(f"Country: {config['country']}")
    print("Environment: Offline simulation")

    impressions = config["simulation_sessions"]

    scenarios = [1, 2, 5, 10, 15, 20]

    results = []

    for ctr in scenarios:

        clicks = round(impressions * ctr / 100)

        # Illustrative model only.
        # This is not Google's ranking algorithm.
        relevance = 0.70
        content_quality = 0.80
        engagement = clicks / impressions

        score = round(
            relevance * 0.45
            + content_quality * 0.45
            + engagement * 0.10,
            4
        )

        result = {
            "impressions": impressions,
            "synthetic_clicks": clicks,
            "ctr_percent": ctr,
            "hypothetical_score": score
        }

        results.append(result)

        print(
            f"CTR: {ctr}% | "
            f"Clicks: {clicks} | "
            f"Model score: {score}"
        )

    report = {
        "experiment_id": experiment_id,
        "created_at": datetime.now().astimezone().isoformat(),
        "environment": "offline_local",
        "website": config["target_url"],
        "keyword": config["keyword"],
        "country": config["country"],
        "model": "illustrative_weighted_score",
        "results": results,
        "average_model_score": statistics.mean(
            item["hypothetical_score"]
            for item in results
        ),
        "external_requests": 0,
        "google_ranking_verified": False
    }

    path = REPORT_DIR / f"simulation_{experiment_id}.json"

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nSimulation completed!")
    print(f"Report saved: {path}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--experiment",
        required=True
    )

    args = parser.parse_args()

    simulate(args.experiment)

