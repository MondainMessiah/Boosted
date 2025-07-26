# filename: tibia_embed_scraper.py

import os
import requests
import json
import re
from urllib.parse import quote
from playwright.sync_api import sync_playwright

# --- CONFIGURATION ---
BOSS_API_URL = "https://api.tibiadata.com/v4/boostablebosses"
CREATURE_API_URL = "https://api.tibiadata.com/v4/creatures"
WIKI_BASE_URL = "https://tibia.fandom.com/wiki/"
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

# --- DISCORD EMBED COLORS ---
COLOR_BOSS = 16435221
COLOR_CREATURE = 3899902
COLOR_ERROR = 15548997 # Red

def get_boosted_names():
    """Gets the names of the boosted creatures from the TibiaData API."""
    print("Requesting names from TibiaData API...")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        boss_response = requests.get(BOSS_API_URL, timeout=15, headers=headers)
        boss_response.raise_for_status()
        boss_data = boss_response.json()
        boss_name = boss_data.get("boostable_bosses", {}).get("boosted", {}).get("name", "Not Found")

        creature_response = requests.get(CREATURE_API_URL, timeout=15, headers=headers)
        creature_response.raise_for_status()
        creature_data = creature_response.json()
        creature_name = creature_data.get("creatures", {}).get("boosted", {}).get("name", "Not Found")
        
        return boss_name, creature_name
    except requests.exceptions.RequestException as e:
        print(f"Error fetching names from API: {e}")
        return "API Error", "API Error"

def get_details_from_wiki(creature_name):
    """
    Uses Playwright to get details from a creature's TibiaWiki page,
    handling multiple page templates.
    """
    if creature_name.lower() in ["not found", "api error", "none"]:
        return {"thumb_url": "", "hp": "?", "exp": "?"}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        formatted_name = quote(creature_name.replace(' ', '_'))
        creature_url = f"{WIKI_BASE_URL}{formatted_name}"
        
        print(f"  -> Scraping {creature_url} for details...")
        try:
            page.goto(creature_url, wait_until="domcontentloaded")
            image_url = ""
            hp = "?"
            exp = "?"

            # Try three different methods to find the image
            try:
                image_url = page.locator("aside.portable-infobox .image img").get_attribute('src', timeout=1500)
            except Exception:
                try:
                    image_url = page.locator("table.infobox .image img").get_attribute('src', timeout=1500)
                except Exception:
                    image_url = page.locator("figure.creature img").get_attribute('src', timeout=1500)

            # Try three different methods to find the stats
            try:
                hp = page.locator(".pi-item:has-text('Hitpoints') .pi-data-value").first.text_content(timeout=1500)
                exp = page.locator(".pi-item:has-text('Experience') .pi-data-value").first.text_content(timeout=1500)
            except Exception:
                try:
                    hp = page.locator("th:has-text('Hitpoints:') + td").text_content(timeout=1500)
                    exp = page.locator("th:has-text('Experience:') + td").text_content(timeout=1500)
                except Exception:
                    figcaption = page.locator("figure.creature figcaption").text_content(timeout=1500)
                    hp_match = re.search(r'([\d,]+)\s*❤️', figcaption)
                    exp_match = re.search(r'([\d,]+)\s*⚜️', figcaption)
                    hp = hp_match.group(1) if hp_match else "?"
                    exp = exp_match.group(1) if exp_match else "?"
            
            print(f"  -> Found details for {creature_name}")
            return {"thumb_url": image_url, "hp": hp.strip(), "exp": exp.strip()}
        except Exception as e:
            print(f"  -> Could not retrieve any details for {creature_name}. Error: {e}")
            return {"thumb_url": "", "hp": "?", "exp": "?"}
        finally:
            browser.close()

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    if not DISCORD_WEBHOOK_URL:
        return

    # Handle API error case
    if "API Error" in [data['boss']['name'], data['creature']['name']]:
        payload = { "embeds": [{"color": COLOR_ERROR, "title": "⚠️ Scraper Error", "description": "Could not retrieve daily info from the TibiaData API." }] }
    else:
        boss_embed = {
            "color": COLOR_BOSS,
            "author": {"name": f"🟡 Boosted Boss: {data['boss']['name']}"},
            "fields": [{"name": "HP", "value": str(data['boss']['hp']), "inline": True}, {"name": "EXP", "value": str(data['boss']['exp']), "inline": True}]
        }
        if data['boss']['thumb_url']:
            boss_embed["thumbnail"] = {"url": data['boss']['thumb_url']}

        creature_embed = {
            "color": COLOR_CREATURE,
            "author": {"name": f"🔵 Boosted Creature: {data['creature']['name']}"},
            "fields": [{"name": "HP", "value": str(data['creature']['hp']), "inline": True}, {"name": "EXP", "value": str(data['creature']['exp']), "inline": True}]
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
            print(f"Post FAILED! Discord responded with status code: {response.status_code}")
            print(f"Response body: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"An error occurred while posting to Discord: {e}")

if __name__ == "__main__":
    boss_name, creature_name = get_boosted_names()
    print(f"Found Names via API: Boss='{boss_name}', Creature='{creature_name}'")
    
    boss_details = get_details_from_wiki(boss_name)
    creature_details = get_details_from_wiki(creature_name)
    
    final_data = {
        "boss": {"name": boss_name, **boss_details},
        "creature": {"name": creature_name, **creature_details}
    }
    
    print(f"Final Scraped Data: {final_data}")
    post_to_discord(final_data)
