import time
from pathlib import Path

from playwright.sync_api import sync_playwright


APP_URL = "https://rq-cbm.streamlit.app/"
MAX_WAIT_SECONDS = 480
CHECK_INTERVAL = 10
SLEEP_TEXT = "Yes, get this app back up!"


def inspect_page(page):
    """Return the current page text."""
    try:
        return page.locator("body").inner_text(timeout=10000)
    except Exception:
        return ""


def app_is_running(page):
    """Check whether the Streamlit application has loaded."""
    text = inspect_page(page).lower()

    if not text or SLEEP_TEXT.lower() in text:
        return False

    app_shell = page.locator('[data-testid="stAppViewContainer"]')

    try:
        if app_shell.count() > 0:
            return True
    except Exception:
        pass

    try:
        main = page.locator('[data-testid="stMain"]')
        if main.count() > 0 and main.is_visible():
            return True
    except Exception:
        pass

    return False


def save_diagnostics(page):
    """Save a screenshot and page text if something goes wrong."""
    try:
        page.screenshot(path="wake_failure.png", full_page=True)
        print("Saved screenshot: wake_failure.png")
    except Exception as error:
        print(f"Screenshot failed: {error}")

    try:
        Path("wake_failure.txt").write_text(
            inspect_page(page),
            encoding="utf-8",
        )
        print("Saved page text: wake_failure.txt")
    except Exception as error:
        print(f"Text capture failed: {error}")


def main():
    print(f"Checking Streamlit app: {APP_URL}")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_default_timeout(15000)

        try:
            response = page.goto(
                APP_URL,
                wait_until="domcontentloaded",
                timeout=60000,
            )

            if response:
                print(f"HTTP status: {response.status}")

            page.wait_for_timeout(5000)

            if app_is_running(page):
                print("SUCCESS: App is already running.")
                return

            text = inspect_page(page)
            if SLEEP_TEXT.lower() in text.lower():
                print("Sleeping page detected.")
                button = page.get_by_role("button", name=SLEEP_TEXT)

                if button.count() == 0:
                    raise RuntimeError("Wake-up button not found.")

                print("Clicking wake-up button...")
                button.first.click()
            else:
                print("App is not clearly running or sleeping.")
                print("Waiting for application...")

            start = time.monotonic()
            while time.monotonic() - start < MAX_WAIT_SECONDS:
                elapsed = int(time.monotonic() - start)

                if app_is_running(page):
                    print(f"SUCCESS: App is running after {elapsed} seconds.")
                    return

                text = inspect_page(page)
                if SLEEP_TEXT.lower() in text.lower():
                    print("Sleeping page still visible.")

                print(f"Waiting... {elapsed}/{MAX_WAIT_SECONDS} seconds")
                page.wait_for_timeout(CHECK_INTERVAL * 1000)

            raise TimeoutError("Streamlit app did not wake within the time limit.")

        except Exception as error:
            print(f"FAILED: {type(error).__name__}: {error}")
            save_diagnostics(page)
            raise

        finally:
            browser.close()


if __name__ == "__main__":
    main()
