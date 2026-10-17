"""
Targeted validation script for V6 final data consistency and downloads UX correction.
Captures:
- desktop-02-songs.png (1536x730)
- desktop-04-downloads.png (1536x730)
- desktop-05-settings.png (1536x730)
- desktop-04-downloads-1366.png (1366x768 check)
"""
import asyncio
import sys
from pathlib import Path
from playwright.async_api import async_playwright

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

BASE_URL = "http://127.0.0.1:8765"
OUT_DIR = Path(r"C:\Users\Praveen\Downloads\Python Scripts\tamil-mp3-downloader\docs\ui-ux\v6-final-polish")
OUT_DIR.mkdir(parents=True, exist_ok=True)

DESKTOP_1536 = {"width": 1536, "height": 730}
DESKTOP_1366 = {"width": 1366, "height": 768}


async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        print("\n=== VALIDATING AT 1536x730 ===")
        ctx = await browser.new_context(viewport=DESKTOP_1536, device_scale_factor=1)
        page = await ctx.new_page()

        # Load App
        await page.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(1.5)

        # 1. Songs page
        print("Navigating to Songs...")
        await page.locator("aside button:has-text('Songs')").click()
        await asyncio.sleep(2.0)
        await page.screenshot(path=str(OUT_DIR / "desktop-02-songs.png"))
        print("Saved desktop-02-songs.png")

        # 2. Downloads page (1536x730)
        print("Navigating to Downloads (1536x730)...")
        await page.locator("aside button:has-text('Downloads')").click()
        await asyncio.sleep(2.0)
        await page.screenshot(path=str(OUT_DIR / "desktop-04-downloads.png"))
        print("Saved desktop-04-downloads.png")

        # Check Action column position and Retry button visibility
        retry_btn = page.locator("button:has-text('Retry')").first
        if await retry_btn.count() > 0:
            box = await retry_btn.bounding_box()
            print(f"Retry button bounding box at 1536x730: {box}")
            if box and (box['x'] + box['width']) <= 1536:
                print(f"SUCCESS: Retry button (right edge: {box['x'] + box['width']}px) is completely inside the visible 1536px viewport!")
            else:
                print(f"WARNING: Retry button may be clipped! box={box}")

        # 3. Settings page
        print("Navigating to Settings...")
        await page.locator("aside button:has-text('Settings')").click()
        await asyncio.sleep(2.0)
        await page.screenshot(path=str(OUT_DIR / "desktop-05-settings.png"))
        print("Saved desktop-05-settings.png")

        await ctx.close()

        # 4. Downloads page at 1366x768
        print("\n=== VALIDATING DOWNLOADS AT 1366x768 ===")
        ctx_1366 = await browser.new_context(viewport=DESKTOP_1366, device_scale_factor=1)
        page_1366 = await ctx_1366.new_page()
        await page_1366.goto(BASE_URL, wait_until="networkidle")
        await asyncio.sleep(1.5)
        await page_1366.locator("aside button:has-text('Downloads')").click()
        await asyncio.sleep(2.0)
        await page_1366.screenshot(path=str(OUT_DIR / "desktop-04-downloads-1366.png"))
        print("Saved desktop-04-downloads-1366.png")

        retry_btn_1366 = page_1366.locator("button:has-text('Retry')").first
        if await retry_btn_1366.count() > 0:
            box_1366 = await retry_btn_1366.bounding_box()
            print(f"Retry button bounding box at 1366x768: {box_1366}")
            if box_1366 and (box_1366['x'] + box_1366['width']) <= 1366:
                print(f"SUCCESS: Retry button (right edge: {box_1366['x'] + box_1366['width']}px) is completely inside the visible 1366px viewport!")
            else:
                print(f"WARNING: Retry button may be clipped at 1366! box={box_1366}")

        await ctx_1366.close()
        await browser.close()

    print("\nTargeted capture complete.")

if __name__ == "__main__":
    asyncio.run(run())
