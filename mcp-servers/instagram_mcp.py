"""Instagram MCP Server - Gold Tier (Graph API)

Uses Instagram Graph API via Meta Business Suite.
No Playwright needed - pure API approach like Facebook MCP.

Requirements:
  - Instagram Business or Creator account connected to Facebook Page
  - INSTAGRAM_PAGE_TOKEN: same as Facebook Page Token
  - INSTAGRAM_BUSINESS_ACCOUNT_ID: run scripts/instagram_setup.py to discover

Setup:
  1. Refresh Facebook token:  uv run python scripts/facebook_token_refresh.py
  2. Discover IG Account ID:  uv run python scripts/instagram_setup.py
  3. Restart Claude Code

Posting:
  - Images require a PUBLIC image URL (not a local file path)
  - Two-step process: create container → publish
"""

import json
import os
import requests
from datetime import datetime
from pathlib import Path

from fastmcp import FastMCP

VAULT_PATH = Path(__file__).parent.parent
IG_USER_ID = os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID")
PAGE_TOKEN = os.getenv("INSTAGRAM_PAGE_TOKEN")
FB_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")          # optional: for auto-discovery

GRAPH_URL = "https://graph.facebook.com/v25.0"
IG_POSTS_DIR = VAULT_PATH / "Instagram_Posts"

mcp = FastMCP("instagram-mcp")


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _log(action: str, detail: str):
    logs_dir = VAULT_PATH / "Logs"
    logs_dir.mkdir(exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = logs_dir / f"{today}.md"
    entry = f"- [{datetime.now().strftime('%H:%M:%S')}] **{action}**: {detail}\n"
    content = log_file.read_text(encoding="utf-8") if log_file.exists() else f"# Activity Log - {today}\n\n"
    log_file.write_text(content + entry, encoding="utf-8")


def _token() -> str:
    if not PAGE_TOKEN:
        raise ValueError("INSTAGRAM_PAGE_TOKEN not set in .mcp.json")
    return PAGE_TOKEN


def _ig_user_id() -> str:
    """Return configured IG user ID, or auto-discover from FB page."""
    if IG_USER_ID:
        return IG_USER_ID
    if FB_PAGE_ID and PAGE_TOKEN:
        resp = requests.get(
            f"{GRAPH_URL}/{FB_PAGE_ID}",
            params={"fields": "instagram_business_account", "access_token": PAGE_TOKEN}
        )
        data = resp.json()
        ig = data.get("instagram_business_account", {})
        if ig.get("id"):
            return ig["id"]
    raise ValueError(
        "INSTAGRAM_BUSINESS_ACCOUNT_ID not set. "
        "Run: uv run python scripts/instagram_setup.py"
    )


def _create_approval_file(filename: str, content_md: str):
    pending_dir = VAULT_PATH / "Approvals" / "Pending"
    pending_dir.mkdir(parents=True, exist_ok=True)
    (pending_dir / filename).write_text(content_md, encoding="utf-8")


def _archive_post(prefix: str, caption: str, extra_fm: str = "") -> Path:
    IG_POSTS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    preview = caption[:40].replace("/", "-").replace("\\", "-")
    path = IG_POSTS_DIR / f"{prefix}_{ts}_{preview}.md"
    path.write_text(
        f"---\nposted: {datetime.now().isoformat()}\nstatus: published\n{extra_fm}---\n\n{caption}\n",
        encoding="utf-8"
    )
    return path


# ─── Status / Read Tools ──────────────────────────────────────────────────────

@mcp.tool()
def get_session_status() -> str:
    """Check if Instagram Graph API token is valid and return account info."""
    if not PAGE_TOKEN:
        return (
            "Instagram API: NOT CONFIGURED\n"
            "Set INSTAGRAM_PAGE_TOKEN and INSTAGRAM_BUSINESS_ACCOUNT_ID in .mcp.json\n"
            "Then run: uv run python scripts/instagram_setup.py"
        )
    try:
        ig_id = _ig_user_id()
        resp = requests.get(
            f"{GRAPH_URL}/{ig_id}",
            params={
                "fields": "id,name,username,followers_count,media_count,biography",
                "access_token": _token()
            }
        )
        data = resp.json()
        if "error" in data:
            return f"Instagram API: TOKEN INVALID\nError: {data['error'].get('message')}"

        pending_dir = VAULT_PATH / "Approvals" / "Pending"
        pending_count = len(list(pending_dir.glob("INSTAGRAM_*.md"))) if pending_dir.exists() else 0
        IG_POSTS_DIR.mkdir(exist_ok=True)
        posted_count = len(list(IG_POSTS_DIR.glob("IG_*.md")))

        return (
            f"Instagram API: ACTIVE\n"
            f"Account: @{data.get('username', 'unknown')} ({data.get('name', '')})\n"
            f"ID: {ig_id}\n"
            f"Followers: {data.get('followers_count', 'N/A')}\n"
            f"Posts: {data.get('media_count', 'N/A')}\n"
            f"Auth: Graph API v25.0 Page Token\n\n"
            f"Stats:\n"
            f"  Pending approvals: {pending_count}\n"
            f"  Posts archived: {posted_count}"
        )
    except Exception as e:
        return f"Instagram API: ERROR\n{e}"


@mcp.tool()
def get_instagram_summary() -> str:
    """Get Instagram profile stats and recent activity summary."""
    try:
        ig_id = _ig_user_id()

        # Profile
        profile_resp = requests.get(
            f"{GRAPH_URL}/{ig_id}",
            params={
                "fields": "id,name,username,biography,followers_count,follows_count,media_count,website",
                "access_token": _token()
            }
        )
        profile = profile_resp.json()

        if "error" in profile:
            _log("instagram_summary_error", profile["error"].get("message", ""))
            return json.dumps({"error": profile["error"].get("message")})

        # Recent media
        media_resp = requests.get(
            f"{GRAPH_URL}/{ig_id}/media",
            params={
                "fields": "id,caption,media_type,timestamp,like_count,comments_count,permalink",
                "limit": 5,
                "access_token": _token()
            }
        )
        media_data = media_resp.json()
        posts = []
        for item in media_data.get("data", []):
            posts.append({
                "id": item.get("id"),
                "type": item.get("media_type"),
                "caption": (item.get("caption") or "")[:120],
                "timestamp": item.get("timestamp"),
                "likes": item.get("like_count", 0),
                "comments": item.get("comments_count", 0),
                "url": item.get("permalink")
            })

        _log("instagram_summary", f"Fetched summary for @{profile.get('username', 'unknown')}")
        return json.dumps({
            "platform": "Instagram",
            "username": f"@{profile.get('username')}",
            "name": profile.get("name"),
            "bio": profile.get("biography"),
            "followers": profile.get("followers_count"),
            "following": profile.get("follows_count"),
            "total_posts": profile.get("media_count"),
            "website": profile.get("website"),
            "recent_posts": posts,
            "generated_at": datetime.now().isoformat()
        }, indent=2)

    except Exception as e:
        _log("instagram_error", str(e))
        return json.dumps({"error": str(e)})


# ─── Approval Tool ────────────────────────────────────────────────────────────

@mcp.tool()
def create_instagram_approval(content: str, image_path: str = "") -> str:
    """Create a Human-in-the-Loop approval request before posting to Instagram.
    Always call this before post_to_instagram.

    Note: image_path should be a PUBLIC URL (https://...) for Graph API posting.
    """
    now = datetime.now()
    filename = f"INSTAGRAM_POST_{now.strftime('%Y%m%d_%H%M%S')}.md"
    image_note = f"`{image_path}`" if image_path else "⚠️ Not provided (required for posting!)"
    md = f"""---
type: approval_request
action: instagram_post
platform: instagram
created: {now.isoformat()}
status: pending
image_url: {image_path or 'none'}
---

# Instagram Post — Approval Required

**Created:** {now.strftime('%Y-%m-%d %H:%M')}
**Image URL:** {image_note}

## Caption
{content}

## To Approve
Move this file to `/Approvals/Approved/`

## To Reject
Move this file to `/Approvals/Rejected/`

---
*AI Employee — HITL Safety Gate*
"""
    _create_approval_file(filename, md)
    _log("instagram_approval_created", filename)
    return json.dumps({
        "success": True,
        "filename": filename,
        "message": "Move to /Approvals/Approved/ to post.",
        "image_provided": bool(image_path)
    })


# ─── Post Tool ────────────────────────────────────────────────────────────────

@mcp.tool()
def post_to_instagram(content: str, image_path: str) -> str:
    """Post an image with caption to Instagram via Graph API.
    ALWAYS call create_instagram_approval first.

    Args:
        content: Caption text for the post
        image_path: PUBLIC image URL (https://...) — local files not supported via API
    """
    if not PAGE_TOKEN:
        return json.dumps({"success": False, "error": "INSTAGRAM_PAGE_TOKEN not set in .mcp.json"})

    if not image_path.startswith("http"):
        return json.dumps({
            "success": False,
            "error": (
                "Graph API requires a PUBLIC image URL (https://...). "
                "Local file paths are not supported. "
                "Upload the image to Imgur, Cloudinary, or any public host first."
            )
        })

    try:
        ig_id = _ig_user_id()

        # Step 1: Create media container
        container_resp = requests.post(
            f"{GRAPH_URL}/{ig_id}/media",
            data={
                "image_url": image_path,
                "caption": content,
                "access_token": _token()
            }
        )
        container = container_resp.json()

        if "error" in container:
            error_msg = container["error"].get("message", "Unknown error")
            _log("instagram_container_error", error_msg)
            return json.dumps({"success": False, "error": error_msg, "step": "create_container"})

        creation_id = container.get("id")
        if not creation_id:
            return json.dumps({"success": False, "error": "No creation_id returned from container step"})

        # Step 2: Publish the container
        publish_resp = requests.post(
            f"{GRAPH_URL}/{ig_id}/media_publish",
            data={
                "creation_id": creation_id,
                "access_token": _token()
            }
        )
        publish = publish_resp.json()

        if "error" in publish:
            error_msg = publish["error"].get("message", "Unknown error")
            _log("instagram_publish_error", error_msg)
            return json.dumps({"success": False, "error": error_msg, "step": "publish"})

        media_id = publish.get("id", "")
        archive = _archive_post("IG", content, f"media_id: {media_id}\nimage_url: {image_path}\n")
        _log("instagram_post", f"Posted successfully. Media ID: {media_id} | Preview: {content[:80]}")

        return json.dumps({
            "success": True,
            "media_id": media_id,
            "message": "Posted to Instagram successfully",
            "preview": content[:100],
            "url": f"https://www.instagram.com/p/{media_id}/",
            "archived_to": archive.name
        })

    except Exception as e:
        _log("instagram_error", str(e))
        return json.dumps({"success": False, "error": str(e)})


if __name__ == "__main__":
    mcp.run(transport="stdio")
