---
version: 1
slug: "app-frontend"
primary_target: "app/frontend"
related_targets: []
---

# Surface brief — chat app (app/frontend)

## Scope and mode
The whole single-page chat app: conversation list, conversation view, composer, model selectors, step list, sources, metrics, error and empty states. Mode: **Operate**. Phone, laptop and classroom projector are all first-class.

## Audience, task, constraints
A household shopper asking about packaged foods, and a teacher/committee watching the demo who must be able to open the agent's technical detail. Replies are slow (seconds to over a minute): waiting is a primary state. Functions, requirements (UI-01..07, UI-P01..03, ADR-004/005/006) and visible copy stay; layout and component design may change. Warm, friendly, food colours, calm structure in the spirit of the claude.ai chat (owner's words), contrast strong enough for projection.

## Direction contract
THESIS: Every answer comes with its own label: what it contains, where it comes from, what it cost. Refuses the grey AI-chat clone with a blue send button and the neon fitness app.
OWN-WORLD: Olive rail (#3E4A2F) with flour-white text; warm flour ground (#F2EFE8); white label stock with iron-black ink (#1D1B16) heavy rules; tomato (#B83C26, darkened from #C8442D for AA) only for "happening now", the send action and errors (spec §4.1); Nutri-Score ramp only for nutrition data. One grotesk with a black weight (Archivo), tabular figures; rank in the label by weight and rule thickness, never by size.
STORY: The visitor asks, sees the reply being worked on step by step, reads a clean answer, and finds under it a label that proves what the agent used: tools, sources, timing, model.
FIRST VIEWPORT: Left olive rail 288px: name, "Nuova conversazione", conversations grouped by day with model. Right: thin top bar with title and two pill selectors; centred 760px reading column; user message as a white card to the right; collapsed step summary; answer as plain text with tables; the "label" panel; composer as a white card with a 2px ink border and a tomato send button pinned at the bottom. Phone: rail becomes a drawer behind a menu button.
FORM: The label (Nutrition-facts panel + Nutri-Score), position 3 of the ordered list; seed:b05e72786c862086. Signature move: the reply label panel; raises: one colour one job (wayfinding), apparatus at the margin of the answer (centre-rail), just-finished step stays lit briefly (boarding pass), rank by weight and rule (timetable).
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Unresolved
- Product name: owner asked for proposals (placeholder "Carrello Chiaro" in the sketch).
- Fonts must be self-hosted (no runtime call to Google Fonts from the app).
