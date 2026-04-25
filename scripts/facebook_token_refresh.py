"""Facebook Long-Lived Token Generator

Exchanges short-lived token for 60-day token and updates .mcp.json

Usage:
    uv run python scripts/facebook_token_refresh.py
"""

import json
import requests
from pathlib import Path

VAULT_PATH = Path(__file__).parent.parent
MCP_JSON = VAULT_PATH / ".mcp.json"

APP_ID = "1930180974262975"
APP_SECRET = "0ca68c965b1cb1d5c67aaafb5b76e8d5"


def get_long_lived_user_token(short_token: str) -> str:
    """Exchange short-lived user token for 60-day token."""
    response = requests.get(
        "https://graph.facebook.com/v25.0/oauth/access_token",
        params={
            "grant_type": "fb_exchange_token",
            "client_id": APP_ID,
            "client_secret": APP_SECRET,
            "fb_exchange_token": short_token
        }
    )
    data = response.json()
    if "access_token" in data:
        print(f"Long-lived user token obtained! Expires in: {data.get('expires_in', 'N/A')} seconds")
        return data["access_token"]
    else:
        raise Exception(f"Error: {data.get('error', {}).get('message', 'Unknown')}")


KNOWN_PAGE_ID = "1034642166399203"  # Arishah AI Solution


def get_page_token(long_lived_user_token: str) -> dict:
    """Get never-expiring page access token."""
    # Try /me/accounts first
    response = requests.get(
        "https://graph.facebook.com/v25.0/me/accounts",
        params={"access_token": long_lived_user_token}
    )
    data = response.json()
    pages = data.get("data", [])

    # Look for known page in list
    for page in pages:
        if page.get("id") == KNOWN_PAGE_ID or "arishah ai" in page.get("name", "").lower():
            print(f"Page found: {page['name']} (ID: {page['id']})")
            return {"page_id": page["id"], "page_name": page["name"], "page_token": page["access_token"]}

    # If any page found, use first one
    if pages:
        page = pages[0]
        print(f"Page found: {page['name']} (ID: {page['id']})")
        return {"page_id": page["id"], "page_name": page["name"], "page_token": page["access_token"]}

    # Fallback: get token directly for known page ID
    print(f"Trying direct page token for Arishah AI Solution (ID: {KNOWN_PAGE_ID})...")
    resp = requests.get(
        f"https://graph.facebook.com/v25.0/{KNOWN_PAGE_ID}",
        params={"fields": "id,name,access_token", "access_token": long_lived_user_token}
    )
    page_data = resp.json()
    if "access_token" in page_data:
        print(f"Page found: {page_data.get('name')} (ID: {page_data.get('id')})")
        return {"page_id": page_data["id"], "page_name": page_data["name"], "page_token": page_data["access_token"]}

    raise Exception(
        f"No pages found. Error: {page_data.get('error', {}).get('message', 'Unknown')}\n"
        "Make sure token has 'pages_show_list' permission."
    )


def update_mcp_json(page_id: str, page_token: str):
    """Update .mcp.json with new token."""
    config = json.loads(MCP_JSON.read_text())
    config["mcpServers"]["facebook"]["env"]["FACEBOOK_PAGE_ID"] = page_id
    config["mcpServers"]["facebook"]["env"]["FACEBOOK_PAGE_TOKEN"] = page_token
    MCP_JSON.write_text(json.dumps(config, indent=2))
    print(f".mcp.json updated with new page token!")


if __name__ == "__main__":
    print("Facebook Token Refresh")
    print("=" * 40)
    print("\nPaste your SHORT-LIVED USER TOKEN from Graph API Explorer:")
    print("(Tools > Graph API Explorer > Generate Access Token > copy the token)")
    short_token = input("\nToken: ").strip()

    print("\nExchanging for long-lived token...")
    long_token = get_long_lived_user_token(short_token)

    print("\nGetting page access token...")
    page_info = get_page_token(long_token)

    print(f"\nPage: {page_info['page_name']}")
    print(f"Page ID: {page_info['page_id']}")
    print(f"Token: {page_info['page_token'][:50]}...")

    update_mcp_json(page_info["page_id"], page_info["page_token"])

    print("\nDone! Facebook MCP is ready with long-lived token.")
    print("Restart Claude Code to apply changes.")
