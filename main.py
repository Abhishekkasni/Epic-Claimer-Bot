import asyncio
from playwright.async_api import async_playwright

# === CONFIG ===
USER_DATA_DIR = r"C:\Users\Abhis\AppData\Local\BraveSoftware\Brave-Browser\User Data"
BRAVE_PATH = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
PROFILE_NAME = "Default" 
# ==============

async def claim_free_games():
    async with async_playwright() as p:
        print(f"🚀 Launching Brave Profile: {PROFILE_NAME}...")
        browser = await p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            executable_path=BRAVE_PATH,
            headless=False,
            args=[f"--profile-directory={PROFILE_NAME}", "--disable-blink-features=AutomationControlled"]
        )
        
        page = browser.pages[0]
        
        try:
            print("🌐 Loading Epic Store...")
            await page.goto("https://store.epicgames.com/en-US/free-games", wait_until="domcontentloaded")
            
            # Allow time for the dynamic grid to load
            print("⏳ Waiting for cards to render...")
            await asyncio.sleep(10)

            links_to_claim = []
            
            # 1. Target every offer card on the page
            cards = await page.locator("div[data-testid='offer-card-layout']").all()
            print(f"👀 Scanning {len(cards)} cards on the page...")

            for card in cards:
                card_text = await card.inner_text()
                u_text = card_text.upper()
                
                # THE LOGIC:
                # - Must have 'FREE' (The price)
                # - Must have 'FREE NOW' or 'MYSTERY' (The current status)
                # - Must NOT have 'FREE TO PLAY' (The permanent category)
                if ("FREE" in u_text) and ("FREE NOW" in u_text or "MYSTERY" in u_text) and ("FREE TO PLAY" not in u_text):
                    link_el = card.locator("a").first
                    href = await link_el.get_attribute("href")
                    if href:
                        full_url = f"https://store.epicgames.com{href}"
                        if full_url not in links_to_claim:
                            links_to_claim.append(full_url)

            if not links_to_claim:
                print("❌ Still found 0 games. Let's try one last 'Broad' search...")
                # Fallback: Just find the first link that says "Free Now" anywhere
                fallback_links = await page.locator("a:has-text('Free Now')").all()
                for link in fallback_links:
                    href = await link.get_attribute("href")
                    if href and "/p/" in href:
                        links_to_claim.append(f"https://store.epicgames.com{href}")

            if not links_to_claim:
                print("🚨 Critical Failure: Bot cannot see the games. Is a Captcha blocking the view?")
                await page.screenshot(path="failed_view.png")
                return

            print(f"🎯 Found {len(links_to_claim)} special game(s).")

            for url in links_to_claim:
                print(f"🔗 Opening: {url}")
                await page.goto(url, wait_until="domcontentloaded")
                await asyncio.sleep(5)

                # Age Gate
                if await page.get_by_role("button", name="Continue").is_visible():
                    await page.get_by_role("button", name="Continue").click()
                    await asyncio.sleep(2)

                # Click GET
                buy_btn = page.locator("button:has-text('Get'), button:has-text('GET')").first
                if await buy_btn.is_visible():
                    btn_text = (await buy_btn.inner_text()).upper()
                    
                    if "GET" in btn_text and "OWNED" not in btn_text:
                        print("🎁 Clicking GET...")
                        await buy_btn.click()
                        
                        # Search all frames for 'Place Order'
                        print("💳 Waiting for Order Summary...")
                        order_placed = False
                        for _ in range(30): # 30s timeout
                            for frame in page.frames:
                                try:
                                    place_order_btn = frame.get_by_role("button", name="Place Order")
                                    if await place_order_btn.is_visible():
                                        await place_order_btn.click()
                                        order_placed = True
                                        break
                                except: continue
                            if order_placed: break
                            await asyncio.sleep(1)
                        
                        if order_placed:
                            print("✅ Order placed! Waiting for confirmation...")
                            await asyncio.sleep(5)
                        else:
                            print("❌ Timeout: Place Order button not found.")
                    else:
                        print(f"⏭️ Skipping ({btn_text}): Game already in library.")

        finally:
            print("🔒 Closing browser...")
            await browser.close()

if __name__ == "__main__":
    asyncio.run(claim_free_games())