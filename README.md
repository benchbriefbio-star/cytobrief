# BenchBrief — Auto-Rebuilding Static Site (GitHub + Cloudflare Pages)

## One-Time Setup (No Terminal Required)

1. **Create a free GitHub repo**
   - Go to [github.com/new](https://github.com/new), name it `benchbrief`, keep it Public or Private, and click **Create repository**.
   - Click **uploading an existing file**, drag all files/folders from this zip (including `.github`, `assets`, `data`, `dist`, `src`, `build.py`, `tailwind.config.js`) into the upload box, and click **Commit changes**.

2. **Connect to Cloudflare Pages (Free, Unlimited Bandwidth)**
   - Go to [dash.cloudflare.com](https://dash.cloudflare.com) -> **Workers & Pages** -> **Create** -> **Pages** -> **Connect to Git**.
   - Select your `benchbrief` repository.
   - Set **Build command** to blank (empty) and **Build output directory** to `dist`.
   - Click **Save and Deploy**. Your site goes live at `https://benchbrief.pages.dev` (zero-lag static CSS activates automatically on the first GitHub Action run).

3. **Run the first zero-lag build**
   - In your GitHub repo, open the **Actions** tab -> **Rebuild BenchBrief from Google Sheet** -> **Run workflow**.
   - From now on, GitHub automatically pulls your `BenchBrief CMS` Google Sheet every day at **2:00 PM IST**, compiles static CSS, rebuilds every `/brief/*.html` SEO page + `sitemap.xml`, and Cloudflare Pages deploys it in ~15 seconds.

4. **Optional: Forward your old Netlify URL**
   - Once `benchbrief.pages.dev` is live, drag the `netlify_redirect` folder onto your old Netlify site's Deploys tab so all Google, Bing, and LinkedIn links redirect cleanly (301).
