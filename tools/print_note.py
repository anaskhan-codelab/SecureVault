import base64
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which("chromium"))
    page=browser.new_page()
    page.set_content(Path("docs/design.html").read_text(encoding="utf8").replace("../static/logo.svg","data:image/svg+xml;base64,"+base64.b64encode(Path("static/logo.svg").read_bytes()).decode()))
    page.emulate_media(media="print")
    gaps=page.evaluate("""[...document.querySelectorAll("footer")].map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom)""")
    print("Clearance above footers",gaps)
    assert min(gaps)>5
    page.pdf(path="docs/SecureVault-design.pdf",print_background=True,prefer_css_page_size=True)
    browser.close()
