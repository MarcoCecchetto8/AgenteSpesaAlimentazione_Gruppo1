---
version: 1
slug: "app-frontend"
primary_target: "app/frontend"
related_targets: []
---

# Surface brief — chat app (app/frontend)

## Scope and mode
The whole single-page chat app "Assistente culinario": conversation list (collapsible on desktop, drawer on phone), conversation view, composer with model + thinking menu, welcome, details, error and empty states, opening presentation. Mode: **Operate**. Phone, laptop and classroom projector are all first-class; light and dark themes.

## Audience, task, constraints
A household shopper asking about packaged foods, and a teacher/committee watching the demo who must be able to open the agent's technical detail. Replies are slow (seconds to over a minute): waiting is a primary state. Functions and requirements (UI-01..07, UI-P01..03, UI-E01..02, ADR-004/005/006/010/031/032) stay unchanged. Owner request 2026-12-15: full redesign, clean and clear structure, a small mascot for welcome and waiting, new colour combinations, remove the classic AI-chat look (blurred blobs, glass, ChatGPT clone layout, round arrow send). Replaces v2 "La tavola di casa" (bozza-v2, 2026-11-27).

## Direction contract
THESIS: The grocer's paper bag. Shopping goes into the bag: every product the agent checks drops in, every outcome carries its rubber stamp. Refuses the grey AI-chat clone (blobs, glass, round arrow, neutral greys) and the cream-plus-serif "cosy" default.
OWN-WORLD: Light: kraft shell (sidebar kraft #D2AE82, darker kraft edges), counter-paper white ground #FBFAF7, one dark brown ink #2B2118 for all text, stamp-pad green #1E5E4A for actions and stamps. Dark: deep kraft-night ground, sidebar dark kraft, ink light paper, stamp green brightened. Colour lives only inside bordered labels (Nutri-Score, allergen outcomes); red only for errors and "contiene". Type: Bricolage Grotesque condensed caps as the stamp voice (name, group labels, buttons, stamps); Figtree for all UI and chat text. Squared corners (4–6px), 2px ink borders, dashed tear lines as separators; no blur, no gradients, no glass.
STORY: The visitor opens a new chat and the little paper bag greets them; picks model and thinking level next to "Invia"; asks; watches the bag fill one item per completed step while each step lists its duration in a right-hand column; reads a plain answer with sources and tools in a stamped line right under it; switches day/night.
FIRST VIEWPORT: Left kraft sidebar 288px: bag mascot + stamped "Assistente culinario", outlined "Nuova conversazione" stamp button, search, compact day-grouped rows (selected row = paper-white tint, full border), Giorno/Notte segmented control at the bottom; 72px rail when collapsed. Right: 64px plain header with the title; centred 760px column; user message as a kraft slip with a folded corner; steps as dashed-ruled rows with right-aligned durations; composer = white box with 2px ink border, model menu and rectangular green "Invia". Phone: sidebar becomes a drawer. Signature move: the mascot bag — waves in the empty conversation, fills with groceries step by step while the agent works, and stamp marks (pieno fatto, tratteggiato in corso, barrato fallito) carry step state by shape, not hue.
FORM: Sacchetto della bottega, position 5 on the ordered grounded list (assigned by the roll), chosen by the owner on the decision page 2026-12-15; seed:b8beadab33d700c0. Raises: colour only inside bordered labels (lexicon); proof right under the answer (monochrome marketing); dense compact rows (doujin catalogue); durations in a right column (j-card); state by mark shape (emission rail).
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Unresolved
- None blocking.
