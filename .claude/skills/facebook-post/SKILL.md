# Skill: /facebook-post

Generate and post business content to Facebook with HITL approval.
Uses Graph API directly — no Playwright, no session files needed.

## When to use
- User types `/facebook-post`
- Scheduled social media posting trigger detected
- User asks to post, update, or delete a Facebook post

## Available MCP Tools

| Tool | Description |
|------|-------------|
| `get_session_status` | Check token validity and page info |
| `get_facebook_summary` | Recent posts with likes/comments + page fan count |
| `get_page_insights` | Impressions, engagement, fans, views (last 7 days) |
| `create_fb_post_approval` | HITL gate — create before posting |
| `post_to_facebook` | Post text to Facebook Page (after approval) |
| `post_with_image` | Post with image URL (after approval) |
| `create_update_approval` | HITL gate — create before editing a post |
| `update_facebook_post` | Edit existing post found by content preview (after approval) |
| `create_delete_approval` | HITL gate — create before deleting a post |
| `delete_facebook_post` | Delete post by ID (after approval) |

## Steps: Post New Content

1. **Read business context** from `Company_Handbook.md` and `Dashboard.md`

2. **Generate post content** relevant to business:
   - Professional and engaging tone
   - Include relevant hashtags
   - No character limit on Facebook

3. **Create approval request** using `create_fb_post_approval`:
   - Saves to `/Approvals/Pending/FACEBOOK_POST_*.md`

4. **Notify user** that post is staged and awaiting approval

5. **After approval** (human moves file to `/Approvals/Approved/`):
   - Call `post_to_facebook(content)` for text-only posts
   - Call `post_with_image(content, image_url)` for image posts
   - Both archive the post to `/Facebook_Posts/FB_*.md`

6. **Log the action** in `/Logs/YYYY-MM-DD.md`

## Steps: Update Existing Post

1. Call `get_facebook_summary` to identify the post and note its preview text
2. Call `create_update_approval(post_content_preview, new_content)` → saves to `/Approvals/Pending/FACEBOOK_UPDATE_*.md`
3. After human approves → call `update_facebook_post(post_content_preview, new_content)`

## Steps: Delete a Post

1. Call `get_facebook_summary` to get the post ID
2. Call `create_delete_approval(post_id, reason)` → saves to `/Approvals/Pending/FACEBOOK_DELETE_*.md`
3. After human approves → call `delete_facebook_post(post_id)`

## HITL Rules
- NEVER post, update, or delete directly without approval
- Always create the appropriate approval request first
- Human moves file to `/Approvals/Approved/` to trigger action
- Human moves file to `/Approvals/Rejected/` to cancel

## Archive
- All published posts archived to `/Facebook_Posts/FB_{timestamp}_{preview}.md`
- Image posts archived as `/Facebook_Posts/FB_IMG_{timestamp}_{preview}.md`

## Setup
No browser session needed. Configure once in `.mcp.json`:
```json
"env": {
  "FACEBOOK_PAGE_ID": "your_page_id",
  "FACEBOOK_PAGE_TOKEN": "your_long_lived_token"
}
```
To refresh long-lived token:
```
uv run python scripts/facebook_token_refresh.py
```
