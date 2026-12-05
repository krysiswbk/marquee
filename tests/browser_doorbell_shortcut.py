"""Rendered HA popup shortcut checks at the household kiosk sizes."""

import os
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = Path(os.environ.get("MARQUEE_SHORTCUT_EVIDENCE", "/home/wbk/REPORTS/kiosk-dashboard-20261205/ha-shortcuts"))
BASELINE = os.environ.get("MARQUEE_DOORBELL_BASELINE") == "1"
HA_BASE = "http://10.10.9.5:8123/dashboard-homepage"


def state():
    return {
        "fresh": True, "lock": "locked", "sleeping": True,
        "guests": False, "garage_occupied": False,
        "people": [{"name": "Alex", "state": "Home"}],
        "openings": [], "events": [], "cards": [], "alerts": [],
        "timestamp": datetime.now(timezone.utc).timestamp(),
    }


def routes(request):
    url = request.request.url
    if url.startswith("http://10.10.9.5:8123/local/kiosk-marquee.html"):
        return request.fulfill(path=str(ROOT / "integrations/homeassistant/kiosk_marquee_wrapper.html"), content_type="text/html")
    if url.startswith(HA_BASE):
        view = "Cameras" if "/cameras" in url else "Home controls"
        return request.fulfill(body=f"<h1>{view}</h1>", content_type="text/html")
    path = url.split("?", 1)[0].split("10.10.9.37:8084", 1)[-1].split("marquee.test", 1)[-1]
    if path in ("/kiosk", "/live"):
        return request.fulfill(path=str(ROOT / "output/index.html"), content_type="text/html")
    if path == "/api/brain":
        return request.fulfill(json=state())
    if path in ("/api/config", "/settings.json", "/live-settings.json"):
        return request.fulfill(json={"providers": {}, "fallback": {}, "transitionMs": 0})
    if path in ("/ambient.json", "/ha-weather.json"):
        return request.fulfill(json={})
    asset = ROOT / "output" / path.lstrip("/")
    if asset.is_file():
        return request.fulfill(path=str(asset))
    return request.fulfill(json={})


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=os.environ.get("MARQUEE_CHROMIUM"), args=["--no-sandbox"]
    )
    dest = EVIDENCE / ("before" if BASELINE else "after")
    dest.mkdir(parents=True, exist_ok=True)
    for width, height in ((1500, 971), (1024, 600)):
        page = browser.new_page(viewport={"width": width, "height": height})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("**/*", routes)
        page.goto("http://10.10.9.5:8123/local/kiosk-marquee.html", wait_until="domcontentloaded")
        popup = page.frame_locator("#marquee")
        popup.locator("body.idle #brain-house[data-state=ready]").wait_for()
        page.wait_for_timeout(650)
        page.screenshot(path=str(dest / f"ha-popup-{width}x{height}.png"))
        if not BASELINE:
            assert not errors, errors
            assert popup.get_by_role("button", name="Home controls in Home Assistant").count() == 1
            doorbell = popup.get_by_role("button", name="Doorbell camera in Home Assistant")
            assert doorbell.is_visible()
            assert doorbell.inner_text() == "Doorbell"
            home_box = popup.get_by_role("button", name="Home controls in Home Assistant").bounding_box()
            door_box = doorbell.bounding_box()
            dock_box = popup.locator(".brain-dock").bounding_box()
            assert door_box["width"] >= 44 and door_box["height"] >= 44
            assert door_box["x"] >= home_box["x"] + home_box["width"]
            assert door_box["x"] + door_box["width"] <= dock_box["x"] + dock_box["width"]
            assert door_box["y"] >= dock_box["y"] and door_box["y"] + door_box["height"] <= dock_box["y"] + dock_box["height"]
            assert popup.locator(".brain-dock").evaluate("el => el.getBoundingClientRect().top >= document.querySelector('#brain-agenda').getBoundingClientRect().bottom - 1")
            assert popup.locator("html").evaluate("el => el.scrollWidth <= innerWidth")
            doorbell.focus()
            assert doorbell.evaluate("el => el === document.activeElement")
            doorbell.press("Enter")
            page.get_by_role("heading", name="Cameras").wait_for()
            assert page.url == HA_BASE + "/cameras?BrowserID=a38e5c41-b99f0451"
            page.goto("http://10.10.9.5:8123/local/kiosk-marquee.html", wait_until="domcontentloaded")
            home = page.frame_locator("#marquee").get_by_role("button", name="Home controls in Home Assistant")
            home.click()
            page.get_by_role("heading", name="Home controls").wait_for()
            assert page.url == HA_BASE + "/0?BrowserID=a38e5c41-b99f0451"
            page.goto("http://10.10.9.5:8123/local/kiosk-marquee.html", wait_until="domcontentloaded")
            page.locator("#ha-actions").get_by_role("link", name="Cameras").click()
            page.get_by_role("heading", name="Cameras").wait_for()
            page.goto("http://10.10.9.5:8123/local/kiosk-marquee.html", wait_until="domcontentloaded")
            page.locator("#ha-actions").get_by_role("link", name="Home controls").click()
            page.get_by_role("heading", name="Home controls").wait_for()
        page.close()

    if not BASELINE:
        for route in ("/kiosk", "/kiosk?display=hubs", "/live?display=garage"):
            page = browser.new_page(viewport={"width": 1024, "height": 600})
            page.route("**/*", routes)
            page.goto("http://marquee.test" + route, wait_until="domcontentloaded")
            page.locator(".brain-dock").wait_for(state="attached")
            assert page.get_by_role("button", name="Doorbell camera in Home Assistant").count() == 0
            assert page.get_by_role("button", name="Home controls in Home Assistant").count() == 0
            page.close()
    browser.close()
    print("PASS: HA wrapper home and camera routes, focus, and direct/Cast isolation")
