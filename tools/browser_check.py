"""Optional browser check with locally installed Playwright and browser binaries."""
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = (Path(__file__).resolve().parents[1] / "replay.html").as_uri()
EXPECTED = [["2 tickets", "2 tickets"], ["1 ticket", "1 ticket"],
            ["1 ticket", "1 ticket"], ["Unknown", "1 ticket"]]


def check(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 896})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(URL)
    buttons = page.get_by_role("button")
    assert buttons.count() == 4
    for i in (0, 1, 2, 3, 0):
        buttons.nth(i).press("Enter")
        assert buttons.nth(i).get_attribute("aria-pressed") == "true"
        assert page.locator("button[aria-pressed=true]").count() == 1
        assert page.locator("article strong").all_inner_texts() == EXPECTED[i]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for summary in page.locator("summary").all():
        summary.click()
    assert page.locator("details[open]").count() == 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with sync_playwright() as p:
        for engine in (p.chromium, p.webkit):
            browser = engine.launch()
            for width in (320, 375, 414, 896, 1280):
                check(browser, width)
                print(engine.name, width, "passed")
            browser.close()
