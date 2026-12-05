import time
from playwright.sync_api import sync_playwright

playwright = sync_playwright().start()
browser = playwright.chromium.launch(channel="chrome", headless=False, args=["--start-maximized"])
context = browser.new_context(no_viewport=True)
page = context.new_page()
page.goto("http://localhost:5000/admin-login.html")
page.wait_for_selector("input[type='email'], #email", timeout=10000)

email_input = page.query_selector("input[type='email']") or page.query_selector("#email")
password_input = page.query_selector("input[type='password']") or page.query_selector("#password")

email_input.fill("admin@example.com")
password_input.fill("Admin@12345")

submit = page.query_selector("button[type='submit']") or page.query_selector("form button")
submit.click()

page.wait_for_timeout(2000)
print("Current URL:", page.url, flush=True)
print("Page title:", page.title(), flush=True)

# Keep this process (and the browser) alive so the window stays open
# after this script's launcher returns.
while True:
    time.sleep(3600)
