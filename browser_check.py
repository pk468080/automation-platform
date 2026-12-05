
from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=False
        )

        page = browser.new_page()

        page.goto(
            "https://example.com",
            wait_until="domcontentloaded"
        )

        print("Browser is working!")
        print("Website title:", page.title())

        browser.close()


if __name__ == "__main__":
    main()
