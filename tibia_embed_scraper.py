# filename: tibia_daily_scraper.py

import os
import requests
import json
from urllib.parse import quote
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
WIKI_URL = "https://tibia.fandom.com/wiki/Daily_Status"
WIKI_BASE_URL = "https://tibia.fandom.com/wiki/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902

def get_wiki_details(page, creature_name):
    """Navigates to a creature's specific TibiaWiki page to get its image, HP, and EXP."""
    if not creature_name or creature_name == "None":
        print(" -> Invalid creature name provided. Skipping detail fetch.")
        return {"thumb_url": "", "hp": "?", "exp": "?"}

    # Format the name for the URL (e.g., "The Plasmother" -> "The_Plasmother")
    formatted_name = quote(creature_name.replace(' ', '_'))
    creature_url = f"{WIKI_BASE_URL}{formatted_name}"
    
    print(f"  -> Navigating to {creature_url} for details...")
    try:
        page.goto(creature_url, wait_until="domcontentloaded")
        
        # Scrape details from the infobox on the right side of the page
        image_url = page.locator("aside.portable-infobox .image img").get_attribute('src')
        hp = page.locator('aside.portable-infobox div[data-source="hitpoints"] div.pi-data-value').text_content()
        exp = page.locator('aside.portable-infobox div[data-source="experience"] div.pi-data-value').text_content()
        
        print(f"  -> Found details for {creature_name}")
        return {"thumb_url": image_url, "hp": hp, "exp": exp}

    except Exception as e:
        print(f"  -> Could not retrieve details from TibiaWiki for {creature_name}. Error: {e}")
        # Return placeholders if any detail fails
        return {"thumb_url": "", "hp": "?", "exp": "?"}

def scrape_tibia_data():
    """Scrapes boosted boss and creature info from the TibiaWiki Daily Status page."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        
        print(f"Navigating to {WIKI_URL}...")
        page.goto(WIKI_URL, wait_until="networkidle")
        
        # --- Get Names from Daily Status Page ---
        # These IDs are stable and reliable
        boss_name = page.locator("#daily_boosted_boss").text_content()
        creature_name = page.locator("#daily_boosted_creature").text_content()

        print(f" -> Found Boosted Boss Name: {boss_name}")
        print(f" -> Found Boosted Creature Name: {creature_name}")

        # --- Get Details for Boss and Creature ---
        boss_details = get_wiki_details(page, boss_name)
        creature_details = get_wiki_details(page, creature_name)
        
        browser.close()
        
        return {
            "boss": {"name": boss_name, **boss_details},
            "creature": {"name": creature_name, **creature_details}
        }

def post_to_discord(data):
    """Formats the data into embeds and posts it using the Requests library."""
    if not DISCORD_WEBHOOK_URL:
        print("Error: DISCORD_WEBHOOK_URL not set.")
        return

    payload = {
        "embeds": [
            {"color": COLOR_BOSS, "author": {"name": f"🟡 Boosted Boss: {data['boss']['name']}"}, "thumbnail": {"url": data['boss']['thumb_url']}, "fields": [{"name": "HP", "value": str(data['boss']['hp']), "inline": True}, {"name": "EXP", "value": str(data['boss']['exp']), "inline": True}]},
            {"color": COLOR_CREATURE, "author": {"name": f"🔵 Boosted Creature: {data['creature']['name']}"}, "thumbnail": {"url": data['creature']['thumb_url']}, "fields": [{"name": "HP", "value": str(data['creature']['hp']), "inline": True}, {"name": "EXP", "value": str(data['creature']['exp']), "inline": True}]}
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
