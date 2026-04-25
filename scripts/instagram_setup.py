"""Instagram Graph API Setup

Discovers the Instagram Business Account ID connected to your Facebook Page
and updates .mcp.json automatically.

Usage:
    uv run python scripts/instagram_setup.py

Prerequisites:
    - Facebook Page with connected Instagram Business/Creator account
    - Valid Facebook Page Token (run facebook_token_refresh.py first if needed)
"""

import json
import requests
from pathlib import Path

VAULT_PATH = Path(__file__).parent.parent
MCP_JSON = VAULT_PATH / ".mcp.json"
GRAPH_URL = "https://graph.facebook.com/v25.0"


def discover_instagram_account(page_id: str, page_token: str) -> dict:
    """Get Instagram Business Account ID linked to Facebook Page."""
    resp = requests.get(
        f"{GRAPH_URL}/{page_id}",
        params={
            "fields": "instagram_business_account,name",
            "access_token": page_token
        }
    )
    data = resp.json()

    if "error" in data:
        raise Exception(f"FB API error: {data['error'].get('message')}")

    ig = data.get("instagram_business_account")
    if not ig:
        raise Exception(
            "No Instagram Business Account connected to this Facebook Page.\n"
            "Fix: Go to Facebook Page Settings → Instagram → Connect Account\n"
            "Make sure it's a Business or Creator account."
        )

    ig_id = ig["id"]

    # Get Instagram profile details
    ig_resp = requests.get(
        f"{GRAPH_URL}/{ig_id}",
        params={
            "fields": "id,name,username,followers_count,media_count",
            "access_token": page_token
        }
    )
    ig_data = ig_resp.json()

    if "error" in ig_data:
        raise Exception(f"IG API error: {ig_data['error'].get('message')}")

    return {
        "ig_user_id": ig_id,
        "username": ig_data.get("username", "unknown"),
        "name": ig_data.get("name", ""),
        "followers": ig_data.get("followers_count", 0),
        "posts": ig_data.get("media_count", 0)
    }


def update_mcp_json(ig_user_id: str, page_token: str, page_id: str):
    """Update .mcp.json with Instagram credentials."""
    config = json.loads(MCP_JSON.read_text())
    config["mcpServers"]["instagram"]["env"] = {
        "VAULT_PATH": ".",
        "INSTAGRAM_BUSINESS_ACCOUNT_ID": ig_user_id,
        "INSTAGRAM_PAGE_TOKEN": page_token,
        "FACEBOOK_PAGE_ID": page_id
    }
    MCP_JSON.write_text(json.dumps(config, indent=2))
    print(".mcp.json updated with Instagram credentials!")


if __name__ == "__main__":
    print("Instagram Graph API Setup")
    print("=" * 40)

    config = json.loads(MCP_JSON.read_text())
    fb_env = config["mcpServers"]["facebook"]["env"]
    page_id = fb_env.get("FACEBOOK_PAGE_ID", "")
    page_token = fb_env.get("FACEBOOK_PAGE_TOKEN", "")

    if not page_id or not page_token:
        print("ERROR: FACEBOOK_PAGE_ID or FACEBOOK_PAGE_TOKEN not found in .mcp.json")
        print("Run: uv run python scripts/facebook_token_refresh.py first")
        exit(1)

    print(f"\nUsing Facebook Page ID: {page_id}")
    print("Discovering connected Instagram account...\n")

    try:
        ig_info = discover_instagram_account(page_id, page_token)

        print(f"Instagram Account Found!")
        print(f"  Username:  @{ig_info['username']}")
        print(f"  Name:      {ig_info['name']}")
        print(f"  IG ID:     {ig_info['ig_user_id']}")
        print(f"  Followers: {ig_info['followers']}")
        print(f"  Posts:     {ig_info['posts']}")

        update_mcp_json(ig_info["ig_user_id"], page_token, page_id)

        print("\nDone! Instagram MCP is ready.")
        print("Restart Claude Code to apply changes.")

    except Exception as e:
        print(f"\nERROR: {e}")
        exit(1)
