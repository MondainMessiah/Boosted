# filename: tibia_daily_scraper.py

import os
import requests
import json
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
BOSS_LIBRARY_URL = "https://www.tibia.com/library/?subtopic=boostablebosses"
CREATURE_LIBRARY_URL = "https://www.tibia.com/library/?subtopic=creatures"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902

def scrape_tibia_data():
    """Scrapes boosted boss and creature from their official library pages."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        
        # --- Part 1: Scrape Boosted Boss ---
        print(f"Navigating to {BOSS_LIBRARY_URL}...")
        page.goto(BOSS_LIBRARY_URL, wait_until="networkidle")
        
        # Corrected selector: Find the table cell with the light green background color.
        # NOTE: This is still fragile and may change on the website.
        boosted_boss_cell = page.locator("td[style*='background-color: #d5f5d5']")
        
        # The name is the text content of this cell.
        boss_name = boosted_boss_cell.inner_text()
        boss_thumb_url = boosted_boss_cell.locator("img").get_attribute('src')
        
        print(f" -> Found Boosted Boss: {boss_name}")

        # --- Part 2: Scrape Boosted Creature ---
        print(f"Navigating to {CREATURE_LIBRARY_URL}...")
        page.goto(CREATURE_LIBRARY_URL, wait_until="networkidle")

        # A more reliable selector: Find the div that contains the text "Boosted Creature".
        boosted_creature_div = page.locator("div.Text:has-text('Boosted Creature')")
        creature_name = boosted_creature_div.locator("a").inner_text()
        creature_thumb_url = boosted_creature_div.locator("img").get_attribute('src')
        
        print(f" -> Found Boosted Creature: {creature_name}")

        browser.close()
        
        # NOTE: HP/EXP are not available on these pages.
        return {
            "boss": {"name": boss_name, "hp": "?", "exp": "?", "thumb_url": boss_thumb_url},
            "creature": {"name": creature_name, "hp": "?", "exp": "?", "thumb_url": creature_thumb_url}
        }

def post_to_discord(data):
    """Formats the data into embeds and posts it using the Requests library."""
    if not DISCORD_WEBHOOK_URL:
        print("Error: DISCORD_WEBHOOK_URL not set.")
        return

    payload = {
        "embeds": [
            {"color": COLOR_BOSS, "author": {"name": f"🟡 Boosted Boss: {data['boss']['name']}"}, "thumbnail": {"url": data['boss']['thumb_url']}, "fields": [{"name": "HP", "value": data['boss']['hp'], "inline": True}, {"name": "EXP", "value": data['boss']['exp'], "inline": True}]},
            {"color": COLOR_CREATURE, "author": {"name": f"🔵 Boosted Creature: {data['creature']['name']}"}, "thumbnail": {"url": data['creature']['thumb_url']}, "fields": [{"name": "HP", "value": data['creature']['hp'], "inline": True}, {"name": "EXP", "value": data['creature']['exp'], "inline": True}]}
        ]
    }
    
    headers = {"Content-Type": "application/json"}

    try:
        response = requests.post(DISCORD_WEBHOOK_URL, data=json.dumps(payload), headers=headers)
        if 200 <= response.status_code < 300:
            print(f"Post successful! Discord responded with status code: {response.status_code}")
        else:
            print(f"Post failed! Discord responded with status code: {response.status_code}")
            print(f"Response body: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    scraped_data = scrape_tibia_data()
    print(f"Scraped Data: {scraped_data}")
    post_to_discord(scraped_data)
