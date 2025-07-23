# filename: tibia_embed_scraper.py

import os
import asyncio
from urllib.parse import urljoin
import requests
from playwright.async_api import async_playwright

# --- CONFIGURATION ---
BASE_URL = "https://tibiavip.app/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
# These are decimal representations of hex colors
COLOR_BOSS = 16435221  # Gold (#facc15)
COLOR_CREATURE = 3899902  # Blue (#3b82f6)
COLOR_RASHID = 1579035   # Dark Gray (#18181b)

async def get_creature_details(page, creature_url):
    """Navigates to a creature's detail page to get HP and EXP."""
    print(f"  -> Navigating to {creature_url} for details...")
    try:
        await page.goto(creature_url, wait_until="domcontentloaded")
        # Use locators that find the label and get the next element
        hp = await page.locator('dt:has-text("Hitpoints") + dd').text_content()
        exp = await page.locator('dt:has-text("Experience") + dd').text_content()
        return hp.strip(), exp.strip()
    except Exception as e:
        print(f"  -> Could not retrieve details for {creature_url}. Error: {e}")
        return "?", "?"

async def scrape_tibia_data():
    """Scrapes all necessary data from TibiaVIP for the embeds."""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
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
        
        await browser.close()
        
        # Package all data neatly into a dictionary
        data = {
            "boss": {"name": boss_name, "hp": boss_hp, "exp": boss_exp, "thumb_url": boss_thumb_url},
            "creature": {"name": creature_name, "hp": creature_hp, "exp": creature_exp, "thumb_url": creature_thumb_url},
            "rashid": {"location": rashid_location, "map_url": rashid_map_url, "map_image_url": rashid_map_image_url}
        }
        return data

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    
    # Create the three separate embed objects
    embeds = [
        {
            "color": COLOR_BOSS,
            "author": {"name": f"🟡 Boosted Boss: {data['boss']['name']}"},
            "thumbnail": {"url": data['boss']['thumb_url']},
            "fields": [
                {"name": "HP", "value": data['boss']['hp'], "inline": True},
                {"name": "EXP", "value": data['boss']['exp'], "inline": True}
            ]
        },
        {
            "color": COLOR_CREATURE,
            "author": {"name": f"🔵 Boosted Creature: {data['creature']['name']}"},
            "thumbnail": {"url": data['creature']['thumb_url']},
            "fields": [
                {"name": "HP", "value": data['creature']['hp'], "inline": True},
                {"name": "EXP", "value": data['creature']['exp'], "inline": True}
            ]
        },
        {
            "color": COLOR_RASHID,
            "author": {"name": "🧭 Rashid Tracker"},
            "description": f"**Rashid's Location:** {data['rashid']['location']} ([Map Link]({data['rashid']['map_url']}))",
            "image": {"url": data['rashid']['map_image_url']},
            "footer": {"text": "Visit Rashid before the day ends!"}
        }
    ]

    # The payload for the webhook now contains the 'embeds' list
    payload = {
        "embeds": embeds
    }

    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=payload)
        response.raise_for_status()
        print("Successfully posted embed message to Discord!")
    except requests.exceptions.RequestException as e:
        print(f"Error: Could not post to Discord webhook. Reason: {e}")

async def main():
    """Main function to run the scraper and post the results."""
    if not DISCORD_WEBHOOK_URL:
        print("Error: The DISCORD_WEBHOOK_URL environment variable is not set.")
        return

    print("Starting the advanced Tibia scraper...")
    try:
        scraped_data = await scrape_tibia_data()
        print(f"Scraped Data: {scraped_data}")
        post_to_discord(scraped_data)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    asyncio.run(main())
