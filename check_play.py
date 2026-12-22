"""Optional browser smoke test. Start the server with KataGo and install Playwright."""
import re
import sys
from playwright.sync_api import sync_playwright


def check(url="http://127.0.0.1:8765", engine="auto"):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
        # Exercise first-load isolation before any service worker is installed.
        linked = browser.new_page()
        linked.goto(url.rstrip("/") + "/?pro=KD-3.sgf", wait_until="networkidle")
        linked.wait_for_selector("#sgf-view:visible")
        assert linked.evaluate("crossOriginIsolated")
        linked.close()
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(error))
        page.goto(url, wait_until="networkidle")
        assert page.evaluate("crossOriginIsolated")
        assert page.is_visible("#picker") and page.is_hidden("#sgf-view")
        assert page.locator("#pro-game option").count() == 20
        page.select_option("#pro-source", "KifuDepot")
        assert page.locator("#pro-game option").count() == 6
        page.click("#sample-pro")
        assert "?pro=KD-" in page.url
        page.reload(wait_until="networkidle")
        assert page.is_visible("#copy-link")
        assert "KifuDepot" in page.inner_text("#sample-download")
        page.click("#choose")
        page.select_option("#pro-source", "CWI")
        page.select_option("#pro-game", index=1)
        assert "Komi 0" in page.inner_text("#sgf-meta")
        assert "Move 0 / 325" == page.inner_text("#sgf-count")
        assert page.is_hidden("#picker") and page.is_visible("#sgf-view")
        page.click("#choose")
        assert page.is_hidden("#practice-game")
        assert page.is_hidden("#sample-practice")
        assert page.is_hidden("#sgf-sample")
        # Use the retained fixture to test the graph and grades.
        page.select_option("#practice-game", "0", force=True)
        assert "25 / 25" in page.inner_text("#line-progress")
        page.click("#win-cursor")
        assert page.input_value("#sgf-slider") == "12"
        assert "W · Blunder" in page.inner_text("#grade")
        assert page.input_value("#move-strength") == "4"
        page.press("#win-cursor", "Home")
        assert page.inner_text("#grade") == "—"
        for move, grade in [(1, "Ideal"), (7, "Good"), (8, "Error"), (21, "OK")]:
            page.locator("#win-cursor").evaluate(
                "(e, n) => { e.value = n; e.dispatchEvent(new Event('input')) }", move)
            assert grade in page.inner_text("#grade")
        page.click("#choose")
        page.select_option("#provider", "Tygem")
        gib = ("\\[GAMEBLACKNAME=흑\\]\n\\[GAMEGONGJE=65\\]\n"
               "INI 0 1 2 &4\nSTO 0 2 2 4 5\nSKI 0 3 1\nSTO 0 4 2 5 5")
        page.set_input_files("#tygem-file", dict(
            name="test.gib", mimeType="application/octet-stream", buffer=gib.encode("cp949")))
        page.wait_for_selector("#save-game")
        assert "흑" in page.inner_text("#sgf-title")
        assert page.locator("#sgf-title .portrait").count() == 2
        assert page.locator("#sgf-title img").count() == 0
        assert "Komi 6.5" in page.inner_text("#sgf-meta")
        assert page.inner_text("#sgf-count") == "Move 0 / 3"
        assert "White" in page.inner_text("#turn")
        page.click("#sgf-next")
        page.click("#sgf-next")
        assert "passes" in page.inner_text("#sgf-count")
        page.click("#choose")
        page.select_option("#provider", "OGS")
        page.fill("#ogs-id", "https://example.com/game/50000000")
        page.press("#ogs-id", "Enter")
        assert "numeric OGS" in page.inner_text("#sgf-status")
        page.select_option("#provider", "Fox")
        page.fill("#fox-id", "invalid")
        page.press("#fox-id", "Enter")
        assert "numeric" in page.inner_text("#sgf-status")
        page.set_input_files("#sgf-file", dict(
            name="tree.sgf", mimeType="text/plain",
            buffer=b"(;SZ[9]RE[B+R];B[cc](;W[dd])(;W[ff]))"))
        page.wait_for_selector("#branches g")
        assert page.is_hidden("#copy-link") and "?" not in page.url
        page.select_option("#engine", engine)
        page.select_option("#visits", "8")
        nodes = page.locator("#branches g")
        assert nodes.count() == 4
        page.click("#sgf-next")
        page.click("#sgf-next")
        assert page.is_visible("#sensei")
        page.click("#sgf-back")
        assert page.is_hidden("#sensei")
        page.click("#sgf-board")  # Center, a third variation
        assert nodes.count() == 5
        page.click("#choose")
        page.click("#resume")
        assert nodes.count() == 5 and page.input_value("#sgf-slider") == "2"
        page.select_option("#opponent", "B")
        page.wait_for_selector("#analyze:enabled", timeout=200000)
        assert "Move 3" in page.inner_text("#sgf-count"), page.inner_text("#source")
        assert nodes.count() == 6
        assert "B · " in page.inner_text("#grade")
        print(page.inner_text("#engine-note"))
        page.select_option("#opponent", "")
        page.click("#analyze")
        page.wait_for_selector("#analyze:enabled", timeout=200000)
        assert "visits" in page.inner_text("#stats"), page.inner_text("#source")
        page.check("#layer-volatility")
        page.check("#layer-direction")
        page.click('[aria-label="2 W D6"]')
        assert page.input_value("#opponent") == ""
        assert "Move 2 / 2" in page.inner_text("#sgf-count")
        assert "lost" not in page.inner_text("#grade")
        page.click("#analyze-line")
        page.wait_for_selector("#analyze:enabled", timeout=200000)
        assert "3 / 3" in page.inner_text("#line-progress")
        assert "W · " in page.inner_text("#grade")
        assert page.evaluate("""() =>
          getComputedStyle(document.querySelector('#sgf-board .current-move')).fill ===
          getComputedStyle(document.querySelector('.ranks .rated')).borderTopColor
        """)
        original = page.inner_text("#stats")
        # Cancel synchronously before a fast engine can finish, then resume.
        page.select_option("#visits", "16")
        page.evaluate("""() => {
          const button = document.querySelector('#analyze-line');
          button.click();
          if (button.textContent !== 'Cancel' || document.querySelector('#analysis-progress').hidden)
            throw Error('Missing analysis controls');
          button.click();
        }""")
        assert page.is_hidden("#analysis-progress")
        assert page.inner_text("#stats") == original
        # Start at the end, then browse a different branch before the first result.
        page.evaluate("""() => {
          window.scanMoves = [];
          const send = Worker.prototype.postMessage;
          Worker.prototype.postMessage = function(query, ...args) {
            if (query.moves) scanMoves.push(query.moves.length);
            return send.call(this, query, ...args);
          };
          document.querySelector('#analyze-line').click();
          document.querySelector('#sgf-back').click();
          document.querySelector('#sgf-next').click();
          document.querySelector('[aria-label="2 W F4"]').dispatchEvent(
            new MouseEvent('click', {bubbles:true}));
          if (document.querySelector('#analyze-line').textContent !== 'Cancel')
            throw Error('Navigation cancelled analysis');
        }""")
        page.wait_for_selector("#analyze:enabled", timeout=200000)
        if engine == "cpu":
            assert page.evaluate("scanMoves") == [0, 1, 2]
        page.click('[aria-label="2 W D6"]')
        upgraded = page.inner_text("#stats")
        # Multithreaded KataGo may exceed the requested budget slightly.
        assert int(re.search(r"(\d+) visits", upgraded)[1]) >= 16, upgraded
        page.select_option("#visits", "8")
        for action in ("#analyze", "#analyze-line"):
            page.click(action)
            page.wait_for_selector("#analyze:enabled", timeout=200000)
            assert page.inner_text("#stats") == upgraded
        if engine == "cpu":
            page.select_option("#model", "b10")
            page.click("#analyze")
            page.wait_for_selector("#analyze:enabled", timeout=200000)
            assert "b10" in page.inner_text("#stats")
            page.select_option("#model", "b6")
            page.select_option("#visits", "32")
            page.click("#analyze-line")
            page.wait_for_selector("#analyze:enabled", timeout=200000)
            assert "b10" in page.inner_text("#stats")
            assert "3 / 3" in page.inner_text("#line-progress")
        page.click("#pass")
        assert page.is_hidden("#sensei")
        page.click("#pass")
        page.context.route("https://ai-sensei.com/upload", lambda route: route.fulfill(body="Upload"))
        with page.expect_download() as download, page.context.expect_page() as popup:
            page.click("#sensei")
        assert popup.value.url == "https://ai-sensei.com/upload"
        assert download.value.path().read_text().endswith((";B[];W[])", ";W[];B[])"))
        assert "Both players passed" in page.inner_text("#play-status")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check(*sys.argv[1:])
