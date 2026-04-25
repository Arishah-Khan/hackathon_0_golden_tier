"""Twitter (X) MCP Server - Gold Tier

Official Twitter API v2 via tweepy (no Playwright, no account ban risk).

Tools:
  - post_tweet:               Post a single tweet (≤280 chars)
  - create_tweet_approval:    HITL approval before posting
  - create_thread_approval:   HITL approval before thread
  - post_thread:              Post a multi-tweet thread
  - reply_to_tweet:           Reply to a tweet URL
  - create_reply_approval:    HITL approval before replying
  - delete_tweet:             Delete a tweet by URL
  - create_delete_approval:   HITL approval before deleting
  - get_twitter_summary:      Recent tweets from your own account
  - get_profile_stats:        Followers, following, tweet count
  - get_session_status:       Check if API credentials are valid

Setup:
  1. Go to developer.twitter.com → Create Project + App
  2. Enable "Read and Write" permissions
  3. Generate API Key, API Secret, Access Token, Access Token Secret
  4. Add to .mcp.json env: TWITTER_API_KEY, TWITTER_API_SECRET,
     TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET, TWITTER_BEARER_TOKEN
  5. Test: uv run python scripts/twitter_setup.py
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path

import tweepy
from fastmcp import FastMCP

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TwitterMCP")

VAULT_PATH = Path(os.getenv("VAULT_PATH", ".")).resolve()
TWITTER_POSTS_DIR = VAULT_PATH / "Twitter_Posts"

mcp = FastMCP("twitter-mcp")


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _log(action: str, detail: str):
    logs_dir = VAULT_PATH / "Logs"
    logs_dir.mkdir(exist_ok=True)
    now = datetime.now()
    log_file = logs_dir / f"{now.strftime('%Y-%m-%d')}.md"
    entry = f"- [{now.strftime('%H:%M:%S')}] **{action}**: {detail}\n"
    content = log_file.read_text(encoding="utf-8") if log_file.exists() else f"# Activity Log - {now.strftime('%Y-%m-%d')}\n\n"
    log_file.write_text(content + entry, encoding="utf-8")


def _get_client() -> tweepy.Client:
    """Build tweepy v2 client from env vars."""
    api_key = os.getenv("TWITTER_API_KEY")
    api_secret = os.getenv("TWITTER_API_SECRET")
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    access_token_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")

    if not all([api_key, api_secret, access_token, access_token_secret]):
        raise RuntimeError(
            "Twitter API credentials missing. Set these env vars in .mcp.json:\n"
            "  TWITTER_API_KEY, TWITTER_API_SECRET,\n"
            "  TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET,\n"
            "  TWITTER_BEARER_TOKEN"
        )

    return tweepy.Client(
        bearer_token=bearer_token,
        consumer_key=api_key,
        consumer_secret=api_secret,
        access_token=access_token,
        access_token_secret=access_token_secret,
        wait_on_rate_limit=True,
    )


def _extract_tweet_id(tweet_url: str) -> str:
    """Extract tweet ID from a URL like https://x.com/user/status/1234567890."""
    if "/status/" not in tweet_url:
        raise ValueError(f"Invalid tweet URL (no /status/): {tweet_url}")
    return tweet_url.split("/status/")[-1].split("?")[0].strip()


def _create_approval_file(action: str, filename_prefix: str, content_md: str) -> str:
    pending_dir = VAULT_PATH / "Approvals" / "Pending"
    pending_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    filename = f"{filename_prefix}_{now.strftime('%Y%m%d_%H%M%S')}.md"
    (pending_dir / filename).write_text(content_md, encoding="utf-8")
    _log(f"{action}_approval_created", filename)
    return filename


def _archive_tweet(filename_prefix: str, content: str, extra_frontmatter: str = "") -> Path:
    TWITTER_POSTS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive = TWITTER_POSTS_DIR / f"{filename_prefix}_{ts}.md"
    archive.write_text(
        f"---\nposted: {datetime.now().isoformat()}\nstatus: published\n{extra_frontmatter}---\n\n{content}\n",
        encoding="utf-8",
    )
    return archive


# ─── Approval Tools (no API calls, just file creation) ────────────────────────

@mcp.tool()
def create_tweet_approval(content: str) -> str:
    """Create a Human-in-the-Loop approval request before posting a tweet. Always call this before post_tweet.

    Args:
        content: The tweet text (max 280 characters)
    """
    if len(content) > 280:
        return json.dumps({"error": f"Tweet too long ({len(content)} chars). Max 280."})

    now = datetime.now()
    md = f"""---
type: approval_request
action: tweet
platform: twitter
created: {now.isoformat()}
status: pending
char_count: {len(content)}
---

# Tweet Approval Required

**Characters:** {len(content)}/280
**Created:** {now.strftime('%Y-%m-%d %H:%M')}

## Tweet Content
> {content}

## Instructions
**To Approve:** Move this file to `/Approvals/Approved/`
**To Reject:** Move this file to `/Approvals/Rejected/`

---
*AI Employee - HITL Safety Gate*
"""
    filename = _create_approval_file("tweet", "TWITTER_POST", md)
    return json.dumps({
        "success": True,
        "filename": filename,
        "message": "Move to /Approvals/Approved/ to post.",
        "char_count": len(content),
    })


@mcp.tool()
def create_thread_approval(tweets: list) -> str:
    """Create a Human-in-the-Loop approval request before posting a thread.

    Args:
        tweets: List of tweet strings (each ≤280 chars)
    """
    errors = [f"Tweet {i+1} too long ({len(t)} chars)." for i, t in enumerate(tweets) if len(t) > 280]
    if errors:
        return json.dumps({"error": " | ".join(errors)})

    now = datetime.now()
    thread_preview = "\n".join(f"**{i+1}.** {t}" for i, t in enumerate(tweets))
    md = f"""---
type: approval_request
action: twitter_thread
platform: twitter
created: {now.isoformat()}
status: pending
tweet_count: {len(tweets)}
---

# Twitter Thread Approval Required

**Tweets:** {len(tweets)}
**Created:** {now.strftime('%Y-%m-%d %H:%M')}

## Thread Content
{thread_preview}

## Instructions
**To Approve:** Move this file to `/Approvals/Approved/`
**To Reject:** Move this file to `/Approvals/Rejected/`

---
*AI Employee - HITL Safety Gate*
"""
    filename = _create_approval_file("thread", "TWITTER_THREAD", md)
    return json.dumps({
        "success": True,
        "filename": filename,
        "message": "Move to /Approvals/Approved/ to post thread.",
        "tweet_count": len(tweets),
    })


@mcp.tool()
def create_reply_approval(tweet_url: str, reply_content: str) -> str:
    """Create a Human-in-the-Loop approval request before replying to a tweet.

    Args:
        tweet_url: Full URL of the tweet to reply to
        reply_content: Your reply text (max 280 chars)
    """
    if len(reply_content) > 280:
        return json.dumps({"error": f"Reply too long ({len(reply_content)} chars). Max 280."})

    now = datetime.now()
    md = f"""---
type: approval_request
action: twitter_reply
platform: twitter
created: {now.isoformat()}
status: pending
tweet_url: {tweet_url}
char_count: {len(reply_content)}
---

# Twitter Reply Approval Required

**Replying to:** {tweet_url}
**Characters:** {len(reply_content)}/280
**Created:** {now.strftime('%Y-%m-%d %H:%M')}

## Reply Content
> {reply_content}

## Instructions
**To Approve:** Move this file to `/Approvals/Approved/`
**To Reject:** Move this file to `/Approvals/Rejected/`

---
*AI Employee - HITL Safety Gate*
"""
    filename = _create_approval_file("reply", "TWITTER_REPLY", md)
    return json.dumps({
        "success": True,
        "filename": filename,
        "message": "Move to /Approvals/Approved/ to post reply.",
    })


@mcp.tool()
def create_delete_approval(tweet_url: str, reason: str = "remove outdated tweet") -> str:
    """Create a Human-in-the-Loop approval request before deleting a tweet.

    Args:
        tweet_url: Full URL of the tweet to delete
        reason: Why this tweet should be deleted
    """
    now = datetime.now()
    md = f"""---
type: approval_request
action: twitter_delete
platform: twitter
created: {now.isoformat()}
status: pending
tweet_url: {tweet_url}
---

# Tweet Deletion Approval Required

**Tweet URL:** {tweet_url}
**Reason:** {reason}
**Created:** {now.strftime('%Y-%m-%d %H:%M')}

## Warning
This action is **irreversible**. The tweet will be permanently deleted.

## Instructions
**To Approve:** Move this file to `/Approvals/Approved/`
**To Reject:** Move this file to `/Approvals/Rejected/`

---
*AI Employee - HITL Safety Gate*
"""
    filename = _create_approval_file("delete", "TWITTER_DELETE", md)
    return json.dumps({
        "success": True,
        "filename": filename,
        "message": "Move to /Approvals/Approved/ to delete tweet.",
    })


# ─── Action Tools (Twitter API v2 via tweepy) ─────────────────────────────────

@mcp.tool()
def post_tweet(content: str) -> str:
    """Post a tweet to Twitter/X (max 280 chars). ALWAYS call create_tweet_approval first.

    Args:
        content: The tweet text to post
    """
    if len(content) > 280:
        return json.dumps({"success": False, "error": f"Tweet too long ({len(content)} chars). Max 280."})

    try:
        client = _get_client()
        response = client.create_tweet(text=content)
        tweet_id = response.data["id"]
        tweet_url = f"https://x.com/i/status/{tweet_id}"

        _archive_tweet("POSTED", content, f"tweet_id: {tweet_id}\ntweet_url: {tweet_url}\n")
        _log("tweet_posted", f"{content[:80]} | URL: {tweet_url}")

        return json.dumps({
            "success": True,
            "message": "Tweet posted successfully!",
            "tweet_id": tweet_id,
            "tweet_url": tweet_url,
            "content": content,
            "char_count": len(content),
        })

    except tweepy.TweepyException as e:
        _log("tweet_error", str(e)[:120])
        return json.dumps({"success": False, "error": f"Twitter API error: {e}"})
    except Exception as e:
        _log("tweet_error", str(e)[:120])
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def post_thread(tweets: list) -> str:
    """Post a multi-tweet thread. ALWAYS call create_thread_approval first.

    Args:
        tweets: List of tweet strings (each ≤280 chars), in order
    """
    if not tweets:
        return json.dumps({"success": False, "error": "No tweets provided."})

    errors = [f"Tweet {i+1} too long ({len(t)} chars)." for i, t in enumerate(tweets) if len(t) > 280]
    if errors:
        return json.dumps({"success": False, "error": " | ".join(errors)})

    try:
        client = _get_client()
        posted_ids = []
        prev_id = None

        for tweet_text in tweets:
            if prev_id:
                resp = client.create_tweet(
                    text=tweet_text,
                    reply={"in_reply_to_tweet_id": str(prev_id)},
                )
            else:
                resp = client.create_tweet(text=tweet_text)
            prev_id = resp.data["id"]
            posted_ids.append(str(prev_id))

        thread_url = f"https://x.com/i/status/{posted_ids[0]}"
        thread_content = "\n\n".join(f"**{i+1}.** {t}" for i, t in enumerate(tweets))
        _archive_tweet(
            "THREAD", thread_content,
            f"type: thread\ntweet_count: {len(tweets)}\nfirst_tweet_url: {thread_url}\n"
        )
        _log("thread_posted", f"{len(tweets)} tweets | {tweets[0][:60]}")

        return json.dumps({
            "success": True,
            "message": f"Thread posted! {len(tweets)} tweets.",
            "tweet_count": len(tweets),
            "thread_url": thread_url,
            "tweet_ids": posted_ids,
        })

    except tweepy.TweepyException as e:
        _log("thread_error", str(e)[:120])
        return json.dumps({"success": False, "error": f"Twitter API error: {e}"})
    except Exception as e:
        _log("thread_error", str(e)[:120])
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def reply_to_tweet(tweet_url: str, reply_content: str) -> str:
    """Reply to a specific tweet. ALWAYS call create_reply_approval first.

    Args:
        tweet_url: Full URL of the tweet to reply to (e.g. https://x.com/user/status/123)
        reply_content: Your reply text (max 280 chars)
    """
    if len(reply_content) > 280:
        return json.dumps({"success": False, "error": f"Reply too long ({len(reply_content)} chars). Max 280."})

    try:
        tweet_id = _extract_tweet_id(tweet_url)
        client = _get_client()
        response = client.create_tweet(
            text=reply_content,
            reply={"in_reply_to_tweet_id": tweet_id},
        )
        reply_id = response.data["id"]
        reply_url = f"https://x.com/i/status/{reply_id}"

        _log("tweet_reply_posted", f"Reply to {tweet_url}: {reply_content[:60]}")
        return json.dumps({
            "success": True,
            "message": "Reply posted successfully!",
            "replied_to": tweet_url,
            "reply_id": reply_id,
            "reply_url": reply_url,
            "reply": reply_content,
        })

    except tweepy.TweepyException as e:
        _log("reply_error", str(e)[:120])
        return json.dumps({"success": False, "error": f"Twitter API error: {e}"})
    except Exception as e:
        _log("reply_error", str(e)[:120])
        return json.dumps({"success": False, "error": str(e)})


@mcp.tool()
def delete_tweet(tweet_url: str) -> str:
    """Delete a tweet by its URL. ALWAYS call create_delete_approval first.

    Args:
        tweet_url: Full URL of the tweet to delete
    """
    try:
        tweet_id = _extract_tweet_id(tweet_url)
        client = _get_client()
        response = client.delete_tweet(id=tweet_id)

        deleted = response.data.get("deleted", True)
        _log("tweet_deleted", f"ID: {tweet_id} | URL: {tweet_url}")
        return json.dumps({
            "success": deleted,
            "message": "Tweet deleted successfully!" if deleted else "Delete may have failed.",
            "tweet_id": tweet_id,
            "tweet_url": tweet_url,
        })

    except tweepy.TweepyException as e:
        _log("delete_error", str(e)[:120])
        return json.dumps({"success": False, "error": f"Twitter API error: {e}"})
    except Exception as e:
        _log("delete_error", str(e)[:120])
        return json.dumps({"success": False, "error": str(e)})


# ─── Read Tools ────────────────────────────────────────────────────────────────

@mcp.tool()
def get_twitter_summary() -> str:
    """Get recent tweets from your own account and generate an activity summary."""
    try:
        client = _get_client()
        me = client.get_me()
        user_id = me.data.id

        tweets = []
        note = None
        try:
            result = client.get_users_tweets(
                id=user_id,
                max_results=10,
                tweet_fields=["text", "created_at", "public_metrics"],
            )
            if result.data:
                for t in result.data:
                    entry = {"id": str(t.id), "content": t.text[:200]}
                    if hasattr(t, "public_metrics") and t.public_metrics:
                        entry["likes"] = t.public_metrics.get("like_count", 0)
                        entry["retweets"] = t.public_metrics.get("retweet_count", 0)
                    if hasattr(t, "created_at") and t.created_at:
                        entry["created_at"] = t.created_at.isoformat()
                    tweets.append(entry)
        except Exception:
            note = "Timeline read requires Twitter API paid tier. Showing vault archive instead."
            TWITTER_POSTS_DIR.mkdir(exist_ok=True)
            for f in sorted(TWITTER_POSTS_DIR.glob("POSTED_*.md"), reverse=True)[:10]:
                tweets.append({"source": "vault_archive", "content": f.read_text(encoding="utf-8")[:200]})

        _log("twitter_summary", f"Fetched {len(tweets)} tweets")
        result_data = {
            "platform": "Twitter/X",
            "tweet_count": len(tweets),
            "tweets": tweets,
            "generated_at": datetime.now().isoformat(),
        }
        if note:
            result_data["note"] = note
        return json.dumps(result_data, indent=2)

    except tweepy.TweepyException as e:
        return json.dumps({"error": f"Twitter API error: {e}"})
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def get_profile_stats() -> str:
    """Get Twitter/X profile stats: followers, following, tweet count, display name, username."""
    try:
        client = _get_client()
        me = client.get_me(user_fields=["public_metrics", "name", "username", "description"])

        metrics = {}
        if hasattr(me.data, "public_metrics") and me.data.public_metrics:
            metrics = {
                "followers": me.data.public_metrics.get("followers_count"),
                "following": me.data.public_metrics.get("following_count"),
                "tweets": me.data.public_metrics.get("tweet_count"),
                "listed": me.data.public_metrics.get("listed_count"),
            }

        pending_dir = VAULT_PATH / "Approvals" / "Pending"
        pending_count = len(list(pending_dir.glob("TWITTER_*.md"))) if pending_dir.exists() else 0
        TWITTER_POSTS_DIR.mkdir(exist_ok=True)
        posted_count = len(list(TWITTER_POSTS_DIR.glob("POSTED_*.md")))
        thread_count = len(list(TWITTER_POSTS_DIR.glob("THREAD_*.md")))

        _log("twitter_profile_stats", f"@{me.data.username}")
        return json.dumps({
            "platform": "Twitter/X",
            "profile": {
                "username": f"@{me.data.username}",
                "display_name": me.data.name,
                **metrics,
            },
            "vault_stats": {
                "pending_approvals": pending_count,
                "tweets_posted": posted_count,
                "threads_posted": thread_count,
            },
            "generated_at": datetime.now().isoformat(),
        }, indent=2)

    except tweepy.TweepyException as e:
        return json.dumps({"error": f"Twitter API error: {e}"})
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def get_session_status() -> str:
    """Check if Twitter/X API credentials are valid and ready for posting."""
    try:
        client = _get_client()
        me = client.get_me()

        pending_dir = VAULT_PATH / "Approvals" / "Pending"
        pending_count = len(list(pending_dir.glob("TWITTER_*.md"))) if pending_dir.exists() else 0
        TWITTER_POSTS_DIR.mkdir(exist_ok=True)
        posted_count = len(list(TWITTER_POSTS_DIR.glob("POSTED_*.md")))

        return (
            f"Twitter API: ACTIVE\n"
            f"Account: @{me.data.username} ({me.data.name})\n"
            f"Auth: OAuth 1.0a + tweepy v2 (no Playwright, no ban risk)\n\n"
            f"Stats:\n"
            f"  Pending approvals: {pending_count}\n"
            f"  Tweets posted via AI Employee: {posted_count}"
        )

    except RuntimeError as e:
        return f"Twitter API: NOT CONFIGURED\n{e}"
    except tweepy.TweepyException as e:
        return f"Twitter API: CREDENTIALS INVALID\nError: {e}\nCheck .mcp.json env vars."
    except Exception as e:
        return f"Twitter API: ERROR\n{e}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
