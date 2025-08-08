# filename: tibia_embed_scraper.py

import os
import requests
import json
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
BOSS_API_URL = "https://api.tibiadata.com/v4/boostablebosses"
CREATURE_API_URL = "https://api.tibiadata.com/v4/creatures"
DRAPTOR_URL = "https://tibiadraptor.com/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902
COLOR_ERROR = 15548997 # Red

def get_api_data():
    """Gets names and images from the TibiaData API."""
    print("Requesting names and images from TibiaData API...")
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        boss_response = requests.get(BOSS_API_URL, timeout=15, headers=headers)
        boss_response.raise_for_status()
        boss_data = boss_response.json().get("boostable_bosses", {}).get("boosted", {})
        
        creature_response = requests.get(CREATURE_API_URL, timeout=15, headers=headers)
        creature_response.raise_for_status()
        creature_data = creature_response.json().get("creatures", {}).get("boosted", {})
        
        return {
            "boss_name": boss_data.get("name", "Not Found"),
            "boss_image_url": boss_data.get("image_url", ""),
            "creature_name": creature_data.get("name", "Not Found"),
            "creature_image_url": creature_data.get("image_url", "")
        }
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from API: {e}")
        return {"error": str(e)}

def get_creature_stats_from_draptor():
    """Uses Playwright to get HP & EXP for the boosted creature from tibiadraptor.com."""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        
        print(f"  -> Scraping {DRAPTOR_URL} for creature stats...")
        try:
            page.goto(DRAPTOR_URL, wait_until="networkidle")
            
            creature_container = page.locator("div.card:has(div.text-h6:has-text('Boosted Creature'))")
            hp = creature_container.locator('span:has(+ img[src*="hp.png"])').inner_text().strip()
            exp = creature_container.locator('span:has(+ img[src*="xp.png"])').inner_text().strip()
            
            print("  -> Found creature stats.")
            return {"hp": hp, "exp": exp}
        except Exception as e:
            print(f"  -> Could not retrieve creature stats. Error: {e}")
            return {"hp": "?", "exp": "?"}
        finally:
            browser.close()

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    if not DISCORD_WEBHOOK_URL:
        return

    if "error" in data:
        payload = { "embeds": [{"color": COLOR_ERROR, "title": "⚠️ Scraper Error", "description": f"Could not retrieve daily info from the API.\n`{data['error']}`" }] }
    else:
        boss_embed = {
            "color": COLOR_BOSS,
            "author": {"name": "🟡 Boosted Boss"},
            "title": data['boss_name'],
            "thumbnail": {"url": data['boss_image_url']},
            "fields": [{"name": "HP", "value": "?", "inline": True}, {"name": "EXP", "value": "?", "inline": True}]
        }

        creature_embed = {
            "color": COLOR_CREATURE,
            "author": {"name": "🔵 Boosted Creature"},
            "title": data['creature_name'],
            "thumbnail": {"url": data['creature_image_url']},
            "fields": [{"name": "HP", "value": str(data['creature_hp']), "inline": True}, {"name": "EXP", "value": str(data['creature_exp']), "inline": True}]
        }
        payload = {"embeds": [boss_embed, creature_embed]}
    
    headers = {"Content-Type": "application/json"}
    requests.post(DISCORD_WEBHOOK_URL, data=json.dumps(payload), headers=headers)
    print("Post to Discord complete.")

if __name__ == "__main__":
    api_data = get_api_data()
    
    # If the API call was successful, get the extra stats
    if "error" not in api_data:
        creature_stats = get_creature_stats_from_draptor()
        
        # Combine all the data for the final post
        final_data = {
            **api_data,
            "creature_hp": creature_stats["hp"],
            "creature_exp": creature_stats["exp"]
        }
        print(f"Final Scraped Data: {final_data}")
        post_to_discord(final_data)
    else:
        # If API failed, just post the error
        post_to_discord(api_data)
