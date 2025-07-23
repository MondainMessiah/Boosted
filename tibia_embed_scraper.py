# filename: tibia_daily_scraper.py

import os
import requests
import json
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
BASE_URL = "https://tibiavip.app/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
# A 1x1 transparent pixel to use as a placeholder when no image is found
PLACEHOLDER_IMAGE_URL = "https://i.imgur.com/2PjQ33L.png"

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902

def get_creature_details(page, creature_url):
    """Navigates to the tibiavip detail page to get HP and EXP."""
    print(f"  -> Navigating to {creature_url} for details...")
    try:
        page.goto(creature_url, wait_until="domcontentloaded")
        hp = page.locator('dt:has-text("Hitpoints") + dd').text_content()
        exp = page.locator('dt:has-text("Experience") + dd').text_content()
        return hp.strip(), exp.strip()
    except Exception as e:
        print(f"  -> Could not retrieve details for {creature_url}. Error: {e}")
        return "?", "?"

def scrape_tibia_data():
    """Scrapes data from the reliable tibiavip.app dashboard."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        
        print(f"Navigating to {BASE_URL}...")
        page.goto(BASE_URL, wait_until="networkidle")

        # --- Scrape Boss Info ---
        # A more robust selector for the new layout
        boss_container = page.locator("div.grid > div:has(p:text-is('Boosted Boss'))")
        boss_card = boss_container.locator("a")
        
        boss_name = boss_card.locator('p.font-bold').text_content()
        try:
            boss_thumb_url = urljoin(BASE_URL, boss_card.locator('img').get_attribute('src', timeout=1000))
        except Exception:
            print(" -> Boss thumbnail not found. Using placeholder.")
            boss_thumb_url = PLACEHOLDER_IMAGE_URL
        boss_page_url = urljoin(BASE_URL, boss_card.get_attribute('href'))
        boss_hp, boss_exp = get_creature_details(page, boss_page_url)

        # --- Scrape Creature Info ---
        # A more robust selector for the new layout
        creature_container = page.locator("div.grid > div:has(p:text-is('Boosted Creature'))")
        creature_card = creature_container.locator("a")
        
        creature_name = creature_card.locator('p.font-bold').text_content()
        try:
            creature_thumb_url = urljoin(BASE_URL, creature_card.locator('img').get_attribute('src', timeout=1000))
        except Exception:
            print(" -> Creature thumbnail not found. Using placeholder.")
            creature_thumb_url = PLACEHOLDER_IMAGE_URL
        creature_page_url = urljoin(BASE_URL, creature_card.get_attribute('href'))
        creature_hp, creature_exp = get_creature_details(page, creature_page_url)
        
        browser.close()
        
        return {
            "boss": {"name": boss_name, "hp": boss_hp, "exp": boss_exp, "thumb_url": boss_thumb_url},
            "creature": {"name": creature_name, "hp": creature_hp, "exp": creature_exp, "thumb_url": creature_thumb_url}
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
