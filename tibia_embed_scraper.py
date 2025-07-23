# filename: tibia_daily_scraper.py

import os
import requests
import json
import re
from urllib.parse import quote
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
WIKI_API_URL = "https://tibia.fandom.com/api.php?action=parse&page=Daily_Status&prop=text&format=json"
WIKI_BASE_URL = "https://tibia.fandom.com/wiki/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902

def get_names_from_api():
    """Gets the names of the boosted creatures from the TibiaWiki API."""
    print(f"Requesting data from API: {WIKI_API_URL}")
    try:
        response = requests.get(WIKI_API_URL, timeout=15)
        response.raise_for_status()
        api_data = response.json()
        
        html_content = api_data["parse"]["text"]["*"]
        
        # Use regex to find the names inside the HTML content
        boss_match = re.search(r'id="daily_boosted_boss".*?>(.*?)</a>', html_content)
        creature_match = re.search(r'id="daily_boosted_creature".*?>(.*?)</a>', html_content)
        
        boss_name = boss_match.group(1) if boss_match else "Not Found"
        creature_name = creature_match.group(1) if creature_match else "Not Found"
        
        return boss_name, creature_name
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from API: {e}")
        return None, None

def get_details_with_playwright(creature_name):
    """Uses Playwright to get the image, HP, and EXP for a specific creature."""
    if not creature_name or creature_name == "Not Found":
        return {"thumb_url": "", "hp": "?", "exp": "?"}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        
        formatted_name = quote(creature_name.replace(' ', '_'))
        creature_url = f"{WIKI_BASE_URL}{formatted_name}"
        
        print(f"  -> Navigating to {creature_url} for details...")
        try:
            page.goto(creature_url, wait_until="domcontentloaded")
            image_url = page.locator("aside.portable-infobox .image img").get_attribute('src')
            hp = page.locator('aside.portable-infobox div[data-source="hitpoints"] div.pi-data-value').text_content()
            exp = page.locator('aside.portable-infobox div[data-source="experience"] div.pi-data-value').text_content()
            
            print(f"  -> Found details for {creature_name}")
            return {"thumb_url": image_url, "hp": hp, "exp": exp}
        except Exception as e:
            print(f"  -> Could not retrieve details for {creature_name}. Error: {e}")
            return {"thumb_url": "", "hp": "?", "exp": "?"}
        finally:
            browser.close()

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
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
    requests.post(DISCORD_WEBHOOK_URL, data=json.dumps(payload), headers=headers)
    print("Post to Discord complete.")


if __name__ == "__main__":
    boss_name, creature_name = get_names_from_api()
    
    if boss_name and creature_name:
        print(f"Found Names: Boss='{boss_name}', Creature='{creature_name}'")
        
        boss_details = get_details_with_playwright(boss_name)
        creature_details = get_details_with_playwright(creature_name)
        
        final_data = {
            "boss": {"name": boss_name, **boss_details},
            "creature": {"name": creature_name, **creature_details}
        }
        
        print(f"Final Scraped Data: {final_data}")
        post_to_discord(final_data)
    else:
        print("Could not find boosted creature/boss names from the API.")
