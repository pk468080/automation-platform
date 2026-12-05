
import argparse
import json
import html

from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright

from research.search_simulator import load_experiment
from research.agent.action_controller import ActionController
from research.agent.cursor_visualizer import (
    install_cursor,
    highlight_element
)


BASE_DIR = Path(__file__).resolve().parents[2]
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


def run_agent(experiment_id):

    config = load_experiment(experiment_id)

    keyword = config["keyword"]
    website = html.escape(config["target_url"])
    country = html.escape(config["country"])

    visible = config["browser_mode"] == "visible"

    print("\nBrowser Agent Started")
    print("=" * 45)
    print(f"Keyword: {keyword}")
    print(f"Website: {website}")
    print(f"Country: {country}")
    print("Environment: Offline local test")

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=not visible
        )

        context = browser.new_context(
            viewport={"width": 1280, "height": 900},
            offline=True,
            service_workers="block"
        )

        context.route("**/*", lambda route: route.abort())

        try:

            page = context.new_page()

            page.set_content(f"""
                <html>
                <head>
                    <title>Local Search Lab</title>
                    <style>
                        body {{
                            font-family: Arial;
                            max-width: 850px;
                            margin: 60px auto;
                            padding: 25px;
                            color: #1e293b;
                        }}
                        input {{
                            padding: 16px;
                            width: 70%;
                            font-size: 18px;
                        }}
                        button {{
                            padding: 16px;
                            cursor: pointer;
                        }}
                        article {{
                            padding: 25px;
                            margin-top: 20px;
                            background: #f1f5f9;
                        }}
                    </style>
                </head>
                <body>
                    <h1>Local Search Lab</h1>
                    <p>Test country: {country}</p>

                    <input id="keyword"
                           placeholder="Search keyword">

                    <button id="search"
                        onclick="
                        document.getElementById(
                            'results'
                        ).hidden = false;
                        ">
                        Search
                    </button>

                    <div id="results" hidden>
                        <article>
                            <h2>Configured Test Website</h2>
                            <p>{website}</p>

                            <button id="result"
                                onclick="
                                document.getElementById(
                                    'landing'
                                ).hidden = false;
                                ">
                                Open Local Test Result
                            </button>
                        </article>
                    </div>

                    <section id="landing" hidden
                             style="min-height:1400px">
                        <h2>Mock Landing Page</h2>
                        <p>Offline website interaction test.</p>
                    </section>
                </body>
                </html>
            """)

            install_cursor(page)

            agent = ActionController(page)

            highlight_element(page, "#keyword")
            agent.type_text("#keyword", keyword)
            agent.wait(1000)

            highlight_element(page, "#search")
            agent.click("#search")
            agent.wait(1000)

            highlight_element(page, "#result")
            agent.click("#result")
            agent.wait(1000)

            agent.scroll(400)
            agent.wait(1000)

            screenshot = REPORT_DIR / (
                f"agent_{experiment_id}.png"
            )

            page.screenshot(path=str(screenshot))

            report = {
                "experiment_id": experiment_id,
                "created_at": datetime.now().isoformat(),
                "environment": "offline_local",
                "keyword": keyword,
                "actions": agent.actions,
                "screenshot": str(screenshot),
                "status": "Completed"
            }

            report_path = REPORT_DIR / (
                f"agent_{experiment_id}.json"
            )

            report_path.write_text(
                json.dumps(report, indent=4),
                encoding="utf-8"
            )

            print("\nBrowser agent completed!")
            print(f"Report: {report_path}")

            agent.wait(3000)

        finally:

            context.close()
            browser.close()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--experiment",
        required=True
    )

    args = parser.parse_args()

    try:
        run_agent(args.experiment)

    except KeyboardInterrupt:
        print("Browser session cancelled.")
        raise SystemExit(130)

    except Exception as error:
        print(f"Browser agent failed: {error}", flush=True)
        raise SystemExit(1)

