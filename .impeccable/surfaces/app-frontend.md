---
version: 1
slug: "app-frontend"
primary_target: "app/frontend"
related_targets: []
---

# Surface brief — chat app (app/frontend)

## Scope and mode
The whole single-page chat app "Assistente culinario": conversation list (collapsible on desktop, drawer on phone), conversation view, composer with model + thinking menu, welcome, details, error and empty states. Mode: **Operate**. Phone, laptop and classroom projector are all first-class; light and dark themes.

## Audience, task, constraints
A household shopper asking about packaged foods, and a teacher/committee watching the demo who must be able to open the agent's technical detail. Replies are slow (seconds to over a minute): waiting is a primary state. Functions and requirements (UI-01..07, UI-P01..03, ADR-004/005/006/010) stay. Look pinned by the owner on 2026-11-27 via the approved clickable mockup `.impeccable/reference/bozza-v2.html` and `docs/agenti/specs/2026-11-27-grafica-v2-design.md` (replaces v1 "L'etichetta").

## Direction contract
THESIS: A warm home-kitchen table, by day and by night: food colours on a calm chat, with one old-world flourish — the Fell initial that welcomes each new conversation. Refuses the grey AI-chat clone and the neon fitness app.
OWN-WORLD: Light: warm white ground #FBF7F2, blush sidebar #F4E6ED with plum text #4A1D3F, mango #F29F3D selection, plum accent (send, user bubble). Dark: night ground #1C1726, deep plum sidebar #2E1229, yellow #F6C744 selection, mango accent. Three soft blurred blobs (mango/coral/yellow or plum) behind; translucent blurred header and composer. Red only for errors; Nutri-Score colours only for nutrition. Archivo for UI and chat, EB Garamond for name and conversation title, IM Fell English + IM Fell French Canon initial for the welcome.
STORY: The visitor opens a new chat and is welcomed ("Benvenuto, accomodati a tavola."), picks model and thinking intensity right next to send, asks, watches the steps, reads a clean answer with a quiet details line (sources, model, timing), and switches day/night with the sun and moon.
FIRST VIEWPORT: Left sidebar 288px (panel icon + "Assistente culinario" in Garamond, round "+" whose label appears after 1.5s hover, day groups, full-colour selected row, sun/moon side by side at the bottom) or 72px rail (panel, "+", sun/moon stacked). Right: 64px translucent header with the Garamond title; centred 760px column; composer card at the bottom with the model pill "Gemma 4 · media" and a round send button. Empty conversation: centred Fell welcome with the large attached "B". Phone: sidebar becomes a drawer behind a menu button.
FORM: User-pinned clickable mockup bozza-v2, approved by the owner ("molto bene", "perfetto ora ... procedi"); seed: none (pinned) — the owner pinned palette (reference image "esempi colore"), typefaces, theme toggle, sidebar behaviour and welcome in their own words on 2026-11-27.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Unresolved
- None blocking. Possible later polish: entrance motion for the welcome initial.
