
import time

from playwright.async_api import async_playwright, Browser, Page, BrowserContext 
import asyncio
from bs4 import BeautifulSoup
import json
from typing import Optional

from tableParse import *
from credentials import WD_USER, WD_PW, SESSION_NAME


async def end(browser: Browser, context: BrowserContext) -> None:
    # input("press enter to close")
    await context.storage_state(path="state.json")
    
    with open("state.json", "r") as f:
        final_state = json.load(f)
    with open("state.json", "w") as f:
        json.dump(final_state, f, indent=4)
    await browser.close()


async def check_workday(do_head: bool) -> list[str]:
    """Main function to check workday grades and return notification"""
    async with async_playwright() as playwright:        
        browser = await get_browser(do_head, playwright)
        page, context = await load_cookies(browser)

        await initialize_workday(page, context, browser)
        
        await load_grade_page(page)
        all_rows = await scrape_table(page)

        with open("gradeData.json", "r") as f:
            old_grade_data = json.load(f)

        nf_msg = save_grade_data(old_grade_data, all_rows)
        await end(browser, context)

        return nf_msg


async def loginTo(page: Page, context: BrowserContext) -> None:
    """Login to Workday with better selector handling"""
    print("commencingLogin")
    
    # Try multiple selectors for username field
    username_selectors = [
        "input[type=text]",
        "input[name='username']",
        "input[name='user']",
        "input[placeholder*='user' i]",
        "input[id*='username' i]"
    ]
    
    username_filled = False
    for selector in username_selectors:
        try:
            locator = page.locator(selector).first
            if await locator.is_visible(timeout=3000):
                await locator.fill(WD_USER)
                print(f"Filled username using selector: {selector}")
                username_filled = True
                break
        except:
            continue
    
    if not username_filled:
        raise TimeoutError(f"Could not find username input field. Tried selectors: {username_selectors}")
    
    # Try multiple selectors for password field
    password_selectors = [
        "input[type=password]",
        "input[name='password']",
        "input[name='pwd']",
        "input[placeholder*='password' i]",
        "input[id*='password' i]"
    ]
    
    password_filled = False
    for selector in password_selectors:
        try:
            locator = page.locator(selector).first
            if await locator.is_visible(timeout=3000):
                await locator.fill(WD_PW)
                print(f"Filled password using selector: {selector}")
                password_filled = True
                break
        except:
            continue
    
    if not password_filled:
        raise TimeoutError(f"Could not find password input field. Tried selectors: {password_selectors}")
    
    # Click login button
    login_button = page.get_by_role("button", name="Login").or_(page.locator("button:has-text('Login')"))
    await login_button.click()
    print("Clicked login button")

    await page.wait_for_url("**/home.htmld", timeout=60_000)

    await context.storage_state(path="state.json")
    print(f"successfully logged into CWL account {WD_USER}")
    

async def clear_cookies(context: BrowserContext) -> None:
    """Function to easily clear cookies for testing Logins; Not currently being used"""
    cookies = await context.cookies()

    workday_cookies = [
        c for c in cookies
        if c.get("domain") and "myworkday.com" in str(c.get("domain", ""))
    ]

    await context.clear_cookies() 
    remaining_cookies = [
        c for c in cookies
        if c not in workday_cookies
    ]
    if remaining_cookies:
        await context.add_cookies(remaining_cookies)  # type: ignore



async def get_browser(do_head: bool, playwright) -> Browser:
    """Launches the browser"""
    browser = await playwright.chromium.launch(
        headless=do_head,
        channel="chrome"
    )
    return browser


async def load_cookies(browser: Browser) -> tuple[Page, BrowserContext]:
    """Loads the cookies and creates page context"""
    with open("state.json", "r") as f:
        old_state = json.load(f)
    if old_state:
        context = await browser.new_context(storage_state="state.json")
    else:
        context = await browser.new_context()
    page = await context.new_page()
    return page, context


async def initialize_workday(page: Page, context: BrowserContext, browser: Browser) -> None:
    """Initializes workday and logs in if necessary"""
    await page.goto("https://myworkday.ubc.ca")
    await page.wait_for_load_state("domcontentloaded")

    pw_locator = page.locator("input[type=password]")
    stu_btn_locator = page.get_by_role("button", name="Student")
    text_locator = page.get_by_text("There was an error loading this page, but you can still use the menu and search bar to find what you need.")

    pw_task = asyncio.create_task(
        pw_locator.wait_for(state="visible")
    )
    stu_task = asyncio.create_task(
        stu_btn_locator.wait_for(state="visible")
    )
    text_task = asyncio.create_task(
        text_locator.wait_for(state="visible")
    )

    done, pending = await asyncio.wait(
        {pw_task, stu_task, text_task},
        return_when=asyncio.FIRST_COMPLETED,
        timeout=8_000
    )

    for task in pending:
        task.cancel()
    
    if pw_task in done:
        needs_login = True
    elif stu_task in done:
        needs_login = False
        print("'Student' button detected - already logged in")
        time.sleep(0.2)
    elif text_task in done:
        return None
    else:
        # Timeout - debug what's on the page
        print("WARNING: Could not detect login state or student button")
        print(f"Current URL: {page.url}")
        try:
            page_title = await page.title()
            print(f"Page title: {page_title}")
        except:
            pass
        
        # Try to find any input fields for debugging
        input_fields = await page.query_selector_all("input")
        print(f"Found {len(input_fields)} input fields on page")
        
        # Check if we're still on login page by looking for common login elements
        username_input = page.locator("input[name='username'], input[name='user'], input[placeholder*='user' i]").first
        if await username_input.is_visible():
            print("Found username-like input field")
            needs_login = True
        else:
            print("Could not determine if login is needed - assuming already logged in")
            needs_login = False

    if needs_login:
        print("Attempting login...")
        await loginTo(page, context)


async def load_grade_page(page: Page) -> None:
    """Loads the grade page (assumes workday has been initialized)"""
    # Navigate to academics page
    stu_btn_locator = page.get_by_role("button", name="Student")
    await stu_btn_locator.wait_for(state="visible")
    await stu_btn_locator.hover()

    academics_button = page.locator("text=Academics")
    await academics_button.wait_for(state="visible")
    await academics_button.click()
    print("clicked academics")

    # Open grades page
    await page.get_by_role("link", name="View My Grades").click()
    print("clicked 'View my Grades'")

    popup = page.locator(".wd-popup")
    await popup.wait_for(state="attached")
    textbox = popup.get_by_role("textbox").nth(1)
    await textbox.wait_for(state="visible")
    await textbox.click()

    option = page.get_by_role("option", name=SESSION_NAME)
    await option.wait_for(state="visible")
    await option.click()

    ok_button = page.get_by_role("button", name="OK")
    await ok_button.wait_for(state="visible")
    await page.wait_for_timeout(300)
    await ok_button.click()
    print(f"selected session {SESSION_NAME}")


async def scrape_table(page: Page) -> list[list[str]]:
    """Scrapes the grade table"""
    table = page.get_by_role("table")
    await table.first.wait_for(state="visible")
    headers = table.locator("thead tr th")
    header_count = await headers.count()

    print(f"grade table detected")
    col_names = []
    for i in range(header_count):
        text = await headers.nth(i).inner_text()
        col_names.append(text.strip())

    rows = table.locator("tbody tr")
    row_count = await rows.count()

    all_rows = []
    for i in range(row_count):
        full_row = rows.nth(i).locator("td")
        row_col_count = await full_row.count()
        temp_row = []
        for j in range(row_col_count):
            temp_row.append(await full_row.nth(j).inner_text())
        all_rows.append(temp_row)
    
    return all_rows


def save_gd_to_file(all_rows: list[list[str]], old_grade_data: list[list[str]]) -> None:
    """Saves the grade data to json files"""
    with open("pastOldGradeData.json", "w") as f:
        json.dump(old_grade_data, f, indent=4)
    with open("gradeData.json", "w") as f:
        json.dump(all_rows, f, indent=4)


def save_grade_data(old_grade_data: list[list[str]], all_rows: list[list[str]]) -> list[str]:
    """Saves the new grade data and returns the notification message"""
    parsed_grade_data = parseGradeTable(all_rows, old_grade_data)
    graded_count = parsed_grade_data.get('gradedCount', 0)
    graded_courses = parsed_grade_data.get("gradedCourses", [])
    print(f"{graded_count} courses already graded:")
    [print(f" - {i}") for i in graded_courses]
    
    nf_msg: list[str] = []        
    if old_grade_data:
        if old_grade_data != all_rows:
            save_gd_to_file(all_rows, old_grade_data)
            
            print(f"Changes Detected!")
            changed_courses = parsed_grade_data.get("changedCourses", [])
            changed_count = parsed_grade_data.get('changedCount', 0)
            new_grades = parsed_grade_data.get('newGrades', [])
            print(f"{changed_count} NEW course graded:")
            [print(f" - {i}") for i in changed_courses]

            # Format with newlines for better readability
            if len(changed_courses) == 1 and new_grades:
                nf_msg = [f"Grade Updated On Workday!", f"{changed_courses[0]} - {new_grades[0]}!"]
            elif changed_courses and new_grades:
                course_list = '\n'.join([f"• {course}: {grade}" for course, grade in zip(changed_courses, new_grades)])
                nf_msg = [f"Grade Updated On Workday!", f"{changed_count} course(s) updated:\n\n{course_list}"]
        else:
            print("\nno changes :(")
    else:
        save_gd_to_file(all_rows, old_grade_data)
        print("Data has now been saved; Now the next time the script is run, it can check the new data against the previous data for changes")
        
        # Notify if there's new data when there was none before
        graded_count = parsed_grade_data.get("gradedCount", 0)
        if all_rows and graded_count > 0:
            graded_courses = parsed_grade_data.get("gradedCourses", [])
            new_grades = parsed_grade_data.get("newGrades", [])
            if graded_courses and new_grades:
                graded_courses_with_grades = '\n'.join([f"• {course}: {grade.strip()}" for course, grade in zip(graded_courses, new_grades)])
                nf_msg = [f"Grade Data Now Available On Workday!", f"{graded_count} course(s) graded:\n\n{graded_courses_with_grades}"]

    return nf_msg

