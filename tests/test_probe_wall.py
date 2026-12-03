"""Run python tests/test_probe_wall.py [atlas URL] with Playwright and Chromium."""
import json
import math
from pathlib import Path
import re
from shutil import which
import sys

from playwright.sync_api import expect, sync_playwright

from test_atlas_contours import image, local_atlas, settle


def subtract(a, b):
    return tuple(x-y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return (y*k-z*j, z*i-x*k, x*j-y*i)


def on_wall(point, mesh):
    # Check the displayed coordinates to within their rounding precision.
    tolerance = 0.02
    for face in mesh["f"]:
        a, b, c = [mesh["v"][i] for i in face]
        normal = cross(subtract(b, a), subtract(c, a))
        length = math.sqrt(dot(normal, normal))
        if not length or abs(dot(normal, subtract(point, a))) > tolerance * length:
            continue
        for start, end in ((a, b), (b, c), (c, a)):
            edge = subtract(end, start)
            if dot(normal, cross(edge, subtract(point, start))) < -tolerance * length * math.dist(start, end):
                break
        else:
            return True
    return False


def inspect_wall(page, meshes, key, wall_id):
    page.select_option("#refStation", key)
    settle(page)
    scan = page.locator("#refSection")
    canvas = page.locator("#refCanvas")
    toggle = page.locator("#refPlace")
    status = page.locator("#refPositionValue")
    yaw = page.locator("#refYaw").input_value()

    def point():
        coords = tuple(map(float, re.findall(r"-?\d+(?:\.\d+)?", status.inner_text())))
        assert len(coords) == 3 and on_wall(coords, meshes[wall_id]), (key, coords)
        return coords

    preset = point()
    original = image(scan)
    toggle.click()
    expect(toggle).to_have_attribute("aria-pressed", "true")
    settle(page)
    assert image(scan) == original
    # Select an actual painted wall pixel away from the outer silhouette.
    pixel = canvas.evaluate("""c=>{
      const {width:w,height:h}=c,rgba=c.getContext('2d').getImageData(0,0,w,h).data;
      const hits=[];
      for(let y=20;y<h-20;y+=5)for(let x=20;x<w-20;x+=5){
        const k=4*(y*w+x);
        if(rgba[k+3]===255 && rgba[k]>rgba[k+1]*1.15) hits.push([x,y]);
      }
      const [x,y]=hits[Math.floor(hits.length*.55)];
      return {x:(x+.5)*c.clientWidth/w,y:(y+.5)*c.clientHeight/h};
    }""")
    canvas.click(position=pixel)
    settle(page)
    moved = point()
    assert math.dist(preset, moved) > 1 and image(scan) != original
    canvas.click(position={"x": 1, "y": 1})
    settle(page)
    assert point() == moved
    canvas.focus()
    canvas.press("ArrowRight")
    settle(page)
    assert point() != moved
    moved = point()
    assert page.locator("#refYaw").input_value() == yaw
    toggle.click()
    settle(page)
    page.locator("#refPoseReset").click()
    settle(page)
    assert point() == moved
    page.locator("#refPositionReset").click()
    settle(page)
    assert point() == preset and image(scan) == original


def verify(url):
    source = (Path(__file__).resolve().parents[1] / "reference.js").read_text()
    parts, _ = json.JSONDecoder().raw_decode(source.split("const parts=", 1)[1])
    meshes = {obj["id"]: obj for obj in parts}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        assert page.goto(url).ok
        for key, wall in [("celiac","FJ2564"), ("gastric","FJ2564"), ("duodenum","FJ2573")]:
            inspect_wall(page, meshes, key, wall)
        page.locator("#refPlace").click()
        page.select_option("#refStation", "")
        expect(page.locator("#refPlace")).to_be_disabled()
        expect(page.locator("#refPlace")).to_have_attribute("aria-pressed", "false")
        expect(page.locator("#refPositionReset")).to_be_disabled()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    with local_atlas() as local:
        verify(sys.argv[1] if len(sys.argv) > 1 else local)
    print("Verified station and picked origins on the wall meshes, linked sections, keyboard and position reset.")
