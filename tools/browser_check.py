"""Local synthetic accounts only. No screenshots during secret handling."""

from concurrent.futures import ThreadPoolExecutor

pool = ThreadPoolExecutor(1)
import os, sys, shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["DJANGO_SETTINGS_MODULE"] = "vault.settings"
import django

django.setup()
from django.conf import settings
from vault.models import User, Device
from vault.crypto import unseal
from django.contrib.sessions.models import Session
from playwright.sync_api import sync_playwright
import pyotp, time

if settings.MODE != "dev":
    raise SystemExit("Development only")
host = "http://127.0.0.1:8765"
out = Path("docs/evidence")
creds = dict(
    line.split()
    for line in Path(sys.argv[1]).read_text().splitlines()
    if len(line.split()) == 2
)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    errors = []
    tab = b.new_page(viewport={"width": 1440, "height": 920})
    tab.set_default_timeout(6000)
    tab.on("pageerror", lambda error: errors.append(str(error)))

    def snap(name):
        tab.evaluate("document.fonts.ready")
        assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
        tab.screenshot(path=str(out / (name + ".png")))

    def go(path):
        response = tab.goto(host + path)
        assert response.status == 200, (path, response.status)

    go("/")
    snap("home")
    for name in ["customer1", "officer1", "auditor", "it1"]:
        go("/login/")
        tab.fill("[name=username]", name)
        tab.fill("[name=password]", creds[name])
        tab.click("main button")
        tab.wait_for_url("**/mfa/")
        session = next(
            c["value"]
            for c in tab.context.cookies()
            if c["name"] == settings.SESSION_COOKIE_NAME
        )
        pending = pool.submit(
            lambda: Session.objects.get(pk=session).get_decoded()["pending"]
        ).result()
        uid = pending["uid"]
        if "seed" in pending:
            key = unseal(f"pending:{uid}", pending["seed"])
        else:
            device = pool.submit(lambda: Device.objects.get(user_id=uid)).result()
            key = unseal(f"device:{uid}", device.secret)
            if device.last >= int(time.time()) // 30:
                time.sleep(31 - time.time() % 30)
        tab.fill("[name=code]", pyotp.TOTP(key).now())
        tab.click("main button")
        if "seed" in pending:
            tab.click("main a[href='/dashboard/']")
        tab.wait_for_url("**/dashboard/")
        assert tab.locator("#chart").count()
        snap(name)
        print(name, "Dashboard OK")
        if name == "customer1":
            for path in [
                "/applications/",
                "/apply/",
                "/profile/",
                "/documents/",
                "/notices/",
                "/case/5/",
                "/case/5/statement/",
            ]:
                go(path)
            go("/dashboard/")
            tab.set_viewport_size({"width": 390, "height": 844})
            with tab.expect_response("**/theme/") as req:
                tab.click("#theme button")
            assert req.value.status == 204
            tab.reload()
            assert (
                tab.locator("html").get_attribute("data-bs-theme")
                == pool.submit(lambda: User.objects.get(pk=uid).theme).result()
            )
            snap("phone")
            go("/case/5/")
            snap("phone-case")
            tab.set_viewport_size({"width": 1440, "height": 920})
        elif name == "officer1":
            go("/customers/")
        elif name == "auditor":
            go("/applications/")
            go("/events/")
            tab.get_by_text("Verify Audit Integrity").click()
            assert "Verified" in tab.locator("#feedback").inner_text()
        else:
            go("/operations/")
        tab.click("aside button")
        tab.wait_for_url("**/login/")
    assert not errors, errors
    b.close()
    print("All dashboard and viewport checks passed.")
