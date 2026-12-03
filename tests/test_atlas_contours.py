"""Browser acceptance for the published atlas or a local checkout.

Install Playwright for Python and Chromium, then run this file directly.
Pass an optional URL to test a deployment.
"""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread
import sys

from playwright.sync_api import expect, sync_playwright


@contextmanager
def local_atlas():
    root = Path(__file__).resolve().parents[1]
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()


def settle(page):
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")


def image(canvas):
    return canvas.evaluate("c => c.toDataURL()")


def verify(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        assert page.goto(url).ok
        station = page.locator("#refStation")
        legend = page.locator("#contourLegend")
        scan = page.locator("#refSection")
        model = page.locator("#refCanvas")
        status = page.locator("#contourStatus")
        aperture = page.get_by_label("扇面开角", exact=True)
        expect(aperture).to_have_value("180")
        settle(page)
        depth = page.get_by_label("成像深度", exact=True)
        layout = page.get_by_role("combobox", name="显示方式", exact=True)
        expect(depth).to_have_value("80")
        expect(layout).to_have_value("rect")
        rectangle, model_at_80 = image(scan), image(model)
        names_at_80 = set(legend.get_by_role("button").all_text_contents())
        depth.fill("20")
        settle(page)
        expect(page.locator("#refDepthValue")).to_have_text("20 mm")
        assert set(legend.get_by_role("button").all_text_contents()) < names_at_80
        assert image(scan) != rectangle and image(model) != model_at_80
        depth.fill("160")
        settle(page)
        assert names_at_80 <= set(legend.get_by_role("button").all_text_contents())
        station.select_option("gastric")
        expect(depth).to_have_value("160")
        station.select_option("celiac")
        page.locator("#refPoseReset").click()
        settle(page)
        expect(depth).to_have_value("80")
        assert image(scan) == rectangle
        layout.select_option("fan")
        settle(page)
        assert image(scan) != rectangle and image(model) == model_at_80
        assert set(legend.get_by_role("button").all_text_contents()) == names_at_80
        wide_section, wide_model = image(scan), image(model)
        wide_names = set(legend.get_by_role("button").all_text_contents())
        # Samples near both lateral edges should be inside a semicircle.
        def lateral_edges():
            return scan.evaluate("""c => [145,415].map(x=>{
                const ctx=c.getContext('2d');
                const pixel=(x,y)=>ctx.getImageData(x,y,1,1).data.slice(0,3).join();
                return pixel(x,36)!==pixel(0,0);
            })""")
        assert lateral_edges() == [True, True]
        aperture.fill("60")
        settle(page)
        assert lateral_edges() == [False, False]
        assert image(scan) != wide_section and image(model) != wide_model
        assert set(legend.get_by_role("button").all_text_contents()) < wide_names
        expect(page.locator("#refTurn")).to_have_value("0")
        expect(page.locator("#refTilt")).to_have_value("0")
        station.select_option("gastric")
        expect(aperture).to_have_value("60")
        station.select_option("")
        expect(aperture).to_be_disabled()
        expect(depth).to_be_disabled()
        expect(layout).to_be_disabled()
        station.select_option("celiac")
        aperture.fill("179")
        aperture.press("ArrowRight")
        expect(page.locator("#refApertureValue")).to_have_text("180°")
        aperture.fill("100")
        page.locator("#refPoseReset").click()
        settle(page)
        assert image(scan) == wide_section and image(model) == wide_model

        for key, target in [("celiac", "腹腔干"), ("gastric", "胰腺"), ("duodenum", "下腔静脉")]:
            station.select_option(key)
            settle(page)
            button = legend.get_by_role("button", name=target, exact=True)
            expect(button).to_have_count(1)
            baseline, overview = image(scan), image(model)
            button.focus()
            page.keyboard.press("Enter")
            expect(button).to_have_attribute("aria-pressed", "true")
            expect(status).to_contain_text(target)
            assert image(scan) != baseline and image(model) != overview
            page.locator("#locateModel").click()
            expect(page.locator("#modelCaption")).to_contain_text(target)
            section = image(scan)
            page.locator("#refYaw").fill("60")
            settle(page)
            assert image(scan) == section
            page.locator("#refReset").click()
            button.click()
            settle(page)
            assert image(scan) == baseline and image(model) == overview

        # At the default gastric pose the aorta lies entirely on the image's left.
        station.select_option("gastric")
        # Pick the corrected contour from its actual mesh colour, in CSS pixels.
        for mode in ("fan", "rect"):
            layout.select_option(mode)
            settle(page)
            pos = scan.evaluate("""c => {
                const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
                for(let i=0;i<d.length;i+=4){
                    if(d[i]===173 && d[i+1]===65 && d[i+2]===67){
                        return {x:((i/4)%c.width+.5)*c.clientWidth/c.width,
                                y:(Math.floor(i/4/c.width)+.5)*c.clientHeight/c.height};
                    }
                }
            }""")
            assert pos, "Expected the default gastric plane to intersect the aorta"
            assert pos["x"] < scan.evaluate("c => c.clientWidth / 2"), mode
            scan.click(position=pos)
            expect(status).to_contain_text("腹主动脉")
            legend.get_by_role("button", name="腹主动脉", exact=True).click()
            expect(status).to_be_empty()
        page.get_by_label("动脉", exact=True).uncheck()
        expect(legend.get_by_role("button", name="腹主动脉", exact=True)).to_have_count(0)
        expect(status).to_be_empty()
        for checkbox in page.locator("#refGroups input").all():
            checkbox.uncheck()
        expect(status).to_contain_text("没有可见轮廓")
        expect(legend.get_by_role("button")).to_have_count(0)
        station.select_option("")
        expect(legend).to_be_hidden()
        for checkbox in page.locator("#refGroups input").all():
            checkbox.check()
        station.select_option("celiac")
        settle(page)
        previous = set(legend.get_by_role("button").all_text_contents())
        page.locator("#refTilt").fill("90")
        settle(page)
        assert set(legend.get_by_role("button").all_text_contents()) != previous
        page.locator("#refPoseReset").click()
        settle(page)
        assert set(legend.get_by_role("button").all_text_contents()) == previous
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#refFocus").select_option("ducts")
        settle(page)
        expect(station).to_have_value("duodenum")
        assert set(legend.get_by_role("button").all_text_contents()) == {"胰管", "胆总管"}
        for name in ("胆总管", "胰管"):
            legend.get_by_role("button", name=name, exact=True).click()
            expect(page.locator("#modelCaption")).to_contain_text(name)
        page.locator("#refFocus").select_option("肝总管")
        settle(page)
        expect(legend.get_by_role("button")).to_have_count(0)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with local_atlas() as local:
        verify(sys.argv[1] if len(sys.argv) > 1 else local)
    print("Passed all three station landmarks, contour picking, paired highlights and visibility changes.")
