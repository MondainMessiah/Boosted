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
        
        return boss_name, creature_name
    except requests.exceptions.RequestException as e:
        print(f"Error fetching names from API: {e}")
        return "API Error", "API Error"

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

def get_stats_from_wiki(creature_name):
    """Uses Playwright to get HP & EXP from a creature's TibiaWiki page."""
    if creature_name.lower() in ["not found", "api error", "none"]:
        return {"hp": "?", "exp": "?"}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        formatted_name = quote(creature_name.replace(' ', '_'))
        creature_url = f"{WIKI_BASE_URL}{formatted_name}"
        
        print(f"  -> Scraping {creature_url} for stats...")
        try:
            page.goto(creature_url, wait_until="domcontentloaded")
            hp = "?"
            exp = "?"

            # Try to get HP from modern template
            try:
                hp = page.locator(".pi-item:has-text('Hitpoints') .pi-data-value").first.text_content(timeout=1000)
            except Exception:
                # Fallback to old template for HP
                try:
                    hp = page.locator("th:has-text('Hitpoints:') + td").text_content(timeout=1000)
                except Exception:
                     # Fallback to figure template for HP
                    figcaption = page.locator("figure.creature figcaption").text_content(timeout=1000)
                    hp_match = re.search(r'([\d,]+)\s*❤️', figcaption)
                    hp = hp_match.group(1) if hp_match else "?"

            # Try to get EXP from modern template
            try:
                exp = page.locator(".pi-item:has-text('Experience') .pi-data-value").first.text_content(timeout=1000)
            except Exception:
                # Fallback to old template for EXP
                try:
                    exp = page.locator("th:has-text('Experience:') + td").text_content(timeout=1000)
                except Exception:
                    # Fallback to figure template for EXP
                    figcaption = page.locator("figure.creature figcaption").text_content(timeout=1000)
                    exp_match = re.search(r'([\d,]+)\s*⚜️', figcaption)
                    exp = exp_match.group(1) if exp_match else "?"

            print(f"  -> Found stats for {creature_name}")
            return {"hp": hp.strip(), "exp": exp.strip()}
        except Exception as e:
            print(f"  -> Could not retrieve stats for {creature_name}. Error: {e}")
            return {"hp": "?", "exp": "?"}
        finally:
            browser.close()

def post_to_discord(data):
    """Formats the data into embeds and posts it to Discord."""
    if not DISCORD_WEBHOOK_URL:
        return

    if "API Error" in [data['boss']['name'], data['creature']['name']]:
        payload = { "embeds": [{"color": COLOR_ERROR, "title": "⚠️ Scraper Error", "description": "Could not retrieve daily info from the TibiaData API." }] }
    else:
        boss_embed = {
            "color": COLOR_BOSS,
            "author": {"name": "🟡 Boosted Boss"},
            "title": data['boss']['name'],
            "fields": [{"name": "HP", "value": str(data['boss']['hp']), "inline": True}, {"name": "EXP", "value": str(data['boss']['exp']), "inline": True}]
        }
        if data['boss']['image_url']:
            boss_embed["thumbnail"] = {"url": data['boss']['image_url']}

        creature_embed = {
            "color": COLOR_CREATURE,
            "author": {"name": "🔵 Boosted Creature"},
            "title": data['creature']['name'],
            "fields": [{"name": "HP", "value": str(data['creature']['hp']), "inline": True}, {"name": "EXP", "value": str(data['creature']['exp']), "inline": True}]
        }
        if data['creature']['image_url']:
            creature_embed["thumbnail"] = {"url": data['creature']['image_url']}

        payload = {"embeds": [boss_embed, creature_embed]}
    
    headers = {"Content-Type": "application/json"}
    requests.post(DISCORD_WEBHOOK_URL, data=json.dumps(payload), headers=headers)
    print("Post to Discord complete.")

if __name__ == "__main__":
    boss_name, creature_name = get_boosted_names()
    print(f"Found Names via API: Boss='{boss_name}', Creature='{creature_name}'")
    
    boss_image_url = build_draptor_image_url(boss_name, is_boss=True)
    creature_image_url = build_draptor_image_url(creature_name, is_boss=False)

    boss_stats = get_stats_from_wiki(boss_name)
    creature_stats = get_stats_from_wiki(creature_name)
    
    final_data = {
        "boss": {"name": boss_name, "image_url": boss_image_url, **boss_stats},
        "creature": {"name": creature_name, "image_url": creature_image_url, **creature_stats}
    }
    
    print(f"Final Scraped Data: {final_data}")
    post_to_discord(final_data)
