
from datetime import datetime


class ActionController:

    def __init__(self, page):
        self.page = page
        self.actions = []

    def log(self, action, details=""):

        entry = {
            "time": datetime.now().astimezone().isoformat(),
            "action": action,
            "details": details
        }

        self.actions.append(entry)

        print(f"[{action}] {details}", flush=True)

    def type_text(self, selector, text):

        self.log("TYPE", text)

        self.page.locator(selector).fill(text)

    def click(self, selector):

        self.log("CLICK", selector)

        self.page.locator(selector).click()

    def scroll(self, pixels=400):

        self.log("SCROLL", f"{pixels} pixels")

        self.page.evaluate(
            "(pixels) => window.scrollBy(0, pixels)",
            pixels
        )

    def wait(self, milliseconds=1000):

        self.page.wait_for_timeout(milliseconds)

