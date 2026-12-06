"""Responsive active-destination identity and direct-rail behavior."""

import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
VIEWPORTS = [(360, 800), (393, 852), (430, 932), (700, 900),
             (1024, 600), (1280, 600), (1500, 900)]
DESTINATIONS = ("plex", "nhl", "ufc", "pfl", "weather", "tv", "astronomy", "gaming",
                "calendar", "movies", "trailers", "major_events", "music")
TEST_DESTINATIONS = DESTINATIONS
LABELS = {"plex": "Now playing", "nhl": "NHL", "ufc": "UFC", "pfl": "PFL",
          "weather": "Weather", "tv": "TV", "astronomy": "Sky", "gaming": "Gaming",
          "calendar": "Calendar", "movies": "Movies", "trailers": "Trailers",
          "major_events": "Events", "music": "Music"}


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=os.environ.get("MARQUEE_CHROMIUM"), args=["--no-sandbox"]
    )
    for width, height in VIEWPORTS:
        for destination in TEST_DESTINATIONS:
            page = browser.new_page(viewport={"width": width, "height": height})

            def route(route):
                path = route.request.url.split("?", 1)[0].split("marquee.test", 1)[-1]
                if path in ("/kiosk", "/live"):
                    return route.fulfill(path=str(ROOT / "output/index.html"), content_type="text/html")
                asset = ROOT / "output" / path.lstrip("/")
                if asset.is_file():
                    return route.fulfill(path=str(asset))
                if path == "/api/config":
                    return route.fulfill(json={
                        "providers": {key: {"enabled": True, "targets": ["kiosk"]}
                                      for key in (*DESTINATIONS, "plex")},
                        "fallback": {},
                    })
                if path == "/contexts":
                    return route.fulfill(json={"contexts": [
                        {"id": f"{key}:one", "provider": key, "title": f"{key.upper()} fixture",
                         "starts": "2099-01-01T12:00:00Z"}
                        for key in DESTINATIONS
                    ], "browse": {key: [{"id": f"{key}:browse", "provider": key,
                                        "title": f"{key.upper()} fixture",
                                        "starts": "2099-01-01T12:00:00Z"}]
                                  for key in ("nhl", "ufc", "pfl")}})
                if path == "/providers":
                    return route.fulfill(json={"providers": {
                        **{key: {"state": "ok"} for key in DESTINATIONS},
                        "plex": {"state": "ok", "contexts": [{"playing": True, "title": "Fixture"}]},
                    }})
                if path == "/now-playing.json":
                    return route.fulfill(json={"playing": True, "state": "playing",
                                               "type": "episode", "key": "fixture",
                                               "title": "Fixture"})
                if path in ("/settings.json", "/live-settings.json"):
                    return route.fulfill(json={"transitionMs": 0})
                if path == "/ambient.json":
                    return route.fulfill(json={"opacity": 0})
                return route.fulfill(json={})

            page.route("**/*", route)
            page.goto("http://marquee.test/kiosk", wait_until="domcontentloaded")
            page.wait_for_selector('.kiosk-primary [data-view=""][aria-current="page"]')
            assert page.locator('[aria-current="page"]').count() == 1, (width, "home")
            assert page.locator('.kiosk-more[aria-current]').count() == 0
            assert page.locator('.kiosk-menu a[href="/live"][aria-current]').count() == 0
            assert page.evaluate("new URL(location.href).searchParams.get('view') === null")
            assert page.locator('.kiosk-primary a[data-view]').evaluate_all(
                "els => { const marks = els.map(el => el.querySelector('svg')?.innerHTML); "
                "return marks.length === new Set(marks).size && marks.every(Boolean); }"
            )

            page.goto(f"http://marquee.test/kiosk?view={destination}", wait_until="domcontentloaded")
            page.wait_for_selector(f'.kiosk-primary [data-view="{destination}"][aria-current="page"]')
            page.wait_for_function("document.body.classList.contains('kiosk-now-playing') || document.querySelector('.kiosk-primary [data-view=plex]') && document.querySelector('.kiosk-primary [data-view=gaming]')")

            assert page.locator('[aria-current="page"]').count() == 1, (width, destination)
            assert page.locator('.kiosk-more[aria-current]').count() == 0
            assert page.locator('.kiosk-menu a[href="/live"][aria-current]').count() == 0

            active = page.locator(f'.kiosk-primary [data-view="{destination}"]')
            assert active.locator(".kiosk-label").is_visible(), (width, destination)
            assert active.locator(".kiosk-label").inner_text() == LABELS[destination]
            assert active.evaluate("el => el.offsetHeight >= 44 && el.getBoundingClientRect().width >= 44")
            assert active.locator(".kiosk-label").evaluate(
                "el => el.getClientRects().length === 1 && el.offsetHeight < 30")
            assert page.locator('.kiosk-primary [data-view=""]').count() == 1
            assert page.locator(".kiosk-rail").evaluate(
                "el => el.scrollWidth <= el.clientWidth + 1")
            assert page.locator(".kiosk-primary").evaluate(
                "el => [...el.querySelectorAll('a:not([hidden])')].every(a => a.offsetHeight >= 44)")
            assert page.locator(".kiosk-primary").evaluate(
                "el => el.scrollWidth <= el.clientWidth + 1"), (width, destination, "destination row overflow")
            rail_metrics = page.locator(".kiosk-rail").evaluate("el => { const icon = el.querySelector('.kiosk-primary a:not([hidden]) .kiosk-icon'); const primary = el.querySelector('.kiosk-primary'); const brand = el.querySelector('.kiosk-brand'); return {height: el.getBoundingClientRect().height, icon: icon.getBoundingClientRect().width, type: getComputedStyle(primary.querySelector('a')).fontSize, justify: getComputedStyle(primary).justifyContent, centered: primary.getBoundingClientRect().left + primary.getBoundingClientRect().width / 2, brandRight: brand.getBoundingClientRect().right}; }")
            assert rail_metrics["height"] == 62, (width, rail_metrics)
            if width <= 700:
                assert abs(rail_metrics["icon"] - 16.8) < 0.1, (width, rail_metrics)
            elif width < 1200:
                assert rail_metrics["icon"] == 18, (width, rail_metrics)
                assert rail_metrics["type"] == "16px", (width, rail_metrics)
                assert rail_metrics["justify"] == "center", (width, rail_metrics)
            else:
                assert rail_metrics["icon"] == 22, (width, rail_metrics)
                assert rail_metrics["type"] == "17px", (width, rail_metrics)
                assert rail_metrics["justify"] == "center", (width, rail_metrics)
                assert rail_metrics["centered"] > rail_metrics["brandRight"], (width, rail_metrics)

            destination_links = page.locator(
                f'.kiosk-primary [data-view="{destination}"], .kiosk-menu [data-view="{destination}"]'
            )
            assert destination_links.first.locator(".kiosk-icon svg").count() == 1
            assert destination_links.first.locator(".kiosk-icon").get_attribute("aria-hidden") == "true"
            assert destination_links.first.get_attribute("aria-label") == LABELS[destination]
            assert destination_links.first.locator(".kiosk-icon svg").evaluate(
                "el => getComputedStyle(el).stroke === 'currentColor' || getComputedStyle(el).stroke !== 'none'"
            )

            # Exercise real rendered pointer activation repeatedly after the
            # destination refreshes its panel and rail state. The delegated
            # rail handler must survive each redraw without double navigation.
            for target in ("weather", "calendar", "plex", destination):
                link = page.locator(f'.kiosk-primary [data-view="{target}"]')
                if not link.is_visible():
                    page.locator(".kiosk-more").click()
                    page.locator(f'.kiosk-menu [data-view="{target}"]').click()
                else:
                    link.click()
                page.wait_for_function(
                    "target => new URL(location.href).searchParams.get('view') === target",
                    arg=target or None,
                )
                page.wait_for_selector(f'[aria-current="page"][data-view="{target}"]')

            if width <= 430:
                assert page.locator(".kiosk-more").evaluate(
                    "el => !el.hidden && el.getBoundingClientRect().width >= 44")
                page.locator(".kiosk-more").press("Enter")
                page.wait_for_function("document.querySelector('.kiosk-menu[open]') !== null")
                assert page.locator('.kiosk-primary [data-view=""]').count() == 1
                assert page.locator('.kiosk-menu [data-view=""]').count() == 0
                assert page.locator('[aria-current="page"]').count() == 1
                assert page.locator('.kiosk-more[aria-current]').count() == 0
                assert page.locator('.kiosk-menu a[href="/live"][aria-current]').count() == 0
                page.keyboard.press("Escape")
                page.wait_for_function("document.querySelector('.kiosk-menu[open]') === null")

            home = page.locator('.kiosk-primary [data-view=""]')
            home.focus()
            if width <= 430:
                # A queued dialog close event must not steal focus after Home
                # receives it; otherwise Enter reopens More instead.
                page.evaluate("document.querySelector('.kiosk-menu').dispatchEvent(new Event('close'))")
                assert page.evaluate("document.activeElement?.dataset.view === ''"), (width, destination)
            home.press("Enter")
            try:
                page.wait_for_function("new URL(location.href).searchParams.get('view') === null", timeout=3000)
            except Exception as error:
                focus = page.evaluate("document.activeElement?.outerHTML")
                raise AssertionError((width, height, destination, page.url, focus)) from error
            page.wait_for_function("document.activeElement?.dataset.view === ''")
            assert page.locator('.kiosk-primary [data-view=""][aria-current="page"]').count() == 1
            assert page.locator('[aria-current="page"]').count() == 1
            assert page.locator('.kiosk-more[aria-current]').count() == 0
            assert page.locator('.kiosk-menu a[href="/live"][aria-current]').count() == 0
            assert page.evaluate("document.activeElement?.dataset.view === ''")
            page.close()
    browser.close()
    print("PASS: active labels, fit, Home, More, focus, and return-to-dashboard hold across rail widths")
