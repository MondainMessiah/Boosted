# filename: tibia_daily_scraper.py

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

def get_daily_data():
    """Gets daily data directly from the TibiaData API."""
    print("Requesting data from TibiaData API...")

    # Add a browser-like User-Agent to prevent being blocked
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        # Get data from both API endpoints using the headers
        boss_response = requests.get(BOSS_API_URL, timeout=15, headers=headers)
        boss_response.raise_for_status()
        boss_data = boss_response.json()

        creature_response = requests.get(CREATURE_API_URL, timeout=15, headers=headers)
        creature_response.raise_for_status()
        creature_data = creature_response.json()
        
        # Extract the specific boosted creatures from the API response
        boosted_boss = boss_data.get("boostable_bosses", {}).get("boosted", {})
        boosted_creature = creature_data.get("creatures", {}).get("boosted", {})
        
        # NOTE: TibiaData API does not provide HP/EXP, so these are set to '?'
        return {
            "boss": {
                "name": boosted_boss.get("name", "Not Found"),
                "thumb_url": boosted_boss.get("image_url", ""),
                "hp": "?",
                "exp": "?"
            },
            "creature": {
                "name": boosted_creature.get("name", "Not Found"),
                "thumb_url": boosted_creature.get("image_url", ""),
                "hp": "?",
                "exp": "?"
            }
        }
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from API: {e}")
        return None

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    if not data:
        print("No data to post.")
        return
        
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
    daily_data = get_daily_data()
    if daily_data:
        print(f"Scraped Data: {daily_data}")
        post_to_discord(daily_data)
