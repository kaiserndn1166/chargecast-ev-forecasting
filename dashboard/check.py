"""Smoke test local preview with Playwright and installed Chrome."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width":1380,"height":930})
    page.on("pageerror", lambda e: print(e))
    page.on("console",lambda m: print(m.text) if m.type=="error" else None)
    page.goto((root/"ChargeCast.html").as_uri())
    page.wait_for_selector(".donut",timeout=8000)
    page.screenshot(path=root/"overview.png",full_page=True)
    page.locator("[data-device]").first.click()
    page.select_option("#day", index=0)
    page.screenshot(path=root/"device.png",full_page=True)
    page.get_by_text("Models",exact=True).click()
    page.screenshot(path=root/"models.png",full_page=True)
    page.get_by_text("Busy days",exact=True).click()
    assert "2,357" in page.locator("#matrix").inner_text()
    page.screenshot(path=root/"busy.png",full_page=True)
    page.locator("#slider").press("ArrowRight")
    assert page.locator("#value").inner_text()=="3.2"
    page.select_option("#period","September")
    page.select_option("#model","4")
    page.get_by_text("Overview",exact=True).click()
    assert "36,483" in page.locator(".donut").inner_text()
    page.set_viewport_size({"width":375,"height":820})
    page.wait_for_timeout(400)
    for i in range(4):
        page.locator("nav button").nth(i).click()
        assert page.evaluate("document.body.scrollWidth <= innerWidth"),i
    browser.close()
    print("Preview checks passed")
