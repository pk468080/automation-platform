
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


class WebsiteChecker:

    def __init__(self):
        self.playwright = None
        self.browser = None

    def __enter__(self):
        self.playwright = sync_playwright().start()

        try:
            self.browser = self.playwright.chromium.launch(
                headless=True
            )
        except Exception:
            self.playwright.stop()
            self.playwright = None
            raise

        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self.browser:
            self.browser.close()

        if self.playwright:
            self.playwright.stop()

    def check_website(self, url):
        """Check an authorized public website."""

        if not url:
            raise ValueError("Website URL is missing.")

        parsed = urlparse(url.strip())

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            raise ValueError("Invalid website URL.")

        hostname = parsed.hostname.lower()

        if (
            hostname == "localhost"
            or hostname.endswith(".localhost")
            or hostname.endswith(".local")
        ):
            raise ValueError(
                "Local network addresses are not allowed."
            )

        page = self.browser.new_page()

        try:
            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            title = page.title()
            final_url = page.url

            status = (
                response.status
                if response is not None
                else "No HTTP response"
            )

            return (
                f"HTTP Status: {status} | "
                f"Title: {title[:150]} | "
                f"Final URL: {final_url}"
            )

        finally:
            page.close()


def check_website(url):
    """Standalone compatibility function."""

    with WebsiteChecker() as worker:
        return worker.check_website(url)
