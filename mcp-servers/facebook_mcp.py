"""Facebook MCP Server - Gold Tier

Graph API based posting to Facebook Pages.
No Playwright needed - pure API approach like Twitter.

Tools:
  - post_to_facebook:          Post text to Facebook Page (HITL: create_fb_post_approval first)
  - post_with_image:           Post with image URL (HITL: create_fb_post_approval first)
  - get_facebook_summary:      Recent posts + page stats
  - get_session_status:        Check token validity and page info
  - get_page_insights:         Impressions, engagement, fans, views (last 7 days)
  - create_fb_post_approval:   HITL approval before posting
  - create_delete_approval:    HITL approval before deleting
  - delete_facebook_post:      Delete a post by ID (HITL: create_delete_approval first)
  - create_update_approval:    HITL approval before editing
  - update_facebook_post:      Edit a post found by content preview (HITL: create_update_approval first)

Setup:
  1. Add FACEBOOK_PAGE_ID, FACEBOOK_APP_ID, FACEBOOK_APP_SECRET, FACEBOOK_PAGE_TOKEN to .mcp.json
  2. To get long-lived token run: uv run python scripts/facebook_token_refresh.py
"""

import json
import os
import requests
from datetime import datetime
from pathlib import Path

from fastmcp import FastMCP

VAULT_PATH = Path(__file__).parent.parent
PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")
PAGE_TOKEN = os.getenv("FACEBOOK_PAGE_TOKEN")
APP_ID = os.getenv("FACEBOOK_APP_ID")
APP_SECRET = os.getenv("FACEBOOK_APP_SECRET")

GRAPH_URL = "https://graph.facebook.com/v25.0"
FB_POSTS_DIR = VAULT_PATH / "Facebook_Posts"

mcp = FastMCP("facebook-mcp")


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _log(action: str, detail: str):
    logs_dir = VAULT_PATH / "Logs"
    logs_dir.mkdir(exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = logs_dir / f"{today}.md"
    entry = f"- [{datetime.now().strftime('%H:%M:%S')}] **{action}**: {detail}\n"
    content = log_file.read_text(encoding="utf-8") if log_file.exists() else f"# Activity Log - {today}\n\n"
    log_file.write_text(content + entry, encoding="utf-8")


def _get_token() -> str:
    """Get current page token from env."""
    token = PAGE_TOKEN
    if not token:
        raise ValueError("FACEBOOK_PAGE_TOKEN not set in .mcp.json")
    return token


def _create_approval_file(filename: str, content_md: str) -> str:
    """Write an approval file to /Approvals/Pending/ and return the filename."""
    pending_dir = VAULT_PATH / "Approvals" / "Pending"
    pending_dir.mkdir(parents=True, exist_ok=True)
    (pending_dir / filename).write_text(content_md, encoding="utf-8")
    return filename


def _archive_post(filename_prefix: str, content: str, extra_frontmatter: str = "") -> Path:
    """Archive a published post to /Facebook_Posts/."""
    FB_POSTS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    preview = content[:40].replace("/", "-").replace("\\", "-")
    archive = FB_POSTS_DIR / f"{filename_prefix}_{ts}_{preview}.md"
    archive.write_text(
        f"---\nposted: {datetime.now().isoformat()}\nstatus: published\n{extra_frontmatter}---\n\n{content}\n",
        encoding="utf-8",
    )
    return archive


# ─── Read / Status Tools ──────────────────────────────────────────────────────

@mcp.tool()
def get_session_status() -> str:
    """Check if Facebook Graph API token is valid and return page info."""
    if not PAGE_ID or not PAGE_TOKEN:
        return "Facebook API: NOT CONFIGURED\nSet FACEBOOK_PAGE_ID and FACEBOOK_PAGE_TOKEN in .mcp.json"

    try:
        response = requests.get(
            f"{GRAPH_URL}/me",
            params={
                "fields": "id,name",
                "access_token": _get_token()
            }
        )
        data = response.json()

        if "error" in data:
            error = data["error"].get("message", "Unknown error")
            return f"Facebook API: TOKEN INVALID\nError: {error}"

        page_name = data.get("name", "Unknown")
        page_id = data.get("id", PAGE_ID)

        pending_dir = VAULT_PATH / "Approvals" / "Pending"
        pending_count = len(list(pending_dir.glob("FACEBOOK_*.md"))) if pending_dir.exists() else 0
        FB_POSTS_DIR.mkdir(exist_ok=True)
        posted_count = len(list(FB_POSTS_DIR.glob("FB_*.md")))

        return (
            f"Facebook API: ACTIVE\n"
            f"Page: {page_name} (ID: {page_id})\n"
            f"Auth: Graph API v25.0 Page Token\n\n"
            f"Stats:\n"
            f"  Pending approvals: {pending_count}\n"
            f"  Posts archived: {posted_count}"
        )

    except Exception as e:
        return f"Facebook API: ERROR\n{e}"


@mcp.tool()
def get_facebook_summary() -> str:
    """Get recent Facebook Page posts and engagement summary via Graph API."""
    if not PAGE_ID or not PAGE_TOKEN:
        return json.dumps({"error": "FACEBOOK_PAGE_ID or FACEBOOK_PAGE_TOKEN not set in .mcp.json"})

    try:
        # Get recent posts
        response = requests.get(
            f"{GRAPH_URL}/{PAGE_ID}/feed",
            params={
                "fields": "id,message,created_time,likes.summary(true),comments.summary(true)",
                "limit": 5,
                "access_token": _get_token()
            }
        )
        data = response.json()

        if "error" in data:
            error = data["error"].get("message", "Unknown error")
            _log("facebook_summary_error", error)
            return json.dumps({"error": error})

        posts = []
        for post in data.get("data", []):
            posts.append({
                "post_id": post.get("id", ""),
                "message": post.get("message", "")[:150],
                "created_time": post.get("created_time", ""),
                "likes": post.get("likes", {}).get("summary", {}).get("total_count", 0),
                "comments": post.get("comments", {}).get("summary", {}).get("total_count", 0)
            })

        # Get page info
        page_response = requests.get(
            f"{GRAPH_URL}/{PAGE_ID}",
            params={
                "fields": "name,fan_count,followers_count",
                "access_token": _get_token()
            }
        )
        page_info = page_response.json()

        _log("facebook_summary", f"Fetched {len(posts)} posts from {page_info.get('name', 'Page')}")
        return json.dumps({
            "platform": "Facebook",
            "page_name": page_info.get("name", ""),
            "fans": page_info.get("fan_count", 0),
            "followers": page_info.get("followers_count", 0),
            "recent_posts_count": len(posts),
            "posts": posts,
            "generated_at": datetime.now().isoformat()
        }, indent=2)

    except Exception as e:
        _log("facebook_error", str(e))
        return json.dumps({"error": str(e)})


@mcp.tool()
def get_page_insights() -> str:
    """Get Facebook Page insights: impressions, engagement, fans, views for the last 7 days."""
    if not PAGE_ID or not PAGE_TOKEN:
        return json.dumps({"error": "FACEBOOK_PAGE_ID or FACEBOOK_PAGE_TOKEN not set in .mcp.json"})

    metrics = [
        "page_impressions",
        "page_engaged_users",
        "page_views_total",
        "page_fan_adds_unique",
    ]

    try:
        response = requests.get(
            f"{GRAPH_URL}/{PAGE_ID}/insights",
            params={
                "metric": ",".join(metrics),
                "period": "day",
                "access_token": _get_token()
            }
        )
        data = response.json()

        if "error" in data:
            error = data["error"].get("message", "Unknown error")
            _log("facebook_insights_error", error)
            return json.dumps({"error": error})

        insights = {}
        for item in data.get("data", []):
            metric_name = item.get("name", "")
            values = item.get("values", [])
            # Take last 7 values (days)
            recent = values[-7:] if len(values) >= 7 else values
            insights[metric_name] = {
                "period": "day",
                "values": recent,
                "latest": recent[-1].get("value", 0) if recent else 0
            }

        _log("facebook_insights", f"Fetched {len(insights)} metrics for page {PAGE_ID}")
        return json.dumps({
            "platform": "Facebook",
            "page_id": PAGE_ID,
            "period": "last_7_days",
            "insights": insights,
            "generated_at": datetime.now().isoformat()
        }, indent=2)

    except Exception as e:
        _log("facebook_error", str(e))
        return json.dumps({"error": str(e)})


# ─── Approval Tools ────────────────────────────────────────────────────────────

@mcp.tool()
def create_fb_post_approval(content: str) -> str:
    """Create a Human-in-the-Loop approval request for a Facebook post. Always call this before post_to_facebook."""
    now = datetime.now()
    filename = f"FACEBOOK_POST_{now.strftime('%Y%m%d_%H%M%S')}.md"
    md = f"""---
type: approval_request
action: facebook_post
platform: facebook
page: Arishah AI Solution
created: {now.isoformat()}
status: pending
---

# Facebook Post — Approval Required

**Page:** Arishah AI Solution
**Created:** {now.strftime('%Y-%m-%d %H:%M')}

## Post Content
{content}

## To Approve
Move this file to `/Approvals/Approved/`

## To Reject
Move this file to `/Approvals/Rejected/`

---
*AI Employee — HITL Safety Gate*
"""
    _create_approval_file(filename, md)
    _log("facebook_approval_created", filename)
    return json.dumps({
        "success": True,
        "filename": filename,
        "message": "Move to /Approvals/Approved/ to post.",
        "page": "Arishah AI Solution"
    })


@mcp.tool()
def create_delete_approval(post_id: str, reason: str = "remove outdated content") -> str:
    """Create a Human-in-the-Loop approval request before deleting a Facebook post.

    ALWAYS use this before delete_facebook_post.

    Args:
        post_id: The Facebook post ID to delete
        reason: Why the post should be deleted
    """
    now = datetime.now()
    filename = f"FACEBOOK_DELETE_{now.strftime('%Y%m%d_%H%M%S')}.md"
    md = f"""---
type: approval_request
action: facebook_delete_post
platform: facebook
created: {now.isoformat()}
status: pending
post_id: {post_id}
---

# Facebook Post Deletion — Approval Required

**Post ID:** {post_id}
**Reason:** {reason}
**Created:** {now.strftime('%Y-%m-%d %H:%M')}

## Warning
This action is **irreversible**. The post will be permanently deleted from Facebook.

## Post URL
https://www.facebook.com/{post_id}

## To Approve
Move this file to `/Approvals/Approved/`

## To Reject
Move this file to `/Approvals/Rejected/`

---
*AI Employee — HITL Safety Gate*
"""
    _create_approval_file(filename, md)
    _log("facebook_delete_approval_created", f"Post ID: {post_id} | Reason: {reason}")
    return json.dumps({
        "success": True,
        "filename": filename,
        "message": "Move to /Approvals/Approved/ to delete.",
        "post_id": post_id,
        "reason": reason
    })


@mcp.tool()
def create_update_approval(post_content_preview: str, new_content: str) -> str:
    """Create a Human-in-the-Loop approval request before editing a Facebook post.

    ALWAYS use this before update_facebook_post.

    Args:
        post_content_preview: First 60-80 characters of the existing post to identify it
        new_content: The full updated post text
    """
    now = datetime.now()
    filename = f"FACEBOOK_UPDATE_{now.strftime('%Y%m%d_%H%M%S')}.md"
    md = f"""---
type: approval_request
action: facebook_update_post
platform: facebook
created: {now.isoformat()}
status: pending
---

# Facebook Post Edit — Approval Required

**Created:** {now.strftime('%Y-%m-%d %H:%M')}

## Existing Post (preview)
> {post_content_preview}

## New Content
{new_content}

## To Approve
Move this file to `/Approvals/Approved/`

## To Reject
Move this file to `/Approvals/Rejected/`

---
*AI Employee — HITL Safety Gate*
"""
    _create_approval_file(filename, md)
    _log("facebook_update_approval_created", f"Preview: {post_content_preview[:60]}")
    return json.dumps({
        "success": True,
        "filename": filename,
        "message": "Move to /Approvals/Approved/ to update the post.",
        "preview": post_content_preview[:80]
    })


# ─── Action Tools ─────────────────────────────────────────────────────────────

@mcp.tool()
def post_to_facebook(content: str) -> str:
    """Post content to Facebook Page using Graph API. ALWAYS call create_fb_post_approval first."""
    if not PAGE_ID or not PAGE_TOKEN:
        return json.dumps({"success": False, "error": "FACEBOOK_PAGE_ID or FACEBOOK_PAGE_TOKEN not set in .mcp.json"})

    try:
        response = requests.post(
            f"{GRAPH_URL}/{PAGE_ID}/feed",
            data={
                "message": content,
                "access_token": _get_token()
            }
        )
        result = response.json()

        if "id" in result:
            post_id = result["id"]
            archive = _archive_post("FB", content, f"post_id: {post_id}\n")
            _log("facebook_post", f"Posted successfully. Post ID: {post_id} | Preview: {content[:80]}")
            return json.dumps({
                "success": True,
                "post_id": post_id,
                "message": "Posted to Facebook Page successfully",
                "preview": content[:100],
                "url": f"https://www.facebook.com/{post_id}",
                "archived_to": archive.name
            })
        else:
            error = result.get("error", {}).get("message", "Unknown error")
            _log("facebook_error", error)
            return json.dumps({"success": False, "error": error})

    except Exception as e:
        _log("facebook_error", str(e))
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def post_with_image(content: str, image_url: str) -> str:
    """Post content with an image to Facebook Page. ALWAYS call create_fb_post_approval first.

    Args:
        content: The post caption/message text
        image_url: Public URL of the image to attach
    """
    if not PAGE_ID or not PAGE_TOKEN:
        return json.dumps({"success": False, "error": "FACEBOOK_PAGE_ID or FACEBOOK_PAGE_TOKEN not set in .mcp.json"})

    try:
        # Upload photo with caption via /photos endpoint
        response = requests.post(
            f"{GRAPH_URL}/{PAGE_ID}/photos",
            data={
                "url": image_url,
                "caption": content,
                "access_token": _get_token()
            }
        )
        result = response.json()

        if "post_id" in result or "id" in result:
            post_id = result.get("post_id", result.get("id", ""))
            archive = _archive_post("FB_IMG", content, f"post_id: {post_id}\nimage_url: {image_url}\n")
            _log("facebook_post_with_image", f"Photo posted. Post ID: {post_id} | Image: {image_url[:60]}")
            return json.dumps({
                "success": True,
                "post_id": post_id,
                "message": "Photo posted to Facebook Page successfully",
                "preview": content[:100],
                "image_url": image_url,
                "url": f"https://www.facebook.com/{post_id}",
                "archived_to": archive.name
            })
        else:
            error = result.get("error", {}).get("message", "Unknown error")
            _log("facebook_error", error)
            return json.dumps({"success": False, "error": error})

    except Exception as e:
        _log("facebook_error", str(e))
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def delete_facebook_post(post_id: str) -> str:
    """Delete a Facebook post by its ID. ALWAYS call create_delete_approval first.

    Args:
        post_id: The Facebook post ID to delete (e.g. '123456789_987654321')
    """
    if not PAGE_TOKEN:
        return json.dumps({"success": False, "error": "FACEBOOK_PAGE_TOKEN not set in .mcp.json"})

    try:
        response = requests.delete(
            f"{GRAPH_URL}/{post_id}",
            params={"access_token": _get_token()}
        )
        result = response.json()

        if result.get("success") is True:
            _log("facebook_post_deleted", f"Post ID: {post_id}")
            # Mark archived post as deleted if it exists
            FB_POSTS_DIR.mkdir(exist_ok=True)
            for archived in FB_POSTS_DIR.glob("FB_*.md"):
                try:
                    text = archived.read_text(encoding="utf-8")
                    if post_id in text:
                        archived.write_text(
                            text + f"\n\n---\n**DELETED:** {datetime.now().isoformat()}\n",
                            encoding="utf-8",
                        )
                        break
                except Exception:
                    pass
            return json.dumps({
                "success": True,
                "message": "Facebook post deleted successfully.",
                "post_id": post_id
            })
        else:
            error = result.get("error", {}).get("message", "Unknown error")
            _log("facebook_delete_error", f"Post ID: {post_id} | Error: {error}")
            return json.dumps({"success": False, "error": error, "post_id": post_id})

    except Exception as e:
        _log("facebook_delete_error", str(e))
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def update_facebook_post(post_content_preview: str, new_content: str) -> str:
    """Edit an existing Facebook post found by content preview. ALWAYS call create_update_approval first.

    Finds the post via get_facebook_summary() matching the preview, then calls the Graph API to update.

    Args:
        post_content_preview: First 60-80 characters of the existing post to identify it
        new_content: The full updated post text
    """
    if not PAGE_ID or not PAGE_TOKEN:
        return json.dumps({"success": False, "error": "FACEBOOK_PAGE_ID or FACEBOOK_PAGE_TOKEN not set in .mcp.json"})

    try:
        # Find the post ID by fetching recent posts and matching preview
        response = requests.get(
            f"{GRAPH_URL}/{PAGE_ID}/feed",
            params={
                "fields": "id,message",
                "limit": 20,
                "access_token": _get_token()
            }
        )
        data = response.json()

        if "error" in data:
            error = data["error"].get("message", "Unknown error")
            return json.dumps({"success": False, "error": error})

        target_id = None
        preview_lower = post_content_preview.lower()[:60]
        for post in data.get("data", []):
            message = post.get("message", "").lower()
            if preview_lower in message:
                target_id = post["id"]
                break

        if not target_id:
            return json.dumps({
                "success": False,
                "error": f"Could not find a post matching preview: '{post_content_preview[:60]}'. Check the preview text."
            })

        # Update the post via Graph API
        update_response = requests.post(
            f"{GRAPH_URL}/{target_id}",
            data={
                "message": new_content,
                "access_token": _get_token()
            }
        )
        update_result = update_response.json()

        if update_result.get("success") is True:
            _log("facebook_post_updated", f"Post ID: {target_id} | Preview: {post_content_preview[:60]}")
            # Update archive if exists
            FB_POSTS_DIR.mkdir(exist_ok=True)
            for archived in FB_POSTS_DIR.glob("FB_*.md"):
                try:
                    text = archived.read_text(encoding="utf-8")
                    if target_id in text:
                        archived.write_text(
                            text + f"\n\n---\n**EDITED:** {datetime.now().isoformat()}\n\n{new_content}\n",
                            encoding="utf-8",
                        )
                        break
                except Exception:
                    pass
            return json.dumps({
                "success": True,
                "message": "Facebook post updated successfully.",
                "post_id": target_id,
                "new_preview": new_content[:100]
            })
        else:
            error = update_result.get("error", {}).get("message", "Unknown error")
            _log("facebook_update_error", f"Post ID: {target_id} | Error: {error}")
            return json.dumps({"success": False, "error": error, "post_id": target_id})

    except Exception as e:
        _log("facebook_update_error", str(e))
        return json.dumps({"success": False, "error": str(e)})


if __name__ == "__main__":
    mcp.run(transport="stdio")
