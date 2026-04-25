# Skill: /instagram-post

Generate and post business content to Instagram with HITL approval.
Uses Instagram Graph API via Meta — no Playwright, no browser needed.

## When to use
- User types `/instagram-post`
- Scheduled Instagram post trigger
- User asks to post on Instagram

## Key Requirements
- Instagram REQUIRES an image — text-only posts not supported
- Image must be a PUBLIC URL (https://...) — local files not supported via API
- Free image hosts: postimages.org, imgur.com, imgbb.com

## Steps

1. **Read business context** from `Company_Handbook.md` and `Dashboard.md`

2. **Check session** using `get_session_status` MCP tool
   - Confirms Instagram account connected and token valid

3. **Generate caption**:
   - Engaging, visual-first writing
   - 5-10 relevant hashtags
   - Call-to-action
   - Keep under 300 chars for best engagement

4. **Ask user for image URL** if not provided
   - Must be a public https:// URL
   - Suggest: postimages.org or imgur.com to upload

5. **Create approval request** using `create_instagram_approval` MCP tool:
   - Include content (caption) and image_path (public URL)
   - Saves to `/Approvals/Pending/INSTAGRAM_POST_*.md`

6. **Notify user** — awaiting approval

7. **After approval** (user says "approve" or moves file to /Approved):
   - Execute `post_to_instagram(content, image_path)` MCP tool
   - Archives to `/Instagram_Posts/IG_*.md`

8. **Log the action** in `/Logs/YYYY-MM-DD.md`

## HITL Rules
- NEVER post without approval
- Image PUBLIC URL is REQUIRED — remind user if not provided
- Always create approval request before posting

## Setup (already done)
- INSTAGRAM_BUSINESS_ACCOUNT_ID: configured in .mcp.json
- INSTAGRAM_PAGE_TOKEN: configured in .mcp.json
- Run `uv run python scripts/instagram_setup.py` to reconfigure

## Notes
- Best posting times: 9am-11am, 12pm-2pm, 5pm-7pm
- Use `get_instagram_summary` to check account stats before posting
- Reels not supported — static image posts only
