---
tags: [adr, decisione, agente, mcp, trasporto, compose]
stato: accettata
aggiornato: 2026-12-10
---

# ADR-011 — Server `mcp-prodotti`: Streamable HTTP sulla porta 8001, stessa immagine dell'agente

**Accettata dal gruppo il 2026-12-10** (comunicato dall'utente del ruolo Applicazione).

Risponde a **DA-12** in [[domande-aperte]] per la parte del ruolo Agente e strumenti. La parte `mcp-linee-guida` è in [[adr-022-trasporto-mcp-linee-guida]].

## Contesto
- COM-03: strumenti su almeno un server MCP. [[adr-007-monorepo]] propone due server, uno per ruolo.
- `mcp-linee-guida` usa già Streamable HTTP (8002, `/mcp`) ed è nel compose: l'agente ha comunque bisogno di un client MCP via HTTP.
- [[adr-002-agente-http-stateless]]: una sessione MCP per richiesta.

## Decisione (dell'utente, ruolo Agente, 2026-11-30; da approvare dal gruppo)
- `cerca_prodotto`, `verifica_allergeni`, `confronta_prodotti` sono esposti dal server **`mcp-prodotti`** (`agente/mcp_prodotti/`), servizio separato del compose, trasporto **Streamable HTTP**, porta **8001**, percorso **`/mcp`** (`MCP_PRODOTTI_URL=http://mcp-prodotti:8001/mcp`).
- `agente` e `mcp-prodotti` usano **la stessa immagine Docker** (`agente/Dockerfile`) con due comandi di avvio diversi.
- SDK `mcp` alla stessa versione usata da `rag/` (1.30.0); `FastMCP` con host, porta e percorso nel costruttore.
- Nessuna porta pubblicata sull'host; nessun `depends_on` tra agente e server MCP.

## Alternative scartate
- **stdio dentro il container dell'agente**: due modi diversi di collegarsi agli strumenti (stdio e HTTP); con una sessione per richiesta, un processo Python avviato e un catalogo ricaricato a ogni domanda; server meno facile da provare da solo.
- **Strumenti chiamati direttamente nel codice dell'agente**: viola COM-03.
- **Un solo server con tutti gli strumenti**: contro [[adr-022-trasporto-mcp-linee-guida]] e i confini di ruolo.

## Conseguenze
- Un solo codice client per entrambi i server; ogni server si prova da solo.
- Se `mcp-prodotti` è spento l'agente resta vivo e dichiara che il catalogo non è disponibile (CONS-06c).
- Blocco del compose proposto nella pull request: [[2026-11-30-agente-design]] § 5.1 e § 19.
