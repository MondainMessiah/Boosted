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
    if not name or name.lower() in ["not found", "api error"]:
        return ""
    formatted_name = name.replace(' ', '_')
    image_type = "bosses" if is_boss else "monsters"
    url = f"https://tibiadraptor.com/images/{image_type}/{formatted_name}.gif"
    try:
        if requests.head(url, timeout=5).status_code == 200:
            print(f"  -> Image verified: {url}")
            return url
    except requests.exceptions.RequestException:
        pass
    print(f"  -> Image link is broken: {url}")
    return ""

def get_daily_data():
    """Gets daily data from API and builds image URLs."""
    print("Requesting names from TibiaData API...")
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        boss_response = requests.get(BOSS_API_URL, timeout=15, headers=headers)
        boss_response.raise_for_status()
        boss_data = boss_response.json()
        boss_name = boss_data.get("boostable_bosses", {}).get("boosted", {}).get("name", "Not Found")

        creature_response = requests.get(CREATURE_API_URL, timeout=15, headers=headers)
        creature_response.raise_for_status()
        creature_data = creature_response.json()
        creature_name = creature_data.get("creatures", {}).get("boosted", {}).get("name", "Not Found")
        
        return {
            "status": "success",
            "boss": {"name": boss_name, "image_url": build_draptor_image_url(boss_name, is_boss=True)},
            "creature": {"name": creature_name, "image_url": build_draptor_image_url(creature_name, is_boss=False)}
        }
    except requests.exceptions.RequestException as e:
        print(f"Error fetching names from API: {e}")
        return {"status": "error", "message": str(e)}

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    if not DISCORD_WEBHOOK_URL:
        return

    if data.get("status") == "error":
        payload = { "embeds": [{"color": COLOR_ERROR, "title": "⚠️ Scraper Error", "description": f"Could not retrieve daily info.\nThe API returned an error:\n`{data['message']}`" }] }
    else:
        # Construct encoded Wiki URLs
        boss_wiki_url = f"{WIKI_BASE_URL}{quote(data['boss']['name'].replace(' ', '_'))}"
        creature_wiki_url = f"{WIKI_BASE_URL}{quote(data['creature']['name'].replace(' ', '_'))}"

        boss_embed = {
            "color": COLOR_BOSS,
            "author": {"name": "🟡 Boosted Boss"},
            "title": data['boss']['name'],
            "url": boss_wiki_url  # Turns the Boss Name into a clickable link
        }
        if data['boss']['image_url']:
            boss_embed["thumbnail"] = {"url": data['boss']['image_url']}

        creature_embed = {
            "color": COLOR_CREATURE,
            "author": {"name": "🔵 Boosted Creature"},
            "title": data['creature']['name'],
            "url": creature_wiki_url  # Turns the Creature Name into a clickable link
        }
        if data['creature']['image_url']:
            creature_embed["thumbnail"] = {"url": data['creature']['image_url']}

        payload = {"embeds": [boss_embed, creature_embed]}
    
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post(DISCORD_WEBHOOK_URL, data=json.dumps(payload), headers=headers)
        if 200 <= response.status_code < 300:
            print(f"Post successful! Discord responded with status code: {response.status_code}")
        else:
            print(f"Post FAILED! Discord responded with status code: {response.status_code}")
            print(f"Response body: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"An error occurred while posting to Discord: {e}")

if __name__ == "__main__":
    daily_data = get_daily_data()
    if daily_data:
        print(f"Final Scraped Data: {daily_data}")
        post_to_discord(daily_data)
