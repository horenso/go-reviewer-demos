"""Optional browser smoke test. Start the server with KataGo and install Playwright."""
from playwright.sync_api import sync_playwright


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(error))
        page.goto("http://127.0.0.1:8765")
        page.set_input_files("#sgf-file", dict(
            name="tree.sgf", mimeType="text/plain",
            buffer=b"(;SZ[9];B[cc](;W[dd])(;W[ff]))"))
        page.wait_for_selector("#branches g")
        nodes = page.locator("#branches g")
        assert nodes.count() == 4
        page.click("#sgf-next")
        page.click("#sgf-board")  # Center, a third variation
        assert nodes.count() == 5
        page.select_option("#opponent", "B")
        page.wait_for_selector("#analyze:enabled", timeout=200000)
        assert "Move 3" in page.inner_text("#sgf-count"), page.inner_text("#source")
        assert nodes.count() == 6
        page.click('[aria-label="2 W D6"]')
        assert page.input_value("#opponent") == ""
        assert "Move 2 / 2" in page.inner_text("#sgf-count")
        page.click("#pass")
        page.click("#pass")
        assert "Both players passed" in page.inner_text("#play-status")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check()
