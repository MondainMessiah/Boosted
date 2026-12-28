# filename: tibia_embed_scraper.py

import os
import requests
import json
from urllib.parse import quote

# --- CONFIGURATION ---
BOSS_API_URL = "https://api.tibiadata.com/v4/boostablebosses"
CREATURE_API_URL = "https://api.tibiadata.com/v4/creatures"
WIKI_BASE_URL = "https://tibia.fandom.com/wiki/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902
COLOR_ERROR = 15548997 # Red

def build_draptor_image_url(name, is_boss):
    """Constructs the tibiadraptor.com image URL from a creature's name."""
    if not name or name == "Not Found":
        return ""
    
    formatted_name = name.replace(' ', '_')
    image_type = "bosses" if is_boss else "monsters"
    
    return f"https://tibiadraptor.com/images/{image_type}/{formatted_name}.png"

def verify_image_url(url):
    """Checks if an image URL is valid by sending a request with browser headers."""
    if not url:
        return False
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, stream=True, timeout=5)
        if response.status_code == 200:
            print(f"  -> Image verified: {url}")
            return True
    except requests.exceptions.RequestException:
        pass
    print(f"  -> Image link is broken or blocked: {url}")
    return False

def get_daily_data():
    """Gets daily data, builds image URLs, and verifies them."""
    print("Requesting data from TibiaData API...")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        boss_response = requests.get(BOSS_API_URL, timeout=15, headers=headers)
        boss_response.raise_for_status()
        boss_data = boss_response.json()

        creature_response = requests.get(CREATURE_API_URL, timeout=15, headers=headers)
        creature_response.raise_for_status()
        creature_data = creature_response.json()
        
        boosted_boss = boss_data.get("boostable_bosses", {}).get("boosted", {})
        boosted_creature = creature_data.get("creatures", {}).get("boosted", {})
        
        boss_name = boosted_boss.get("name", "Not Found")
        creature_name = boosted_creature.get("name", "Not Found")

        boss_url = build_draptor_image_url(boss_name, is_boss=True)
        creature_url = build_draptor_image_url(creature_name, is_boss=False)

        return {
            "status": "success",
            "boss": { "name": boss_name, "thumb_url": boss_url if verify_image_url(boss_url) else "" },
            "creature": { "name": creature_name, "thumb_url": creature_url if verify_image_url(creature_url) else "" }
        }
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from API: {e}")
        return {"status": "error", "message": str(e)}

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    if not data or not DISCORD_WEBHOOK_URL:
        return

    if data.get("status") == "error":
        payload = { "embeds": [{
            "color": COLOR_ERROR,
            "author": {"name": "TIBIA NOTIFICATIONS"},
            "title": "⚠️ Scraper Error",
            "description": f"Could not retrieve daily info.\nThe API returned an error:\n`{data['message']}`"
        }] }
    else:
        boss_wiki_url = f"{WIKI_BASE_URL}{quote(data['boss']['name'].replace(' ', '_'))}"
        creature_wiki_url = f"{WIKI_BASE_URL}{quote(data['creature']['name'].replace(' ', '_'))}"

        # Keep the linked names and right-aligned thumbnails, while giving both
        # embeds a consistent branded footer and clear visual hierarchy.
        boss_embed = {
            "color": COLOR_BOSS,
            "author": {"name": "🟡  BOOSTED BOSS"},
            "title": data['boss']['name'],
            "url": boss_wiki_url,
            "footer": {"text": "TIBIA NOTIFICATIONS"}
        }
        if data['boss']['thumb_url']:
            boss_embed["thumbnail"] = {"url": data['boss']['thumb_url']}

        creature_embed = {
            "color": COLOR_CREATURE,
            "author": {"name": "🔵  BOOSTED CREATURE"},
            "title": data['creature']['name'],
            "url": creature_wiki_url,
            "footer": {"text": "TIBIA NOTIFICATIONS"}
        }
        if data['creature']['thumb_url']:
            creature_embed["thumbnail"] = {"url": data['creature']['thumb_url']}

        payload = {
            "content": "**⚔️ TIBIA NOTIFICATIONS**",
            "embeds": [boss_embed, creature_embed]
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
        print(f"An error occurred while posting to Discord: {e}")

if __name__ == "__main__":
    daily_data = get_daily_data()
    if daily_data:
        print(f"Result: {daily_data}")
        post_to_discord(daily_data)
