import time
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

APPROVED_HOSTS = {
    "www.makemindautomations.tech",
    "makemindautomations.tech"
}


def run_test(url, keyword, visible=True):
    parsed = urlparse(url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in APPROVED_HOSTS
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
    ):
        raise ValueError("Website is not approved for testing.")

    errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=not visible
        )

        try:
            context = browser.new_context(
                service_workers="block",
                extra_http_headers={
                    "X-Test-Traffic": "website-qa"
                }
            )

            def check_request(route):
                request = route.request
                parsed_request = urlparse(request.url)

                if (
                    parsed_request.scheme == "https"
                    and parsed_request.hostname
                    in APPROVED_HOSTS
                    and parsed_request.port in (None, 443)
                    and request.method in ("GET", "HEAD")
                ):
                    route.continue_()
                else:
                    route.abort()

            context.route("**/*", check_request)

            page = context.new_page()

            page.on(
                "pageerror",
                lambda error: errors.append(str(error))
            )

            start = time.monotonic()

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            return {
                "website": url,
                "keyword": keyword,
                "title": page.title(),
                "final_url": page.url,
                "http_status": response.status if response else 0,
                "load_time": round(time.monotonic() - start, 2),
                "errors": errors,
                "status": (
                    "Passed"
                    if response and response.ok
                    else "Failed"
                )
            }

        finally:
            browser.close()
