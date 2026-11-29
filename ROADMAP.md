# Roadmap

Planned additions, each with the gap it closes. Rules learned from actual runs do not go here; they go in a skill's `references/`. Brand facts never go here; they go in `brands/<brand>/intelligence/`.

## Ad research step (needs an ad-intelligence MCP such as Atria, GetHookd or TrendTrack)

**Gap.** Both ad skills analyze one reference at a time. Nothing reads across a market: twenty ads in a niche, grouped by angle, with the angles nobody is using against this brand's offers and avatars. Today the `ad-references/` inbox is filled by taste. This step fills it with evidence.

**What it does, in order.**

1. Query the connected tool: niche or category, launched or still running in the last 30 days, ranked by impressions or days active. Prompt shape: *"Find active ads in [niche] from the last 30 days. For each: hook, target audience, selling angle, customer pain point, source link. Group similar ads."*
2. Save each pick into `brands/<brand>/generation/<skill>/ad-references/` as the image or video plus a sidecar `.md` with source link, metrics, hook, angle, and one line on why it was chosen.
3. Write one market summary next to them: angles grouped and counted, then crossed against `intelligence/offers.md` and `intelligence/avatars.md` to name three underused angles this brand can own. Claims only where the brand files support them.
4. Hand the chosen swipes to `/static-ads-paper` or `/video-ads` unchanged. The research step picks and explains; it never generates.

**Boundaries.** Long-running with high impressions is a proxy for working, not proof. The swipe still contributes format and structure only, never copy, product or likeness. The MCP credential is the user's and lives outside the repo; the step itself ships with the template.

**Closing the loop.** When an ad made here performs, its result goes back as a note on the format it came from, so "what good looks like" becomes the brand's own data over time rather than borrowed from competitors.

## Shared copywriting reference

**Gap.** Copy principles live only in each brand's `brand-voice.md`. Generic fundamentals, distilled from the user's marketing books into a few pages with the reason behind each principle, belong in a shared `references/` file that both ad skills read before writing. Brand-specific copy learnings stay in the brand folder. Source PDFs stay out of git.
