import json
import os
import re
import sys
from pathlib import Path

import fitz
from playwright.sync_api import Page, expect, sync_playwright

BASE_URL, VENDOR_LOG, WORK_DIR = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
CHANNEL = os.getenv("E2E_BROWSER_CHANNEL") or None
FAKE_MIC = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]


def vendor_calls(vendor: str) -> list[dict]:
    lines = VENDOR_LOG.read_text(encoding="utf-8").splitlines() if VENDOR_LOG.exists() else []
    return [entry for entry in map(json.loads, lines) if entry["vendor"] == vendor]


def choose_language(page: Page, code: str) -> None:
    page.locator("#language-picker").click()
    page.locator(f'[role="option"][lang="{code}"]').click()


def check(label: str) -> None:
    print(f"PASS {label}", flush=True)


def voice_turn(page: Page) -> None:
    page.locator("aside").get_by_role("button", name="Talk to Saathi").click()
    page.get_by_role("button", name="Start talking to Saathi").click()
    expect(page.get_by_text(re.compile(r"0:0\d / 0:28")).last).to_be_visible(timeout=5000)
    page.wait_for_timeout(2000)
    page.get_by_role("button", name="Stop recording").click()
    expect(page.get_by_text(re.compile(r"Sending in \d")).last).to_be_visible(timeout=15000)
    check("transcript appears with a correctable auto-send countdown")
    expect(page.get_by_text("Here are two sample hospitals in Rajkot").last).to_be_visible(timeout=20000)
    expect(page.locator("a[href^='tel:']").first).to_be_visible()
    check("spoken question -> tool call -> hospitals card with tap-to-call")
    page.wait_for_timeout(1500)
    stt = vendor_calls("sarvam-stt")
    assert len(stt) == 1, f"expected exactly one speech-to-text call, got {len(stt)}"
    assert stt[0]["wav"] == {"rate": 16000, "channels": 1, "width": 2}, stt[0]["wav"]
    assert stt[0]["mode"] == "codemix" and stt[0]["keyterms"] > 0
    check("one speech-to-text call with 16 kHz mono WAV, codemix and key terms")
    llm = vendor_calls("anthropic")
    assert [call["tool_result"] for call in llm[:2]] == [False, True], llm
    assert all(call["strict"] for call in llm) and "search_hospitals" in llm[0]["tools"]
    check("Claude tool loop: strict tools, result sent back, final answer")
    assert vendor_calls("sarvam-tts"), "reply was not sent to text-to-speech"
    check("reply read aloud through server text-to-speech")


def emergency(page: Page) -> None:
    page.get_by_role("textbox").first.fill("My father has severe chest pain right now")
    page.get_by_role("button", name="Send message").click()
    expect(page.locator("a[href='tel:108']").first).to_be_visible(timeout=15000)
    check("emergency card with tap-to-call 108")


def documents(page: Page) -> None:
    pdf = fitz.open()
    pdf.new_page().insert_text((72, 72), "Discharge summary: Demo Patient. Paracetamol 500 mg twice daily.")
    path = WORK_DIR / "discharge.pdf"
    path.write_bytes(pdf.tobytes())
    page.locator("aside").get_by_role("button", name="My documents").click()
    page.locator("input[type=file]").set_input_files(str(path))
    expect(page.get_by_text("discharge.pdf").first).to_be_visible(timeout=10000)
    check("PDF upload is listed under My documents")


def hospitals(page: Page) -> None:
    page.locator("aside").get_by_role("button", name="Find hospitals").click()
    page.get_by_label("City").fill("Ahmedabad")
    page.get_by_label("Treatment (optional)").fill("ઘૂંટણ")
    page.get_by_label("Treatment (optional)").press("Enter")
    expect(page.locator("a[href^='tel:']").first).to_be_visible(timeout=10000)
    check("hospital search understands a Gujarati treatment word")


def localisation(page: Page) -> None:
    choose_language(page, "gu")
    expect(page.get_by_role("button", name="હોસ્પિટલ શોધો").first).to_be_visible()
    check("UI switches to Gujarati")


def every_language_on_a_phone(browser) -> None:
    phone = browser.new_context(viewport={"width": 360, "height": 740}).new_page()
    phone.goto(BASE_URL)
    phone.locator("#language-picker").click()
    codes = phone.locator('[role="option"]').evaluate_all("options => options.map(o => o.lang)")
    phone.keyboard.press("Escape")
    assert len(codes) >= 11, codes
    for code in codes:
        choose_language(phone, code)
        expect(phone.locator("html")).to_have_attribute("lang", code)
        overflow = phone.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 0, f"{code}: {overflow}px horizontal overflow at 360 px"
    check(f"all {len(codes)} languages switch the UI with no horizontal scroll at 360 px")


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=CHANNEL, args=FAKE_MIC)
        context = browser.new_context(permissions=["microphone"], viewport={"width": 1280, "height": 900})
        page = context.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        response = page.goto(BASE_URL)
        assert "content-security-policy" in response.all_headers(), "CSP header missing"
        check("security headers on the page")
        for flow in (voice_turn, emergency, documents, hospitals, localisation):
            flow(page)
        cookie = next(c for c in context.cookies() if c["name"] == "saathi_session")
        assert cookie["httpOnly"] and cookie["sameSite"] == "Lax"
        check("httpOnly SameSite=Lax session cookie")
        every_language_on_a_phone(browser)
        browser.close()
    assert not errors, errors
    print("\nAll end-to-end checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
