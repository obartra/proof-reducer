"""Optional browser checks. Install Playwright and Chromium separately."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--browser")
parser.add_argument("--axe", type=Path, help="Local axe.min.js for WCAG checks")
parser.add_argument("--capture", type=Path)
args = parser.parse_args()
if args.capture:
    args.capture.mkdir(exist_ok=True)
errors = []
tests = 0
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=args.browser)
    for width, mode in [(390, "dark"), (1440, "light"), (320, "light"),
                        (390, "light"), (1440, "dark"), (840, "light"), (1024, "dark")]:
        page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=mode)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda req: errors.append(req.url) if req.url.startswith("http") else None)
        for file in sorted((here / "mockup").glob("*.html")):
            tests += 1
            page.goto(file.as_uri())
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.documentElement.dataset.theme") == mode
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (file, width)
            page.mouse.move(0, 0)
            if args.capture and width in (390, 1440):
                size = "mobile" if width == 390 else "desktop"
                page.screenshot(path=args.capture / f"{file.stem}-{size}-{mode}.png", full_page=True)
            if args.axe and (width, mode) in [(390, "dark"), (1440, "light")]:
                page.add_script_tag(path=args.axe)
                issues = page.evaluate("""async () => (await axe.run({
                  runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}
                })).violations.map(v => [v.id, v.nodes.map(n=>n.target)])""")
                if issues:
                    errors.append((file.name, width, issues))
            page.locator("#theme").click()
            assert page.evaluate("document.documentElement.dataset.theme") != mode
            page.locator("#theme").click()
            if width <= 980:
                page.locator("header summary").click()
                assert page.locator(".menu").is_visible()
                page.keyboard.press("Escape")
                assert not page.locator(".menu").is_visible()
            if file.stem == "index":
                page.locator("[aria-controls=report]").click()
                assert page.locator("#report").is_visible()
                page.locator(".copy").last.click()
                page.wait_for_function("document.querySelectorAll('.copy')[1].innerText!='Copy'")
            if file.stem == "benchmarks":
                page.evaluate("document.querySelectorAll('.record').forEach(r=>r.open=true)")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print("Checked", width, mode, flush=True)
        page.close()
    page = browser.new_page(java_script_enabled=False)
    page.goto((here / "mockup/index.html").as_uri())
    assert all(page.locator("#" + key).is_visible() for key in ("trim", "report"))
    assert not page.locator("#theme").is_visible()
    browser.close()
print(tests, "layouts tested")
if errors:
    raise SystemExit(str(errors))
