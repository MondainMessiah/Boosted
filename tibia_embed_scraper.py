# filename: tibia_daily_scraper.py

import os
import requests
import json
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
STATS_URL = "https://www.tibiastatistic.com/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
# A 1x1 transparent pixel to use as a placeholder when no image is found
PLACEHOLDER_IMAGE_URL = "https://i.imgur.com/2PjQ33L.png"

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902

def scrape_tibia_data():
    """Scrapes boosted boss and creature info from TibiaStatistic."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        
        print(f"Navigating to {STATS_URL}...")
        page.goto(STATS_URL, wait_until="networkidle")

        # --- Step 1: Handle Cookie Consent Banner ---
        try:
            # Look for common button texts and click if found
            cookie_button = page.locator("button:has-text('Accept all'), button:has-text('Accept')").first
            print(" -> Cookie consent banner found. Clicking accept...")
            cookie_button.click(timeout=5000)
            # Wait a moment for the banner to disappear
            page.wait_for_timeout(2000)
        except Exception:
            print(" -> No cookie consent banner found, or already accepted.")

        # --- Step 2: Scrape Boosted Boss Info ---
        # A more intelligent way to find the card: find the title, then find its parent card
        boss_title = page.locator("h5:has-text('Boosted Boss')")
        boss_card = boss_title.locator("xpath=./ancestor::div[contains(@class, 'card')]")

        boss_card.scroll_into_view_if_needed()
        boss_name = boss_card.locator("div.card-body").inner_text()
        try:
            boss_thumb_url = boss_card.locator("img").get_attribute('src', timeout=5000)
        except Exception:
            print(" -> Boss thumbnail not found. Using placeholder.")
            boss_thumb_url = PLACEHOLDER_IMAGE_URL
        
        print(f" -> Found Boosted Boss: {boss_name.strip()}")

        # --- Step 3: Scrape Boosted Creature Info ---
        creature_title = page.locator("h5:has-text('Boosted Creature')")
        creature_card = creature_title.locator("xpath=./ancestor::div[contains(@class, 'card')]")

        creature_card.scroll_into_view_if_needed()
        creature_name = creature_card.locator("div.card-body").inner_text()
        try:
            creature_thumb_url = creature_card.locator("img").get_attribute('src', timeout=5000)
        except Exception:
            print(" -> Creature thumbnail not found. Using placeholder.")
            creature_thumb_url = PLACEHOLDER_IMAGE_URL
        
        print(f" -> Found Boosted Creature: {creature_name.strip()}")
        
        browser.close()
        
        return {
            "boss": {"name": boss_name.strip(), "thumb_url": boss_thumb_url},
            "creature": {"name": creature_name.strip(), "thumb_url": creature_thumb_url}
        }

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    if not DISCORD_WEBHOOK_URL:
        print("Error: DISCORD_WEBHOOK_URL not set.")
        return

    payload = {
        "embeds": [
            {
                "color": COLOR_BOSS,
                "author": {"name": f"🟡 Boosted Boss: {data['boss']['name']}"},
                "thumbnail": {"url": data['boss']['thumb_url']}
            },
            {
                "color": COLOR_CREATURE,
                "author": {"name": f"🔵 Boosted Creature: {data['creature']['name']}"},
                "thumbnail": {"url": data['creature']['thumb_url']}
            }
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
