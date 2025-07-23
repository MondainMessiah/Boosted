# filename: tibia_embed_scraper.py

import os
import asyncio
import json
from urllib.parse import urljoin
from playwright.async_api import async_playwright

# --- CONFIGURATION ---
BASE_URL = "https://tibiavip.app/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902
COLOR_RASHID = 1579035

async def get_creature_details(page, creature_url):
    print(f"  -> Navigating to {creature_url} for details...")
    try:
        await page.goto(creature_url, wait_until="domcontentloaded")
        hp = await page.locator('dt:has-text("Hitpoints") + dd').text_content()
        exp = await page.locator('dt:has-text("Experience") + dd').text_content()
        return hp.strip(), exp.strip()
    except Exception as e:
        print(f"  -> Could not retrieve details for {creature_url}. Error: {e}")
        return "?", "?"

async def scrape_tibia_data(browser):
    page = await browser.new_page()
    print(f"Navigating to {BASE_URL}...")
    await page.goto(BASE_URL, wait_until="networkidle")

    # --- Scrape Boss Info ---
    boss_card = page.locator('div:has(p:has-text("Boosted Boss")) + div a')
    boss_name = await boss_card.locator('p.font-bold').text_content()
    boss_thumb_url = urljoin(BASE_URL, await boss_card.locator('img').get_attribute('src'))
    boss_page_url = urljoin(BASE_URL, await boss_card.get_attribute('href'))
    boss_hp, boss_exp = await get_creature_details(page, boss_page_url)

    # --- Scrape Creature Info ---
    creature_card = page.locator('div:has(p:has-text("Boosted Creature")) + div a')
    creature_name = await creature_card.locator('p.font-bold').text_content()
    creature_thumb_url = urljoin(BASE_URL, await creature_card.locator('img').get_attribute('src'))
    creature_page_url = urljoin(BASE_URL, await creature_card.get_attribute('href'))
    creature_hp, creature_exp = await get_creature_details(page, creature_page_url)

    # --- Scrape Rashid Info ---
    rashid_section = page.locator('div:has(h2:has-text("Rashid"))')
    rashid_p_tag = rashid_section.locator('p')
    rashid_location = (await rashid_p_tag.text_content()).split(' in ')[-1].strip('.')
    rashid_map_url = urljoin(BASE_URL, await rashid_p_tag.locator('a').get_attribute('href'))
    rashid_map_image_url = urljoin(BASE_URL, await rashid_section.locator('img').get_attribute('src'))
    
    await page.close()
    
    return {
        "boss": {"name": boss_name, "hp": boss_hp, "exp": boss_exp, "thumb_url": boss_thumb_url},
        "creature": {"name": creature_name, "hp": creature_hp, "exp": creature_exp, "thumb_url": creature_thumb_url},
        "rashid": {"location": rashid_location, "map_url": rashid_map_url, "map_image_url": rashid_map_image_url}
    }

async def post_to_discord(request_context, data):
    """Formats the data into embeds and posts it using Playwright's request context."""
    payload = {
        "embeds": [
            {"color": COLOR_BOSS, "author": {"name": f"🟡 Boosted Boss: {data['boss']['name']}"}, "thumbnail": {"url": data['boss']['thumb_url']}, "fields": [{"name": "HP", "value": data['boss']['hp'], "inline": True}, {"name": "EXP", "value": data['boss']['exp'], "inline": True}]},
            {"color": COLOR_CREATURE, "author": {"name": f"🔵 Boosted Creature: {data['creature']['name']}"}, "thumbnail": {"url": data['creature']['thumb_url']}, "fields": [{"name": "HP", "value": data['creature']['hp'], "inline": True}, {"name": "EXP", "value": data['creature']['exp'], "inline": True}]},
            {"color": COLOR_RASHID, "author": {"name": "🧭 Rashid Tracker"}, "description": f"**Rashid's Location:** {data['rashid']['location']} ([Map Link]({data['rashid']['map_url']}))", "image": {"url": data['rashid']['map_image_url']}, "footer": {"text": "Visit Rashid before the day ends!"}}
        ]
    }
    
    # Manually set the headers and convert the payload to a JSON string
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        # Send the raw JSON string as data
        response = await request_context.post(DISCORD_WEBHOOK_URL, headers=headers, data=json.dumps(payload))
        if response.ok:
            print(f"Post successful! Discord responded with status code: {response.status}")
        else:
            print(f"Post failed! Discord responded with status code: {response.status}")
            print(f"Response body: {await response.text()}")
            
    except Exception as e:
        print(f"An error occurred during the post request: {e}")

async def main():
    if not DISCORD_WEBHOOK_URL:
        print("Error: The DISCORD_WEBHOOK_URL environment variable is not set.")
        return

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        scraped_data = await scrape_tibia_data(browser)
        await browser.close()
        
        print(f"Scraped Data: {scraped_data}")
        
        # Create a separate request context for the API call
        request_context = await p.request.new_context()
        await post_to_discord(request_context, scraped_data)
        await request_context.dispose()

if __name__ == "__main__":
    asyncio.run(main())
