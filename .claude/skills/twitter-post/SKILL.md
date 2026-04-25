# Skill: /twitter-post

Generate and post business content to Twitter/X with HITL approval.

## When to use
- User types `/twitter-post`
- User asks to tweet, post on X, create a thread, reply, or delete a tweet
- Scheduled Twitter posting trigger

## Available Twitter Actions

### 1. Post a Single Tweet
1. Read `Company_Handbook.md` and `Dashboard.md` for business context
2. Generate tweet (max 280 chars, 2-3 hashtags, professional + engaging)
3. Call `create_tweet_approval` MCP tool → saves to `/Approvals/Pending/TWITTER_POST_*.md`
4. Tell user to move file to `/Approvals/Approved/` to post
5. After approval → call `post_tweet` MCP tool
6. Log action in `/Logs/YYYY-MM-DD.md`

### 2. Post a Thread
1. Generate 3-7 connected tweets (each ≤280 chars)
2. Call `create_thread_approval` with list of tweets
3. After approval → call `post_thread` with the same list
4. Archived to `/Twitter_Posts/THREAD_*.md`

### 3. Reply to a Tweet
1. Get the tweet URL from user
2. Write a relevant reply (max 280 chars)
3. Call `create_reply_approval` with tweet_url + reply_content
4. After approval → call `reply_to_tweet`

### 4. Delete a Tweet
1. Get the tweet URL from user
2. Call `create_delete_approval` with tweet_url + reason
3. After approval → call `delete_tweet`

### 5. View Summary / Stats
- Call `get_twitter_summary` → recent timeline tweets
- Call `get_profile_stats` → followers, following, tweet count
- Call `get_session_status` → session health check

## HITL Rules
- NEVER post, reply, or delete without approval
- Always create approval request first
- Each tweet must be ≤ 280 characters

## Content Guidelines
- Professional but conversational tone
- 2-3 relevant hashtags
- Include call-to-action when appropriate
- Threads: first tweet = hook, last tweet = CTA
- Check `get_twitter_summary` before posting to avoid duplication

## Setup (First Time Only)
1. Go to developer.twitter.com → Create Project + App (Free tier)
2. Enable "Read and Write" permissions in User Auth Settings
3. Generate: API Key, API Secret, Access Token, Access Token Secret, Bearer Token
4. Add all 5 values to `.mcp.json` under `twitter → env`
5. Test: `uv run python scripts/twitter_setup.py`

## MCP Tools Reference
| Tool | Purpose |
|------|---------|
| `create_tweet_approval` | HITL gate before single tweet |
| `post_tweet` | Post after approval |
| `create_thread_approval` | HITL gate before thread |
| `post_thread` | Post thread after approval |
| `create_reply_approval` | HITL gate before reply |
| `reply_to_tweet` | Reply after approval |
| `create_delete_approval` | HITL gate before delete |
| `delete_tweet` | Delete after approval |
| `get_twitter_summary` | Read recent timeline |
| `get_profile_stats` | Followers/following/stats |
| `get_session_status` | Check session health |
