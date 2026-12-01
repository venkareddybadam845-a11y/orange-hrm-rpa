"""Live automation of https://opensource-demo.orangehrmlive.com using Playwright (sync API).

Every step uses explicit waits (no time.sleep) and is wrapped in exception handling so the
dashboard always receives a clear success / failure status.
"""
import re

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PWTimeout
from playwright.sync_api import sync_playwright

import config
from automation import exporter
from automation.run_state import AutomationError, Run

ID_FIELD = 'div.oxd-input-group:has(label:text-is("Employee Id")) input'
ROW_JS = "cards => cards.map(c => Array.from(c.querySelectorAll('.oxd-table-cell')).map(x => x.innerText.trim()))"


def _shot(page, run: Run, name: str) -> None:
    path = config.SHOT_DIR / f"{run.id}_{name}.png"
    try:
        page.screenshot(path=str(path), full_page=False)
        run.screenshots.append(path.name)
    except PlaywrightError:
        run.log(f"Could not capture screenshot '{name}'", "WARNING")


def _wait_table(page) -> None:
    """Wait for the employee table spinner to disappear and rows (or the empty message) to render."""
    page.wait_for_load_state("networkidle")
    page.locator(".oxd-form-loader, .oxd-loading-spinner").first.wait_for(state="hidden")
    page.wait_for_selector(".oxd-table-body .oxd-table-card, .oxd-text--span:has-text('No Records Found')")


def execute(run: Run, creds: dict, emp: dict, headless: bool = True) -> None:
    emp_id = emp["employee_id"]
    if config.FORCE_HEADLESS and not headless:
        run.log("Headless mode enforced in server environment")
        headless = True
    launch_args = ["--no-sandbox", "--disable-dev-shm-usage"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=headless,
            executable_path=config.CHROME_PATH,
            args=launch_args,
        )
        context = browser.new_context(viewport={"width": 1366, "height": 800})
        page = context.new_page()
        page.set_default_timeout(config.TIMEOUT_MS)
        logged_in = False
        try:
            # 1. open ------------------------------------------------------
            with run.step("open", f"Opening {config.ORANGEHRM_URL}") as note:
                try:
                    page.goto(f"{config.ORANGEHRM_URL}/web/index.php/auth/login", wait_until="domcontentloaded")
                    page.wait_for_selector("input[name='username']")
                except PWTimeout as exc:
                    raise AutomationError("Login page did not load in time") from exc
                note("Login page loaded")

            # 2. login -----------------------------------------------------
            with run.step("login", f"Logging in as '{creds['username']}'") as note:
                page.fill("input[name='username']", creds["username"])
                page.fill("input[name='password']", creds["password"])
                page.click("button[type='submit']")
                try:
                    page.wait_for_url("**/dashboard/index", timeout=config.TIMEOUT_MS)
                except PWTimeout:
                    err = page.locator(".oxd-alert-content-text")
                    if err.count():
                        raise AutomationError(f"Login rejected: {err.first.inner_text()}")
                    raise AutomationError("Login did not reach the dashboard")
                logged_in = True
                note("Authenticated, dashboard reached")

            # 3. PIM -------------------------------------------------------
            with run.step("pim", "Opening the PIM module") as note:
                page.click("a.oxd-main-menu-item:has-text('PIM')")
                page.wait_for_url("**/pim/viewEmployeeList")
                _wait_table(page)
                note("PIM employee list opened")

            # 4. add employee ---------------------------------------------
            with run.step("add", f"Adding employee {emp['first_name']} {emp['last_name']} ({emp_id})") as note:
                page.click("button:has-text('Add')")
                page.wait_for_url("**/pim/addEmployee")
                page.wait_for_selector("input[name='firstName']")
                page.fill("input[name='firstName']", emp["first_name"])
                page.fill("input[name='lastName']", emp["last_name"])
                id_input = page.locator(ID_FIELD)
                id_input.wait_for()
                id_input.fill("")  # field is pre-filled with an auto id
                id_input.fill(emp_id)
                page.click("button[type='submit']")
                try:
                    page.wait_for_url("**/pim/viewPersonalDetails/**", timeout=config.TIMEOUT_MS)
                except PWTimeout:
                    msgs = page.locator(".oxd-input-field-error-message")
                    if msgs.count():
                        raise AutomationError("Form rejected: " + "; ".join(msgs.all_inner_texts()))
                    raise AutomationError("Save did not complete")
                _shot(page, run, "employee_saved")
                note("Employee saved")

            # 5. verify ----------------------------------------------------
            with run.step("verify", f"Searching for Employee Id {emp_id}") as note:
                page.goto(f"{config.ORANGEHRM_URL}/web/index.php/pim/viewEmployeeList", wait_until="domcontentloaded")
                _wait_table(page)
                search = page.locator(ID_FIELD)
                search.wait_for()
                search.fill(emp_id)
                page.click("button[type='submit']")
                _wait_table(page)
                cards = page.eval_on_selector_all(".oxd-table-body .oxd-table-card", ROW_JS)
                if not any(len(c) > 1 and c[1] == emp_id for c in cards):
                    raise AutomationError(f"Employee {emp_id} not found after creation")
                run.verified = True
                _shot(page, run, "employee_verified")
                note("Employee found in the list - creation verified")

            # 6. extract ---------------------------------------------------
            with run.step("extract", "Extracting employee list") as note:
                page.click("button:has-text('Reset')")
                _wait_table(page)
                rows = page.eval_on_selector_all(".oxd-table-body .oxd-table-card", ROW_JS)
                data = []
                for c in rows[: config.MAX_EXTRACT_ROWS]:
                    c = c + [""] * (8 - len(c))
                    data.append({
                        "emp_id": c[1], "first_name": c[2], "last_name": c[3], "job_title": c[4],
                        "status": c[5], "sub_unit": c[6], "supervisor": c[7],
                    })
                run.employees = data
                run.files = exporter.export(run.id, data)
                note(f"Extracted {len(data)} records, exported CSV + Excel")

            # 7. logout ----------------------------------------------------
            with run.step("logout", "Logging out") as note:
                page.click(".oxd-userdropdown-tab")
                page.click("a[role='menuitem']:has-text('Logout')")
                page.wait_for_url(re.compile(r".*/auth/login"))
                logged_in = False
                note("Logged out")

            run.finish(True)
        except AutomationError as exc:
            _shot(page, run, "failure")
            run.finish(False, str(exc))
        except PWTimeout as exc:
            _shot(page, run, "failure")
            run.finish(False, f"Timed out waiting for the page: {str(exc).splitlines()[0]}")
        except PlaywrightError as exc:
            run.finish(False, f"Browser error: {str(exc).splitlines()[0]}")
        finally:
            if logged_in:  # best-effort cleanup so the session is not left open
                try:
                    page.click(".oxd-userdropdown-tab")
                    page.click("a[role='menuitem']:has-text('Logout')")
                    run.log("Cleanup logout performed")
                except PlaywrightError:
                    pass
            context.close()
            browser.close()
