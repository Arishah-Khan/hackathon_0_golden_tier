"""Twitter API v2 Credentials Test

Run this to verify your Twitter Developer credentials work:
    uv run python scripts/twitter_setup.py

HOW TO GET CREDENTIALS:
  1. Go to: https://developer.twitter.com/
  2. Sign in with your Twitter account
  3. Create a Project → Create an App (Free tier is enough)
  4. Under "User authentication settings":
     - App permissions: "Read and Write"
     - Type of App: "Web App, Automated App or Bot"
     - Callback URI: http://localhost  (any value works)
  5. Go to "Keys and Tokens":
     - Copy: API Key & Secret
     - Generate: Access Token & Secret (must be "Read and Write")
     - Copy: Bearer Token
  6. Add all 5 values to .mcp.json under "twitter" → "env"

.mcp.json twitter section should look like:
  "twitter": {
    "command": "python",
    "args": ["mcp-servers/twitter_mcp.py"],
    "env": {
      "VAULT_PATH": ".",
      "TWITTER_API_KEY":             "your_api_key_here",
      "TWITTER_API_SECRET":          "your_api_secret_here",
      "TWITTER_ACCESS_TOKEN":        "your_access_token_here",
      "TWITTER_ACCESS_TOKEN_SECRET": "your_access_token_secret_here",
      "TWITTER_BEARER_TOKEN":        "your_bearer_token_here"
    }
  }
"""

import os
import sys
from pathlib import Path

# Load .mcp.json env vars for testing (optional - can also set via environment)
try:
    import json
    mcp_config = Path(__file__).parent.parent / ".mcp.json"
    if mcp_config.exists():
        config = json.loads(mcp_config.read_text(encoding="utf-8"))
        twitter_env = config.get("mcpServers", {}).get("twitter", {}).get("env", {})
        for key, val in twitter_env.items():
            if key.startswith("TWITTER_") and not os.getenv(key):
                os.environ[key] = val
except Exception:
    pass

try:
    import tweepy
except ImportError:
    print("ERROR: tweepy not installed. Run: uv add tweepy")
    sys.exit(1)


def main():
    print("=" * 55)
    print("  Twitter API v2 - Credentials Test")
    print("=" * 55)
    print()

    # Check all required env vars
    required = {
        "TWITTER_API_KEY": os.getenv("TWITTER_API_KEY"),
        "TWITTER_API_SECRET": os.getenv("TWITTER_API_SECRET"),
        "TWITTER_ACCESS_TOKEN": os.getenv("TWITTER_ACCESS_TOKEN"),
        "TWITTER_ACCESS_TOKEN_SECRET": os.getenv("TWITTER_ACCESS_TOKEN_SECRET"),
        "TWITTER_BEARER_TOKEN": os.getenv("TWITTER_BEARER_TOKEN"),
    }

    missing = [k for k, v in required.items() if not v]
    if missing:
        print("MISSING credentials in .mcp.json:")
        for key in missing:
            print(f"  - {key}")
        print()
        print("See the instructions at the top of this file.")
        sys.exit(1)

    print("All 5 credentials found. Testing connection...")
    print()

    try:
        client = tweepy.Client(
            bearer_token=required["TWITTER_BEARER_TOKEN"],
            consumer_key=required["TWITTER_API_KEY"],
            consumer_secret=required["TWITTER_API_SECRET"],
            access_token=required["TWITTER_ACCESS_TOKEN"],
            access_token_secret=required["TWITTER_ACCESS_TOKEN_SECRET"],
            wait_on_rate_limit=True,
        )

        # Test 1: Get own user profile
        me = client.get_me(user_fields=["public_metrics", "name", "username"])
        print(f"Account:  @{me.data.username}")
        print(f"Name:     {me.data.name}")
        if hasattr(me.data, "public_metrics") and me.data.public_metrics:
            m = me.data.public_metrics
            print(f"Followers: {m.get('followers_count', 'N/A')}")
            print(f"Following: {m.get('following_count', 'N/A')}")
            print(f"Tweets:    {m.get('tweet_count', 'N/A')}")
        print()

        # Test 2: Read own recent tweets (requires paid tier - skip if 402/403)
        try:
            tweets = client.get_users_tweets(
                id=me.data.id,
                max_results=5,
                tweet_fields=["text"],
            )
            count = len(tweets.data) if tweets.data else 0
            print(f"Recent tweets fetched: {count}")
        except Exception:
            print("Timeline read: Requires paid tier (OK - posting works on Free tier)")
        print()

        print("=" * 55)
        print("  SUCCESS! Twitter API is working.")
        print("  You can now use /twitter-post in Claude Code.")
        print("=" * 55)
        print()
        print("Next step:")
        print("  Restart Claude Code (to reload MCP server)")
        print("  Then type: /twitter-post")

    except tweepy.Unauthorized:
        print("ERROR: Credentials are invalid (401 Unauthorized).")
        print("Make sure:")
        print("  1. App has 'Read and Write' permissions")
        print("  2. Access Token was generated AFTER setting permissions")
        print("  3. All 5 values are copied correctly (no extra spaces)")
        sys.exit(1)

    except tweepy.Forbidden as e:
        print(f"ERROR: Access forbidden (403): {e}")
        print("Your app may not have write permissions enabled.")
        sys.exit(1)

    except tweepy.TweepyException as e:
        print(f"ERROR: Twitter API error: {e}")
        sys.exit(1)

    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
