"""Run against the static demo with Playwright and Chromium."""
import sys
from playwright.sync_api import sync_playwright


def check(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium",
                                     args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width": 390, "height": 850})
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
            rect = board.bounding_box()
            return dict(x=(29+31*x)*rect["width"]/306, y=(29+31*y)*rect["height"]/306)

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
        board.hover(position=point(0, 1))
        assert board.locator("circle[opacity]").count() == 1
        board.click(position=point(0, 1))  # Capture White in the upper left.
        assert red(0, 0) < 140 and red(0, 1) < 100
        board.click(position=point(8, 8))
        assert red(8, 8) > 180
        page.click("#sgf-back")
        assert red(8, 8) < 140
        page.click("#board-mode")
        assert page.is_hidden("#goban") and page.input_value("#sgf-slider") == "1"
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8792/")
