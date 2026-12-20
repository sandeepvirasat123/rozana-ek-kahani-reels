# Rozana Ek Kahani — automatic daily reels (Facebook + Instagram)

Runs on GitHub Actions (free). Stories are written by a daily Claude scheduled task that puts them in `queue/`; if no queued story is there, Gemini (free key) writes one, so posting never stops. Each reel is also shared as a Facebook + Instagram **Story**.

**Every day (IST)**
| time | what happens |
|---|---|
| 05:00 | *Daily reels* workflow: Gemini writes a new 4-part story (alternating realistic / true story), the engine renders 4 reels, saves them as a GitHub Release `reels-DATE` |
| 08:17 | Part 1 posted to your Facebook Page + Instagram (started by a Claude scheduled task; GitHub's own schedule is a backup about an hour later) |
| 12:17 | Part 2 |
| 16:17 | Part 3 |
| 19:17 | Part 4 |
| 21:30 | The 4 parts joined into one **full story video** → uploaded to YouTube (also saved in the day's Release) |

GitHub may start scheduled jobs 5–30 minutes late. That is normal.

---

## One-time setup (about 20 minutes)

### 1. Gemini key (writes the stories, free)
1. Open **aistudio.google.com/apikey** and sign in with Google.
2. **Create API key** → copy it.

### 2. Instagram must be a Professional account linked to the Facebook Page
Instagram app → Settings → *Account type and tools* → **Switch to professional account** (Creator or Business).
Then in the Facebook Page settings → **Linked accounts → Instagram → Connect**.

### 3. Meta app + Page token
1. Go to **developers.facebook.com** → *My Apps* → **Create App** → use case *Other* → type **Business** → create.
2. Open **developers.facebook.com/tools/explorer** (Graph API Explorer).
   - *Meta App*: choose your new app.
   - *User or Page*: **Get User Access Token**, tick these permissions:
     `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management`, `instagram_basic`, `instagram_content_publish`
   - **Generate Access Token** → log in → allow your Rozana Ek Kahani page and Instagram account.
3. Make it long-lived: click the **ⓘ** next to the token → **Open in Access Token Tool** → **Extend Access Token** → copy the new token.
4. Back in Graph API Explorer, paste that long token in the token box and run this GET query:
   `me/accounts?fields=id,name,access_token,instagram_business_account`
5. From the result for *Rozana Ek Kahani* copy:
   - `id` → **FB_PAGE_ID**
   - `access_token` → **FB_PAGE_TOKEN** (this page token does not expire)
   - `instagram_business_account.id` → **IG_USER_ID**

(Your app can stay in *Development* mode: you are its admin and the page owner, so it can post to your own page and Instagram.)

### 3b. YouTube (optional, for the full story video)
1. **console.cloud.google.com** → create a project → *APIs & Services → Library* → enable **YouTube Data API v3**.
2. *OAuth consent screen* → External → fill app name + your email → add yourself under **Test users**.
3. *Credentials → Create credentials → OAuth client ID* → type **Web application** → Authorized redirect URI: `https://developers.google.com/oauthplayground` → copy **Client ID** and **Client secret**.
4. Open **developers.google.com/oauthplayground** → ⚙ (top right) → tick *Use your own OAuth credentials* → paste ID + secret.
   In the scope box type `https://www.googleapis.com/auth/youtube.upload` → **Authorize APIs** → log in with the YouTube channel's Google account → **Exchange authorization code for tokens** → copy the **Refresh token**.
5. Secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
6. Important: YouTube keeps videos uploaded by a new (unaudited) API project **private**. Submit the free *YouTube API Services Audit* form (support.google.com/youtube/contact/yt_api_form) for your project. Until it is approved, open YouTube Studio and switch each video to Public yourself, or download `… Full Story.mp4` from the day's Release and upload it in the YouTube app.
   Tip: in the Google consent screen click **Publish app** (to Production) so the refresh token does not expire after 7 days.

### 3c. Instagram video link (needed because the main repo is private)
Instagram downloads each reel from a public link. A second, **empty public repo** holds the video for a few minutes and the workflow deletes it right after posting.
1. github.com/new → name `rozana-reels-media`, **Public**, tick *Add a README file* → Create.
2. github.com/settings/personal-access-tokens/new (fine-grained token) → name `reels media`, expiration: longest allowed → *Repository access: Only select repositories* → `rozana-reels-media` → *Permissions → Repository permissions → Contents: Read and write* → Generate → copy.
3. In **rozana-ek-kahani-reels** → Settings → Secrets → Actions → new secret `MEDIA_TOKEN` = that token.

### 4. Add the secrets to GitHub
Repo → **Settings → Secrets and variables → Actions → New repository secret**, add 4 secrets:
`GEMINI_API_KEY`, `FB_PAGE_ID`, `FB_PAGE_TOKEN`, `IG_USER_ID` (+ the 3 `YT_…` secrets for YouTube)

### 5. Test
1. Repo → **Actions → Daily reels (write + render) → Run workflow** (takes ~15 min). Check the new Release with 4 videos.
2. **Actions → Post reel to Facebook + Instagram → Run workflow**, part `1`, dry_run `1` (test only), then again with dry_run `0` to really post.

Done. From now on it runs every day by itself.

---

## Useful
- **Write a story yourself / with Claude**: put `part1.json … part4.json` + `captions.json` in `queue/ANY-NAME/`. The next morning uses it instead of Gemini.
- **Force story type**: Run *Daily reels* manually with `story_type` = `true` or `real`.
- **Turn off Stories**: add a repository *variable* `POST_STORIES` = `0`.
- **Change posting times**: edit the 4 `cron` lines in `.github/workflows/post-reels.yml` (times are UTC = IST − 5:30).
- **Add true-story topics**: edit `tools/true_topics.txt`.
- **If Gemini changes model names**: add a repository *variable* `GEMINI_MODEL` (e.g. `gemini-flash-latest`).
- **Token stopped working** (password change etc.): repeat step 3 and update `FB_PAGE_TOKEN`.
- **Cost**: GitHub gives 2,000 free Action minutes/month for private repos; this uses about 15 min/day ≈ 450/month.
- Engine docs: `STORY_FORMAT.md`. Render locally: `sh setup.sh && python3 engine/make.py stories/DATE/part1.json out`.
