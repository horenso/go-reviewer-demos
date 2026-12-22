"""Run against the static demo with Playwright and Chromium."""
import sys
from playwright.sync_api import sync_playwright


def check(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium",
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(has_touch=True, is_mobile=True, viewport={"width": 390, "height": 850})
        errors = []
        page.on("pageerror", lambda error: errors.append(error))
        page.on("console", lambda msg: errors.append(msg.text) if "WebGL: INVALID" in msg.text else None)
        page.goto(url, wait_until="networkidle")
        page.set_input_files("#sgf-file", dict(name="test.sgf", mimeType="text/plain",
                                               buffer=b"(;SZ[9]AB[ba]AW[aa])"))
        page.select_option("#engine", "off")
        page.click("#board-mode")
        page.wait_for_selector("#goban:visible")
        board = page.locator("#sgf-board")

        def point(x, y):
            # Measure the browser's actual CSS projection, independently of
            # the inverse projection used by the click handler.
            return board.evaluate("""(svg, [x,y])=>{
                const dot=document.createElementNS(svg.namespaceURI,'circle');
                dot.setAttribute('cx',29+31*x);
                dot.setAttribute('cy',29+31*y);
                dot.setAttribute('r',.1);
                svg.append(dot);
                const r=dot.getBoundingClientRect();
                const c=document.querySelector('#goban').getBoundingClientRect();
                dot.remove();
                return {x:r.x+r.width/2-c.x,y:r.y+r.height/2-c.y};
            }""", [x,y])

        def screen_point(x, y):
            rect = page.locator("#goban").bounding_box()
            pos = point(x, y)
            return rect["x"]+pos["x"], rect["y"]+pos["y"]

        def aim(x, y):
            page.mouse.move(*screen_point(x, y))

        def play(x, y):
            page.touchscreen.tap(*screen_point(x, y))

        def red(x, y):
            # Sample the WebGL color buffer under the corresponding SVG point.
            return page.evaluate("""({x,y})=>{
                const canvas=document.querySelector('#goban');
                const rect=canvas.getBoundingClientRect();
                const gl=canvas.getContext('webgl2'), pixel=new Uint8Array(4);
                gl.readPixels(Math.floor(x*canvas.width/rect.width),
                    canvas.height-1-Math.floor(y*canvas.height/rect.height),
                    1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
                return pixel[0];
            }""", point(x, y))

        assert red(4, 4) < 100 and red(4.5, 4.5) > 180
        assert red(0, 0) > 180 and red(1, 0) < 100
        for view in ["top", "tilted"]:
            page.click("#view-"+view)
            for _ in range(4):
                page.click("#rotate-board")
                assert red(0, 0) > 180 and red(1, 0) < 100
                assert red(8, 8) < 145 and red(7.5, 7.5) > 160
                aim(7, 2)
                assert board.locator('circle[opacity][cx="246"][cy="91"]').count() == 1
        aim(0, 1)
        assert board.locator("circle[opacity]").count() == 1
        play(0, 1)  # Capture White in the upper left.
        assert red(0, 0) < 140 and red(0, 1) < 100
        page.click("#rotate-board")
        play(8, 8)
        assert red(8, 8) > 180
        page.click("#sgf-back")
        assert red(8, 8) < 140
        page.click("#board-mode")
        assert page.is_hidden("#goban") and page.input_value("#sgf-slider") == "1"
        board.tap()
        assert page.input_value("#sgf-slider") == "2"
        assert board.locator(".current-move").count() == 1
        assert board.evaluate("el => getComputedStyle(el).webkitTapHighlightColor") == "rgba(0, 0, 0, 0)"
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8792/")
