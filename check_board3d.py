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
        def open_board():
            page.set_input_files("#sgf-file", dict(name="test.sgf", mimeType="text/plain",
                                                   buffer=b"(;SZ[9]AB[ba]AW[aa])"))
            page.select_option("#engine", "off")
            page.click("#board-mode")
            page.wait_for_selector("#goban:visible")

        open_board()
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
        assert page.locator("#goban").evaluate("""canvas=>{
            const gl=canvas.getContext('webgl2'), pixel=new Uint8Array(4);
            gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
            return gl.getContextAttributes().antialias && pixel[3]===0;
        }""")

        def alt_drag(dx, dy):
            before = board.evaluate("el => parseFloat(el.style.getPropertyValue('--angle'))")
            x, y = screen_point(4, 4)
            page.mouse.move(x, y)
            page.keyboard.down("Alt")
            page.mouse.down()
            page.mouse.move(x+dx, y+dy, steps=3)
            page.keyboard.up("Alt")  # Releasing Alt first must not play a move.
            page.mouse.up()
            if dx:
                page.wait_for_function("""([before,dx])=>{
                    const style=document.querySelector('#sgf-board').style;
                    return (parseFloat(style.getPropertyValue('--angle'))-before)*dx<0;
                }""", arg=[before, dx], timeout=3000)

        # The ring is part of the WebGL stone. Its center stays unpainted,
        # and a pass removes only the ring, without removing the stone.
        page.click("#view-top")
        play(4, 4)
        assert not board.locator(".current-move").count()
        assert red(4, 4) < 100 and red(4.19, 4) > 180
        page.click("#pass")
        assert red(4.19, 4) < 100
        page.click("#sgf-back")
        page.click("#sgf-back")
        page.click("#view-tilted")

        # At a low angle, White on E9 should cover the ink of the E on
        # the far edge. Sample the same projected patch before and after.
        assert board.locator("text").count() == 0
        alt_drag(0, -88)
        page.wait_for_function("""()=>parseFloat(document.querySelector(
            '#sgf-board').style.getPropertyValue('--tilt'))>1.08""", timeout=3000)

        def letter_patch():
            return page.locator("#goban").evaluate("""(canvas, [a,b])=>{
                const rect=canvas.getBoundingClientRect();
                const sx=canvas.width/rect.width, sy=canvas.height/rect.height;
                const w=Math.round((b.x-a.x)*sx), h=Math.round((b.y-a.y)*sy);
                const gl=canvas.getContext('webgl2'), pixels=new Uint8Array(4*w*h);
                gl.readPixels(Math.round(a.x*sx), canvas.height-Math.round(b.y*sy),
                              w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
                return [0,2].map(channel=>Array.from(pixels.filter((_,i)=>i%4===channel)));
            }""", [point(3.86, -.78), point(4.14, -.50)])

        ink, _ = letter_patch()
        assert sum(v < 120 for v in ink) > len(ink)*.1
        page.click("#pass")
        play(4, 0)
        page.click("#view-top")
        assert red(4, 0) > 180 and red(4.19, -.09) < 100
        page.click("#view-tilted")
        alt_drag(0, -88)
        page.click("#pass")  # Check occlusion without the dark ring on White.
        covered, blue = letter_patch()
        page.click("#sgf-back")
        assert min(covered) > 160 and min(blue) > 160  # White stone, no ink or wood.
        page.click("#sgf-back")
        page.click("#sgf-back")
        page.click("#view-tilted")
        alt_drag(0, 55)
        page.wait_for_function("""()=>parseFloat(document.querySelector(
            '#sgf-board').style.getPropertyValue('--tilt'))<.5""", timeout=3000)

        for view in ["top", "tilted"]:
            page.click("#view-"+view)
            for dx in [65, 87, 120, 83]:
                before = point(7, 2)
                alt_drag(dx, 0)
                assert point(7, 2) != before
                assert page.input_value("#sgf-slider") == "0"
                assert red(0, 0) > 180 and red(1, 0) < 100
                assert red(8, 8) < 145 and red(7.5, 7.5) > 160
                aim(7, 2)
                assert board.locator('circle[opacity][cx="246"][cy="91"]').count() == 1

        page.click("#view-tilted")
        page.tap("#orbit")
        play(4, 4)
        touch = page.context.new_cdp_session(page)
        x, y = screen_point(4, 4)
        for event, points in [("touchStart", [dict(x=x, y=y)]),
                              ("touchMove", [dict(x=x+55, y=y+42)]),
                              ("touchEnd", [])]:
            touch.send("Input.dispatchTouchEvent", dict(type=event, touchPoints=points))
        page.wait_for_function("""()=>{
            const style=document.querySelector('#sgf-board').style;
            return parseFloat(style.getPropertyValue('--angle'))<-.1 &&
                   parseFloat(style.getPropertyValue('--tilt'))<.65;
        }""", timeout=4000)
        touch.detach()
        page.tap("#orbit")
        page.wait_for_selector('#orbit[aria-pressed=false]', timeout=2500)
        assert page.input_value("#sgf-slider") == "0"
        aim(0, 1)
        assert board.locator("circle[opacity]").count() == 1
        play(0, 1)  # Capture White in the upper left.
        assert red(0, 0) < 140 and red(0, 1) < 100
        alt_drag(-95, 15)
        play(8, 8)
        assert page.input_value("#sgf-slider") == "2"
        page.click("#pass")  # The ring can cross the grid point in perspective.
        assert red(8, 8) > 180
        page.click("#sgf-back")
        page.click("#sgf-back")
        assert red(8, 8) < 140
        page.click("#board-mode")
        assert page.is_hidden("#goban") and page.input_value("#sgf-slider") == "1"
        assert board.locator("text").first.evaluate("el=>getComputedStyle(el).userSelect") == "none"
        board.tap()
        assert page.input_value("#sgf-slider") == "2"
        assert board.locator(".current-move").count() == 1
        assert board.evaluate("el => getComputedStyle(el).webkitTapHighlightColor") == "rgba(0, 0, 0, 0)"
        # A custom orbit and a preset should both survive reopening the viewer.
        def view():
            return board.evaluate("""el=>['--angle','--tilt','--width','--origin']
                .map(key=>el.style.getPropertyValue(key))""")

        page.click("#board-mode")
        custom = view()
        page.reload(wait_until="networkidle")
        open_board()
        assert view() == custom
        assert page.get_attribute("#orbit", "aria-pressed") == "false"
        assert not page.locator("#camera [aria-pressed=true]").count()
        page.click("#view-top")
        top = view()
        assert top != custom
        page.reload(wait_until="networkidle")
        open_board()
        assert view() == top
        assert page.get_attribute("#view-top", "aria-pressed") == "true"
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8792/")
