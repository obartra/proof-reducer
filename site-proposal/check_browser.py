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
            names = page.locator(".copy").evaluate_all("els=>els.map(el=>el.getAttribute('aria-label'))")
            assert len(set(names)) == len(names) and all(names), (file, names)
            page.locator("#theme").click()
            assert page.evaluate("document.documentElement.dataset.theme") != mode
            page.locator("#theme").click()
            primary = page.locator("header nav")
            assert primary.count() == 1 and not page.locator("header details, .local").count()
            assert primary.locator("a").all_text_contents() == ["Guide", "Evidence", "Docs", "Verify a result"]
            assert primary.locator("[aria-current]").count() == int(file.stem != "index")
            assert primary.evaluate("""nav => {
                const links = [...nav.children].map(el => el.getBoundingClientRect())
                return links.every((r, i) => r.height >= 40 && (!i || r.left >= links[i - 1].right))
            }""")
            footer_links = page.locator("footer a").evaluate_all("els => els.map(a => a.getAttribute('href'))")
            assert {p.name for p in file.parent.glob("*.html") if p.stem != "index"} <= set(footer_links)
            if file.stem == "verify" and width >= 1024:
                assert page.locator("#build-and-replay h2").bounding_box()["y"] < 640
                docs = primary.get_by_text("Docs", exact=True)
                docs.hover()
                assert docs.evaluate("""el => getComputedStyle(el, '::after').transform
                    !== getComputedStyle(el.parentElement.querySelector('[aria-current]'), '::after').transform""")
            if file.stem != "index":
                assert page.locator(".outline a").count() == page.locator("section[id]").count()
                assert page.locator(".outline").is_visible() == (width > 980)
                if file.stem != "verify":
                    assert page.locator(".siblings [aria-current=page]").count() == 1
                if width > 980:
                    first = page.locator(".outline a").first
                    first.click()
                    assert page.url.endswith(first.get_attribute("href"))
                    page.wait_for_function("document.querySelector('.outline a[aria-current]')")
            if file.stem == "index":
                report = page.locator("[aria-controls=report]")
                trim = page.locator("[aria-controls=trim]")
                copy = page.locator(".copy").last
                page.evaluate("""Object.defineProperty(navigator, 'clipboard', {value: {
                    writeText: async t => {window.copied=t}
                }})""")
                copy.click()
                assert page.evaluate("window.copied") == page.locator("#trim").text_content()
                assert copy.inner_text() == "Copied"
                report.click()
                assert copy.inner_text() == "Copy" and page.locator("#report").is_visible()
                page.evaluate("() => {navigator.clipboard.writeText = async () => {throw Error('denied')}}")
                copy.click()
                assert page.evaluate("getSelection().toString()") == page.locator("#report").text_content()
                assert copy.inner_text() == "Selected"
                trim.click()
                assert copy.inner_text() == "Copy"
                page.evaluate("() => {navigator.clipboard.writeText = () => new Promise(r => window.done=r)}")
                copy.click()
                report.click()
                page.evaluate("window.done()")
                assert copy.inner_text() == "Copy"
            if file.stem == "benchmarks":
                results = page.locator(".results").bounding_box()
                assert results["y"] + results["height"] < (760 if width <= 480 else 590)
                assert page.locator(".result .track").count() == 3
                page.evaluate("document.querySelectorAll('.record').forEach(r=>r.open=true)")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print("Checked", width, mode, flush=True)
        page.close()
    page = browser.new_page(reduced_motion="reduce")
    page.goto((here / "mockup/index.html").as_uri())
    assert page.evaluate("document.getAnimations().length === 0")
    page.close()
    page = browser.new_page(java_script_enabled=False)
    page.goto((here / "mockup/index.html").as_uri())
    assert all(page.locator("#" + key).is_visible() for key in ("trim", "report"))
    assert not page.locator("#theme").is_visible()
    page.goto((here / "mockup/docs.html").as_uri())
    assert page.locator(".siblings a").last.is_visible()
    assert page.locator(".primary a").first.is_visible()
    browser.close()
print(tests, "layouts tested")
if errors:
    raise SystemExit(str(errors))
