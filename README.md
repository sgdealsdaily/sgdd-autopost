# SG Deals Daily — auto-poster

Every day, with nobody approving, this repo:

| Time (SGT) | What happens |
|---|---|
| 06:37 | **Find deals** – Claude searches the web for Food, Shopping, Travel and Fashion deals. A **second, independent Claude check** opens each deal's brand or bank page and rejects anything it can't confirm. The code then rejects anything expired, too long or missing a source. The four cards are rendered in the locked design, and you get a Telegram summary. |
| ~12:00 | Food is posted to Telegram, Instagram, Facebook and Threads |
| ~16:00 | Shopping is posted |
| ~19:00 | Travel is posted |
| ~20:00 | Fashion is posted |

**Safety rules built in**
- A category with fewer than **3 confirmed deals is skipped** that day; it is never padded.
- A deal is only used if the verifier confirms it is real, valid today, and has the right end date.
- Just before each post, expiry dates are checked again.
- Text that overflows the card drops that row automatically.
- You get a private Telegram message after every step: what was posted, skipped or failed.
- **Kill switch:** in the GitHub repo, go to Settings → Secrets and variables → Actions → Variables and set `AUTOPOST` = `off`.

GitHub's scheduler can run 5–30 minutes late at busy times. That's normal.

---

## One-time setup (~1 hour)

Keep a notes file open. You'll collect the values in **bold CAPITALS** and paste them into GitHub in step 6.

### 1. GitHub
1. Create a free account at github.com.
2. Create a new repository named `sgdd-autopost`. It must be **Public**, because Instagram and Threads have to download the images from a public link. Your keys stay private as secrets.
3. Upload all the files from this folder: **Add file → Upload files**, then drag in everything, including the `.github` folder. Don't upload `node_modules`.
4. Go to repo **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions**, and save.

### 2. Claude API (does the research)
1. Go to console.anthropic.com, sign up, open **Billing** and add credit.
2. Set a **monthly spend limit** under Settings → Limits. Something like US$40 is a sensible cap.
3. Make sure web search is allowed for your organisation in the console settings.
4. Under **API Keys**, create a key. This is **ANTHROPIC_API_KEY**.

Rough cost: about US$0.50–1.50 a day for 4 categories with two checks each. Your spend limit is the hard stop.

### 3. Telegram
1. In Telegram, open **@BotFather**, send `/newbot` and pick a name. The token it gives you is **TELEGRAM_BOT_TOKEN**.
2. Open your channel → Administrators → Add admin → choose your bot → allow **Post messages**.
3. **TELEGRAM_CHANNEL** = `@sgdealsdaily`.
4. Send any message to your new bot. Then open `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser and find `"chat":{"id":123456789`. That number is **TELEGRAM_ADMIN_CHAT_ID**, and it's where your status messages go.

### 4. Instagram + Facebook Page (Meta)
Before you start: your Instagram account must be a **Business/Creator** account **linked to your Facebook Page**.

1. Go to developers.facebook.com → My Apps → **Create app** → type **Business**.
2. In the app, add **Instagram** (choose the "with Facebook login" setup).
3. Open **Graph API Explorer** (Tools menu). Select your app, then **Get User Access Token** with these permissions:
   `pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic, instagram_content_publish, business_management`
4. Copy the token into **Access Token Debugger** (Tools) and press **Extend Access Token**. This gives you a long-lived user token.
5. In Graph API Explorer, paste the long-lived token and run `GET me/accounts`. Find your page in the results:
   - its `access_token` is **META_PAGE_TOKEN** (page tokens made this way don't expire)
   - its `id` is **FB_PAGE_ID**
6. Run `GET <FB_PAGE_ID>?fields=instagram_business_account`. The `id` inside is **IG_USER_ID**.

The app can stay in Development mode because you are only posting to your own accounts as the app admin.

### 5. Threads
1. In the same Meta app, add the **Threads API** use case with `threads_basic` and `threads_content_publish`.
2. Go to **App roles → Roles → Add Threads Tester** and add your Threads username. Then, in the Threads app, accept the invite under Settings → Account → Website permissions → Invites.
3. In the Threads use case settings, use the **User Token Generator** to make a token. To turn it into a 60-day token, open this URL with your values filled in:
   `https://graph.threads.net/access_token?grant_type=th_exchange_token&client_secret=<APP_SECRET>&access_token=<SHORT_TOKEN>`
   The result is **THREADS_TOKEN**. The App Secret is under App settings → Basic.
4. Open `https://graph.threads.net/v1.0/me?access_token=<THREADS_TOKEN>`. The `id` is **THREADS_USER_ID**.
5. Threads tokens expire after 60 days. The included monthly workflow renews it, but it needs **GH_PAT**:
   - On GitHub, go to Settings → Developer settings → Fine-grained tokens → Generate.
   - Choose "Only this repository" (sgdd-autopost).
   - Set Permissions → **Secrets: Read and write**.

### 6. Put everything into GitHub
Go to repo **Settings → Secrets and variables → Actions**.

**Secrets** (New repository secret, one per value):
`ANTHROPIC_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL, TELEGRAM_ADMIN_CHAT_ID, META_PAGE_TOKEN, FB_PAGE_ID, IG_USER_ID, THREADS_TOKEN, THREADS_USER_ID, GH_PAT`

**Variables** (Variables tab):
| Name | Value | Meaning |
|---|---|---|
| `AUTOPOST` | `on` | `off` = pause all posting |
| `PLATFORMS` | `telegram` at first, later `telegram,instagram,facebook,threads` | where to post |
| `CLAUDE_MODEL` | *(leave empty)* | defaults to `claude-sonnet-5-5` |

### 7. Test before going live
1. Go to **Actions → "1 - Find deals & make images" → Run workflow**. After about 10–20 minutes you should get a Telegram summary, and the images will appear under `posts/<today>/`.
2. Go to **Actions → "2 - Post a category" → Run workflow**, with category `food` and dry_run `true`. This checks the setup without posting anything.
3. Run it again with dry_run `false` while `PLATFORMS=telegram`. The Food post should appear in your channel.
4. When you're happy, set `PLATFORMS` to `telegram,instagram,facebook,threads`. It runs on its own from then on.

---

## Day-to-day
- **Pause:** `AUTOPOST` = `off`. **Resume:** `on`.
- **A post failed on one platform:** re-run that day's "2 - Post a category" job. Platforms that already posted are skipped automatically.
- **Change posting times:** edit the cron lines in `.github/workflows/post.yml` and `CRON_TO_CATEGORY` in `sgdd/config.py`. Times are in UTC, so Singapore time minus 8 hours.
- **Change colours, hashtags or calls-to-action:** edit `sgdd/config.py`.
- **Offline test, no API calls:** `pip install -r requirements.txt && npm ci && python -m sgdd.generate --fixture tests/fixture_deals.json`
