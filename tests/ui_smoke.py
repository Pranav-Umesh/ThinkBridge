"""Optional browser smoke. Run against a fresh local server with Playwright + Chromium."""
import os, uuid
from playwright.sync_api import sync_playwright
URL=os.environ.get("THINKBRIDGE_TEST_URL","http://127.0.0.1:8765")
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),args=["--no-sandbox"])
    coach=browser.new_context().new_page()
    learner=browser.new_context().new_page()
    errors=[]
    for page in (coach,learner):
        page.on("pageerror", lambda error: errors.append(str(error)))
    suffix=uuid.uuid4().hex[:8]
    def signup(page,role):
        page.goto(URL)
        page.get_by_role("button",name="Create account",exact=True).click()
        if role=="learner": page.get_by_role("button",name="Learner Practise thinking").click()
        page.get_by_label("Name",exact=True).fill(role.title()+" Demo")
        page.get_by_label("Email",exact=True).fill(f"{role}-{suffix}@example.test")
        page.get_by_label("Password",exact=True).fill("test-only123!")
        page.get_by_role("button",name="Create account",exact=True).last.click()
    signup(coach,"coach")
    coach.get_by_label("Thinking objective").select_option("evidence")
    coach.get_by_role("button",name="Create plan",exact=True).click()
    code=coach.locator(".invite code").inner_text()
    assert code
    signup(learner,"learner")
    learner.get_by_label("One-time invitation code").fill(code)
    learner.get_by_role("button",name="Join plan",exact=True).click()
    learner.get_by_role("heading",name="Baseline assessment").wait_for()
    for box in learner.locator("textarea").all(): box.fill("Initial idea only.")
    learner.get_by_role("button",name="Submit baseline").click()
    for n in range(1,4):
        learner.get_by_text(f"STEP 2 · REFLECTION {n} OF 3",exact=True).wait_for()
        learner.get_by_label("Your reflection").fill("I would gather information about outcomes and compare the options before making a choice.")
        learner.get_by_role("button",name="Save and continue").click()
    learner.get_by_role("heading",name="Follow-up assessment").wait_for()
    for box in learner.locator("textarea").all(): box.fill("SYNTHETIC PRIVATE ANSWER for browser test only.")
    learner.get_by_role("button",name="Submit follow-up").click()
    learner.get_by_role("heading",name="Your practice is complete.").wait_for()
    learner.once("dialog",lambda dialog:dialog.accept())
    with learner.expect_download() as downloaded:
        learner.get_by_role("button",name="Download blinded packet").click()
    packet=downloaded.value.path().read_text()
    assert "ASSESSMENT A" in packet and "ASSESSMENT B" in packet
    assert "RUBRIC ANCHORS" in packet and "SYNTHETIC PRIVATE ANSWER" in packet
    assert "baseline" not in packet.lower() and "follow-up" not in packet.lower()
    with learner.expect_download() as key:
        learner.get_by_role("button",name="Save private order key").click()
    key_text=key.value.path().read_text()
    assert "baseline" in key_text and "post" in key_text
    coach.get_by_role("button",name="Refresh").click()
    coach.get_by_text("Complete",exact=True).first.wait_for()
    assert "SYNTHETIC PRIVATE ANSWER" not in coach.locator("body").inner_text()
    assert coach.get_by_text("Within objective",exact=True).count()==3
    assert coach.locator(".metrics strong").all_inner_texts()==["0/5","5/5","+5"]
    learner.set_viewport_size({"width":390,"height":844})
    assert learner.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    learner.get_by_role("button",name="Sign out").click()
    learner.get_by_role("heading",name="Welcome back").wait_for()
    learner.get_by_label("Email").fill(f"learner-{suffix}@example.test")
    learner.get_by_label("Password").fill("test-only123!")
    learner.get_by_role("button",name="Sign in",exact=True).last.click()
    learner.get_by_role("heading",name="Your practice is complete.").wait_for()
    assert not errors, errors
    print("PASS: browser registration, separate sessions, invite, baseline, 3 reflections, follow-up, coach aggregate privacy, intent audit, synthetic metrics, blinded export and separate key, mobile overflow, sign-out/sign-in, persisted progress; no page errors.")
    browser.close()
