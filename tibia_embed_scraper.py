# filename: tibia_embed_scraper.py

import os
import requests
import json

# --- CONFIGURATION ---
BOSS_API_URL = "https://api.tibiadata.com/v4/boostablebosses"
CREATURE_API_URL = "https://api.tibiadata.com/v4/creatures"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902
COLOR_ERROR = 15548997 # Red

def build_draptor_image_url(name, is_boss):
    """Constructs the tibiadraptor.com image URL from a creature's name."""
    if not name or name == "Not Found":
        return ""
    
    # Format name for the URL (e.g., "The False God" -> "The_False_God")
    formatted_name = name.replace(' ', '_')
    
    # Use different paths for bosses and creatures
    image_type = "bosses" if is_boss else "creatures"
    
    return f"https://tibiadraptor.com/images/{image_type}/{formatted_name}.png"

def get_daily_data():
    """Gets daily data directly from the TibiaData API and builds image URLs."""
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

        return {
            "status": "success",
            "boss": { "name": boss_name, "thumb_url": build_draptor_image_url(boss_name, is_boss=True) },
            "creature": { "name": creature_name, "thumb_url": build_draptor_image_url(creature_name, is_boss=False) }
        }
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from API: {e}")
        return {"status": "error", "message": str(e)}

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    if not data or not DISCORD_WEBHOOK_URL:
        return

    if data.get("status") == "error":
        payload = {
            "embeds": [{
                "color": COLOR_ERROR,
                "title": "⚠️ Scraper Error",
                "description": f"Could not retrieve daily info.\nThe API returned an error:\n`{data['message']}`"
            }]
        }
    else:
        boss_embed = {
            "color": COLOR_BOSS,
            "author": {"name": f"🟡 Boosted Boss: {data['boss']['name']}"}
        }
        if data['boss']['thumb_url']:
            boss_embed["thumbnail"] = {"url": data['boss']['thumb_url']}

        creature_embed = {
            "color": COLOR_CREATURE,
            "author": {"name": f"🔵 Boosted Creature: {data['creature']['name']}"}
        }
        if data['creature']['thumb_url']:
            creature_embed["thumbnail"] = {"url": data['creature']['thumb_url']}

        payload = {"embeds": [boss_embed, creature_embed]}
    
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
