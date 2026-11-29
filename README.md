# Creative Stack: Static and Video Ads

Point Claude at your brand's website, get a brand brain, then recreate winning ad formats with your own products, offers and copy. Static ads come out as a clean photographic plate plus fully editable text and UI layers, in both 4:5 feed and 9:16 full-screen. Video ads come out as an editable shot-by-shot cut you can revise one moment at a time.

<!-- skills-count:start -->
Three skills. One brand context every one of them reads.
<!-- skills-count:end -->

> Looking at this folder and it seems near-empty? The skills live in `.claude/`, a hidden folder. It's there. Press `Cmd+Shift+.` in Finder to see it, or just open a Claude session here and everything works.

## What you need

- **Claude Code** or **Claude Cowork** with this folder open, so Claude can run the scripts.
- **Python 3**, then `pip install -r requirements.txt`.
- A **KIE API key** for image, voice and video generation. Copy `.env.example` to `.env` and add your `KIE_API_KEY`. Generation is paid on your own KIE account, and Claude shows you the cost and asks before every paid call.
- **Paper** connected to Claude (required). The editable text and UI layers of every static ad are built on a Paper board, and video breakdowns and shot reviews live there too.
- Recommended: **Claude in Chrome**, so `/brand` can read colours, fonts and your logo straight off your site.
- For `/video-ads` only: **ffmpeg** (`brew install ffmpeg`), **Node 18+**, and the Python video tools in a venv (`python3 -m venv ~/.venvs/video-ads && ~/.venvs/video-ads/bin/pip install -r .claude/skills/video-ads/requirements.txt`), then `npm install` inside `.claude/skills/video-ads/assembly/`.

## Start here

```bash
pip install -r requirements.txt
cp .env.example .env        # then add your KIE_API_KEY
```

Open a Claude session in this folder and run:

```
/brand https://your-brand.com
```

That builds your brand's operating system under `brands/[brand-name]/`: strategy, positioning, voice, colour, typography, product catalog, avatars and offers. Nothing else works before it, and every ad is personalised by it.

Then drop a winning ad you want to recreate into `brands/[brand-name]/generation/static-ads-paper/ad-references/` and run:

```
/static-ads-paper
```

## The skills

<!-- skills-table:start -->
| | |
|---|---|
| **`/brand`** | Point it at a URL, get a brand brain. Run this first. Also folds new products, images, docs and facts into an existing brand at any time |
| **Ads** | `/static-ads-paper` · `/video-ads` |
| ↳ `/static-ads-paper` | Reference-led static ads with editable copy, paired mobile formats, and source-to-overlay approval gates |
| ↳ `/video-ads` | Reference-led video ads: breakdown on Paper, brand script, per-shot generation behind cost gates, editable cut, per-moment feedback |
<!-- skills-table:end -->

## How a static ad gets made

1. **Read the reference.** Claude breaks the winning ad into its format devices (search bars, ratings, testimonial cards, labels, badges, proof) and writes copy from your own brand files. It never invents offers or claims.
2. **Wireframe first.** A full editable layout for each ratio, built with your real copy, before any image is generated.
3. **Generate only the photography.** A text-free photographic plate per ratio. You approve the cost before anything is spent, and you approve the plate before any copy goes on it.
4. **Editable overlays.** Text and UI are composed as separate layers in your brand fonts: a flat PNG, an editable SVG, and a layer map for building the ad in Paper.
5. **Mobile preflight.** Safe zones, platform UI rails and minimum type sizes are checked for both 4:5 and 9:16.

Copy and layout changes after that are free. Only a new photographic plate costs money.

## How a video ad gets made

1. **Break the swipe down.** Drop a video into `generation/video-ads/ad-references/` and run `/video-ads`. Shots, keyframes and the transcribed voiceover go on a Paper board, one card per shot.
2. **Script it for your brand.** Same beats, every line rewritten from your brand files, shown next to the swipe's line. You approve before anything is generated.
3. **Stills, then a free animatic.** One start frame per shot (about 18 credits each), assembled with the real voiceover and captions so you can check pace and layout before buying motion.
4. **Clips behind a cost gate.** Each shot becomes a short clip; the cheap model for animation and still scenes, the expensive one only where a person has to act. Every clip is checked and put on Paper.
5. **An editable cut.** Captions, price, CTA and diagrams are layers in the edit, never baked into clips. Renders land in your Downloads.
6. **Feedback by moment.** A local review page lets you pause anywhere, draw a box, and leave a note. Only the shots you flag get regenerated.

A 50-second ad with the default models costs around $4 in credits.

## Layout

| Path | What it is |
|---|---|
| `CLAUDE.md` | How the system works and the rules it follows |
| `.claude/skills/` | The skills. Each one is a self-contained folder |
| `brands/[brand]/` | Created by `/brand`: `intelligence/` (what the brand is) and `generation/` (the ads you make). Don't build it by hand |
