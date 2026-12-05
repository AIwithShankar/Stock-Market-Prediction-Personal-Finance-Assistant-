import time
from playwright.sync_api import sync_playwright

EMAIL = "demo.student@example.com"
PASSWORD = "Student@12345"
NAME = "Demo Student"

playwright = sync_playwright().start()
browser = playwright.chromium.launch(channel="chrome", headless=False, args=["--start-maximized"])
context = browser.new_context(no_viewport=True)
page = context.new_page()

page.goto("http://localhost:5000/register.html")
page.wait_for_selector("#name", timeout=10000)
page.fill("#name", NAME)
page.fill("#email", EMAIL)
page.fill("#password", PASSWORD)
page.click("#registerBtn")

# Give the register call a moment; if the account already exists, fall back to login.
page.wait_for_timeout(2000)

if "login" not in page.url and "register" not in page.url:
    print("Registered and redirected to:", page.url, flush=True)
else:
    print("Register may have failed (account exists?), trying login instead.", flush=True)
    page.goto("http://localhost:5000/login.html")
    page.wait_for_selector("#email", timeout=10000)
    page.fill("#email", EMAIL)
    page.fill("#password", PASSWORD)
    page.click("button[type='submit']")
    page.wait_for_timeout(2000)

print("Current URL:", page.url, flush=True)
print("Page title:", page.title(), flush=True)

while True:
    time.sleep(3600)
