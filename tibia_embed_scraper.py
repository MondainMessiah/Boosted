# filename: tibia_daily_scraper.py

import os
import requests
import json

# --- CONFIGURATION ---
# The API endpoint is a direct, stable source for the data
API_URL = "https://api.tibiavip.app/v1/dailies"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902

def get_daily_data():
    """Gets daily data directly from the TibiaVIP API."""
    print(f"Requesting data from API: {API_URL}")
    try:
        response = requests.get(API_URL)
        response.raise_for_status()  # Raise an exception for bad status codes
        data = response.json()
        
        # The API provides all the data we need in a clean format
        boosted_boss = data.get("boosted_boss", {})
        boosted_creature = data.get("boosted_creature", {})
        
        return {
            "boss": {
                "name": boosted_boss.get("name", "Not Found"),
                "hp": boosted_boss.get("hitpoints", "?"),
                "exp": boosted_boss.get("experience", "?"),
                "thumb_url": boosted_boss.get("image_url", "")
            },
            "creature": {
                "name": boosted_creature.get("name", "Not Found"),
                "hp": boosted_creature.get("hitpoints", "?"),
                "exp": boosted_creature.get("experience", "?"),
                "thumb_url": boosted_creature.get("image_url", "")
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
    daily_data = get_daily_data()
    if daily_data:
        print(f"Scraped Data: {daily_data}")
        post_to_discord(daily_data)
