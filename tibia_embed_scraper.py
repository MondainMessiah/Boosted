# filename: tibia_embed_scraper.py

import os
import requests

# --- CONFIGURATION ---
# This still needs the secret from the environment
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")

def post_simple_message():
    """
    Sends a simple, hardcoded text message to Discord for debugging.
    This function uses NO Playwright or scraping.
    """
    if not DISCORD_WEBHOOK_URL:
        print("Error: DISCORD_WEBHOOK_URL environment variable not set.")
        return

    print("Attempting to post a minimal message (no scraping)...")
    
    payload = {
        "content": "This is a minimal test from a script with no Playwright."
    }

    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=payload)
        # Check if the request was successful (status code 2xx)
        if 200 <= response.status_code < 300:
            print(f"Post successful! Discord responded with status code: {response.status_code}")
        else:
            print(f"Post failed! Discord responded with status code: {response.status_code}")
            print(f"Response body: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")

# --- Main execution ---
if __name__ == "__main__":
    post_simple_message()
