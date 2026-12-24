"""Sign in once manually through Live View, then reuse the session on every later run."""
import os
import sys

import httpx
from playwright.sync_api import sync_playwright

profile, account_url = sys.argv[1], sys.argv[2]
token = os.environ["GL_API_TOKEN"]
gologin = httpx.Client(base_url="https://api.gologin.com", timeout=60,
                       headers={"Authorization": f"Bearer {token}"})

# starts a cloud session
session = gologin.post(f"/browser/{profile}/web", json={}).raise_for_status().json()
try:
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(  # attaches to that session
            f"wss://cloudbrowser.gologin.com/connect?token={token}&profile={profile}",
            no_defaults=True, timeout=90_000)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(account_url)
        # If a site shows its sign-in form without redirecting,
        # check for an element that only signed-in users see.
        if not page.url.startswith(account_url):  # the site redirected to its sign-in page
            print("Sign in here, code included:", session["remoteOrbitaUrl"])
            # waits up to 10 minutes for a person
            page.wait_for_url(lambda url: url.startswith(account_url), timeout=600_000)
        print("Signed in:", page.title(), page.url)
        browser.close()
finally:  # ends the session, and the profile saves its cookies and storage for the next run
    gologin.delete(f"/browser/{profile}/web")
