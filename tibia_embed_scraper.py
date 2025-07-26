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

def get_daily_data():
    """Gets daily data directly from the TibiaData API."""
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
        
        return {
            "status": "success",
            "boss": { "name": boosted_boss.get("name", "Not Found"), "thumb_url": boosted_boss.get("image_url", "") },
            "creature": { "name": boosted_creature.get("name", "Not Found"), "thumb_url": boosted_creature.get("image_url", "") }
        }
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from API: {e}")
        return {"status": "error", "message": str(e)}

def post_to_discord(data):
    """Downloads images and posts them as attachments to Discord."""
    if not data or not DISCORD_WEBHOOK_URL:
        return

    # Handle API error case first
    if data.get("status") == "error":
        payload = {
            "embeds": [{
                "color": COLOR_ERROR,
                "title": "⚠️ Scraper Error",
                "description": f"Could not retrieve daily info.\nThe API returned an error:\n`{data['message']}`"
            }]
        }
        requests.post(DISCORD_WEBHOOK_URL, json=payload)
        return

    # --- Build Embeds and Download Images ---
    boss_embed = {
        "color": COLOR_BOSS,
        "author": {"name": f"🟡 Boosted Boss: {data['boss']['name']}"}
    }
    creature_embed = {
        "color": COLOR_CREATURE,
        "author": {"name": f"🔵 Boosted Creature: {data['creature']['name']}"}
    }
    
    files = {}
    
    # Download boss image if URL exists
    if data['boss']['thumb_url']:
        print(f" -> Downloading boss image from {data['boss']['thumb_url']}")
        try:
            image_response = requests.get(data['boss']['thumb_url'])
            if image_response.status_code == 200:
                files['boss_image.gif'] = image_response.content
                boss_embed["thumbnail"] = {"url": "attachment://boss_image.gif"}
        except Exception as e:
            print(f" -> Failed to download boss image: {e}")

    # Download creature image if URL exists
    if data['creature']['thumb_url']:
        print(f" -> Downloading creature image from {data['creature']['thumb_url']}")
        try:
            image_response = requests.get(data['creature']['thumb_url'])
            if image_response.status_code == 200:
                files['creature_image.gif'] = image_response.content
                creature_embed["thumbnail"] = {"url": "attachment://creature_image.gif"}
        except Exception as e:
            print(f" -> Failed to download creature image: {e}")

    # --- Send the final message ---
    payload = {"embeds": [boss_embed, creature_embed]}
    
    try:
        # We send a multipart/form-data request when sending files
        # The JSON for the embeds goes into the 'payload_json' form field
        response = requests.post(DISCORD_WEBHOOK_URL, files=files, data={'payload_json': json.dumps(payload)})
        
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
