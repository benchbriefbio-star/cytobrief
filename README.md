# CytoBrief — 60-Second Biology & Biotech Research

Live site: **https://cytobrief.pages.dev**

Auto-rebuilding static research publication powered by `CytoBrief CMS` (Google Sheets), GitHub Actions (daily rebuild + static Tailwind CSS), and Cloudflare Pages.

## How It Works
- **Content CMS:** Every published row in `CytoBrief CMS` (18-column schema `A`–`R`, including Journal Impact Factor tiers) is fetched automatically.
- **Daily Auto-Rebuild:** `.github/workflows/rebuild.yml` runs daily at **2:00 PM IST** (and on demand via **Actions -> Run workflow**), compiles minified static CSS (`dist/assets/styles.css`), and generates all individual `/brief/<slug>.html` SEO pages plus `sitemap.xml`.
- **Hosting:** Cloudflare Pages deploys `dist/` automatically on every commit.
