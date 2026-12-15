# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Two audiences, held in balance (confirmed by the owner, 2026-11-25):

1. **A person shopping for a household**: a parent or whoever buys groceries for the family, at home, asking for help choosing packaged foods. Typical jobs: compare two products on nutrition and Nutri-Score, check whether a product contains an allergen they declared earlier in the conversation, ask how often a food should be eaten according to the official Italian guidelines.
2. **The course teacher and examining committee** during the final presentation of an ITS group project. They need to see that the system really works: which tools the agent invoked, with what arguments and outcome, which sources it cited, and how the local model performed.

The interface must feel like a credible product for the first audience, while letting the presenter open the technical detail (steps, tools, sources, metrics) easily for the second.

## Product Purpose

A chat assistant that supports informed choices of packaged food products. It answers by combining three things: a local catalogue of Open Food Facts products (nutrition values, Nutri-Score, allergens), a deterministic allergen check, and retrieval from the CREA 2018 "Linee guida per una sana alimentazione". Success means: correct, sourced answers; honest "no evidence" when data is missing; errors shown inside the conversation without breaking the interface.

## Positioning

Everything runs locally: the language model runs in LM Studio on the user's own machine, and the product catalogue is a versioned local copy (no calls to Open Food Facts at runtime). Every claim drawn from the guidelines carries its source (document and section), and the agent's work is transparent: thinking, tool calls and timings are visible step by step.

## Operating Context

- Single-page web app at `http://localhost:8080`, started with `docker compose up`. No accounts, no login (out of scope by requirement COM-09).
- Two-area layout required by the brief: conversation list on the left, selected conversation on the right (UI-01..UI-07).
- Local models are slow: a reply can take from a few seconds to over a minute (measured 2026-11-25: 64 s at 11 tokens/s on a 4B model). The first message to an unloaded model adds loading time. Waiting is a normal, frequent state, not an edge case.
- Viewing context (confirmed by the owner, 2026-11-25): **phone**, **laptop/desktop**, and **projected on the classroom board** during the presentation. All three are first-class: the two-area layout must adapt to a phone screen, and the projected view must stay legible from the back of a classroom.

## Capabilities and Constraints

- Conversations: create, list (most recent first, with title), open, rename, delete with confirmation. Persisted in SQLite on a Docker volume.
- Model choice per conversation from the models installed in LM Studio; models without tool calling are shown but disabled, with an explanation on click. Reasoning level selector only for models that support it (values come from LM Studio, e.g. `off`/`on`).
- Replies stream in real time: phases (model loading, reading the prompt, reasoning, tool use, writing), thinking text, answer in Markdown (lists, bold, tables), sources under the answer, a list of steps with tools (name, arguments, outcome, duration), metrics (model, time to first token, tokens/s).
- While a reply is generating, a waiting indicator is visible and sending another message is blocked.
- Errors (agent unreachable, model failure, timeouts) appear as an error inside the conversation; the interface stays usable.
- The assistant gives no medical advice and recommends checking the product label (data from volunteers).
- Stack: React + TypeScript + Vite, a single plain CSS file, no component library. Rust backend serves the static build. Code must stay simple enough that every group member can explain it at the whiteboard (ORG-01).
- Visible copy is fixed in the implementation plan (`docs/agenti/piani/2026-11-24-applicazione-piano.md`, Global Constraints); changing it is a deliberate decision, not a side effect.
- Language: Italian.

## Brand Commitments

- Name (owner, 2026-11-27): **"Assistente culinario"**.
- Visual world chosen by the owner (2026-12-15), replacing the 2026-11-27 plum/mango palette: **"Il sacchetto della bottega"** — kraft paper shell, counter-paper white ground, one dark ink for text, stamp-pad green for actions; a small **paper-bag mascot** for welcome and waiting; **light and dark themes**, user-switchable ("Chiaro" / "Scuro"). The owner asked to **remove the classic AI-chat look** (blurred blobs, glass, round arrow send button). Decisions in `docs/agenti/specs/2026-12-15-grafica-v3-design.md`; direction contract in `.impeccable/surfaces/app-frontend.md`.
- Feel requested by the owner (binding, 2026-11-25): **warm and friendly**, with **colours that recall food**, cleanliness and family / home cooking.
- Style reference named by the owner (2026-11-25; narrowed on 2026-12-15, when the owner asked to remove the classic AI-chat look): **"uno stile simile a Claude"** (the claude.ai chat) now covers **only structure and craft level**, never the look. Read as: the calm, uncluttered structure and craft level of that interface (centred reading column, assistant replies as clean text rather than bubbles, a composer anchored at the bottom, a quiet sidebar that collapses on small screens). It is a reference for structure and craft, not a brand to copy: no Anthropic logo, marks or brand colours.
- Scope of the redesign (owner, 2026-11-25): visuals **and** layout/component design may change; required functions stay; visible copy stays except small corrections proposed to the owner first. On 2026-12-15 the owner approved the v3 copy changes listed in `docs/agenti/specs/2026-12-15-grafica-v3-design.md` §7.

## Evidence on Hand

- Real data sources: CREA 2018 guidelines (public), Open Food Facts catalogue (ODbL) — the catalogue and vector index are built by teammates and not yet available.
- Live local models in LM Studio for real streaming, thinking and metrics (via the temporary bridge agent).
- No logo, no imagery, no testimonials. Nothing of that kind may be fabricated.

## Product Principles

1. **Honest over impressive**: show sources, admit missing evidence, show errors where they happen.
2. **Waiting is part of the experience**: a slow local model must always look alive and understandable, never frozen.
3. **Calm first, detail on demand**: the answer leads; steps, tools and metrics are one click away and never in the way.
4. **Explainable at the whiteboard**: no design that needs code the team cannot explain.

## Accessibility & Inclusion

- Disabled models use `aria-disabled` with keyboard-reachable explanation (ADR-004).
- Projection on a classroom board washes out low-contrast colours: text and state colours need strong contrast and generous size. Touch targets must work on a phone.
