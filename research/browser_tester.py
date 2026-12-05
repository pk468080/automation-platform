
from playwright.sync_api import sync_playwright
from pathlib import Path
from datetime import datetime
import json
import argparse
import time


BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


DEVICES = {
    "desktop": {"width": 1440, "height": 900},
    "mobile": {"width": 390, "height": 844},
    "tablet": {"width": 820, "height": 1180}
}


def test_browser(device="mixed", visible=True):

    selected = (
        list(DEVICES)
        if device == "mixed"
        else [device]
    )

    results = []

    test_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta name="viewport"
              content="width=device-width, initial-scale=1">
        <title>Local Browser Test</title>
        <style>
            body {
                font-family: Arial;
                padding: 24px;
                background: #0f172a;
                color: white;
            }
            button {
                padding: 12px;
                cursor: pointer;
            }
        </style>
    </head>
    <body>
        <h1>SEO Research Platform</h1>
        <p>Local device compatibility test</p>
        <p id="screen"></p>
        <button onclick="
            this.innerText='Test Passed'
        ">Test Interaction</button>
        <script>
            document.getElementById('screen').innerText =
                'Viewport: ' + innerWidth + ' x ' + innerHeight;
        </script>
    </body>
    </html>
    """

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=not visible
        )

        for name in selected:

            print(f"\nTesting device: {name}")

            context = browser.new_context(
                viewport=DEVICES[name],
                offline=True
            )

            try:
                page = context.new_page()

                start = time.perf_counter()

                page.set_content(test_html)

                page.get_by_role(
                    "button",
                    name="Test Interaction"
                ).click()

                passed = page.get_by_role(
                    "button",
                    name="Test Passed"
                ).is_visible()

                elapsed = round(
                    time.perf_counter() - start, 3
                )

                screenshot = REPORT_DIR / (
                    f"device_{name}.png"
                )

                page.screenshot(
                    path=str(screenshot),
                    full_page=True
                )

                results.append({
                    "device": name,
                    "viewport": DEVICES[name],
                    "status": "Passed" if passed else "Failed",
                    "elapsed_seconds": elapsed,
                    "screenshot": str(screenshot)
                })

                print(f"Viewport: {DEVICES[name]}")
                print(f"Interaction passed: {passed}")
                print(f"Screenshot: {screenshot}")

                page.wait_for_timeout(2000)

            finally:
                context.close()

        browser.close()

    report = {
        "environment": "offline_local",
        "created_at": datetime.now().astimezone().isoformat(),
        "results": results
    }

    report_path = REPORT_DIR / "browser_test.json"

    report_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nBrowser testing completed!")
    print(f"Report saved: {report_path}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--device",
        choices=["desktop", "mobile", "tablet", "mixed"],
        default="mixed"
    )

    parser.add_argument(
        "--headless",
        action="store_true"
    )

    args = parser.parse_args()

    test_browser(
        device=args.device,
        visible=not args.headless
    )

