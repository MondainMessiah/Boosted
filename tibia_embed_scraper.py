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
            "boss_name": boosted_boss.get("name", "Not Found"),
            "creature_name": boosted_creature.get("name", "Not Found")
        }
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from API: {e}")
        return {"status": "error", "message": str(e)}

def post_to_discord(data):
    """Formats the data into text-only embeds and posts it to Discord."""
    if not data or not DISCORD_WEBHOOK_URL:
        return

    if data.get("status") == "error":
        payload = {
            "embeds": [{
                "color
