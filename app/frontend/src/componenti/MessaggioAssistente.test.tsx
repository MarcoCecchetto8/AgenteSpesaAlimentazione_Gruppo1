import { act, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { copiaTesto } from "../stato/appunti";
import type { MessaggioVista, PassaggioVista } from "../stato/messaggi";
import { MessaggioAssistente } from "./MessaggioAssistente";

// La copia vera (appunti del sistema) è provata in appunti.test.ts: qui basta decidere l'esito.
vi.mock("../stato/appunti", () => ({ copiaTesto: vi.fn() }));
const copiaFinta = vi.mocked(copiaTesto);

function messaggio(extra: Partial<MessaggioVista> = {}): MessaggioVista {
  return {
    id: "m1", conversazione_id: "c1", posizione: 1, ruolo: "assistente", contenuto: "",
    stato: "completato", errore_codice: null, errore_messaggio: null, modello_id: null,
    livello_ragionamento: null, ttft_ms: null, durata_ms: null, token_al_secondo: null,
    token_generati: null, creato_il: "2026-11-24T10:00:00Z", passaggi: [], fonti: [], ...extra,
  };
}

const strumento: PassaggioVista = {
  id: "p1", posizione: 0, tipo: "strumento", stato: "ok", inizio_ms: 0, durata_ms: 250,
  testo: null, strumento_nome: "cerca_prodotto", strumento_invocazione_id: "i1",
  argomenti_json: '{"nome":"Oro Saiwa"}', esito_json: '{"trovati":3}', espanso: false,
};

const RIASSUNTO = "1 passaggio · 1 strumento · 0,25 s";

describe("MessaggioAssistente", () => {
  it("rende una tabella Markdown", () => {
    render(<MessaggioAssistente messaggio={messaggio({ contenuto: "| a | b |\n|---|---|\n| 1 | 2 |" })} />);
    expect(screen.getByRole("table")).toBeInTheDocument();
  });

  it("non esegue HTML grezzo: lo mostra come testo", () => {
    const { container } = render(
      <MessaggioAssistente messaggio={messaggio({ contenuto: "<script>alert(1)</script>" })} />,
    );
    expect(container.querySelector("script")).toBeNull();
    expect(screen.getByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument();
  });

  it("i link si aprono in una nuova scheda in modo sicuro", () => {
    render(<MessaggioAssistente messaggio={messaggio({ contenuto: "[sito](https://example.com)" })} />);
    const link = screen.getByRole("link", { name: "sito" });
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("a risposta completata mostra la riga riassuntiva con la lista chiusa; il click la apre", async () => {
    render(<MessaggioAssistente messaggio={messaggio({ passaggi: [strumento] })} />);
    expect(screen.getByText(RIASSUNTO)).toBeInTheDocument();
    // La riga del passaggio è un pulsante (il timbro «Strumento: cerca_prodotto» nei dettagli no).
    expect(screen.queryByRole("button", { name: /cerca_prodotto/ })).toBeNull();
    await userEvent.click(screen.getByText(RIASSUNTO));
    expect(screen.getByRole("button", { name: /cerca_prodotto/ })).toBeInTheDocument();
  });

  it("il click su un passaggio strumento mostra argomenti ed esito", async () => {
    render(<MessaggioAssistente messaggio={messaggio({ passaggi: [strumento] })} />);
    await userEvent.click(screen.getByText(RIASSUNTO));
    await userEvent.click(screen.getByRole("button", { name: /cerca_prodotto/ }));
    expect(screen.getByText(/"nome": "Oro Saiwa"/)).toBeInTheDocument();
    expect(screen.getByText(/"trovati": 3/)).toBeInTheDocument();
  });

  // Lettura domanda, scrittura e caricamento non hanno contenuto (il contratto manda solo inizio e
  // fine): niente pulsante, niente riquadro vuoto. Si aprono solo ragionamento e strumenti.
  describe("passaggi apribili solo se hanno qualcosa da mostrare", () => {
    const base = { stato: "ok" as const, inizio_ms: 0, strumento_nome: null, strumento_invocazione_id: null,
      argomenti_json: null, esito_json: null, espanso: false };
    const lettura: PassaggioVista = { ...base, id: "l", posizione: 0, tipo: "lettura_prompt", durata_ms: 581, testo: null };
    const ragionamento: PassaggioVista = { ...base, id: "r", posizione: 1, tipo: "ragionamento", durata_ms: 2000, testo: "Penso ai biscotti" };
    const scrittura: PassaggioVista = { ...base, id: "s", posizione: 2, tipo: "scrittura", durata_ms: 3000, testo: null };

    async function apriLista(passaggi: PassaggioVista[]) {
      render(<MessaggioAssistente messaggio={messaggio({ passaggi })} />);
      await userEvent.click(screen.getByRole("button", { expanded: false }));
    }

    it("lettura domanda e scrittura risposta sono righe semplici, non pulsanti", async () => {
      await apriLista([lettura, ragionamento, scrittura]);
      expect(screen.getByText("Lettura domanda").closest("button")).toBeNull();
      expect(screen.getByText("Scrittura risposta").closest("button")).toBeNull();
      // La durata resta visibile anche senza pulsante.
      expect(screen.getByText("Lettura domanda").closest(".riga-passaggio")).toHaveTextContent("0,58 s");
    });

    it("il ragionamento con testo si apre e si chiude, con aria-expanded", async () => {
      await apriLista([lettura, ragionamento, scrittura]);
      const pulsante = screen.getByText("Ragionamento").closest("button") as HTMLElement;
      expect(pulsante).toHaveAttribute("aria-expanded", "false");
      await userEvent.click(pulsante);
      expect(pulsante).toHaveAttribute("aria-expanded", "true");
      expect(screen.getByText("Penso ai biscotti")).toBeInTheDocument();
    });

    it("un ragionamento finito senza testo non si apre", async () => {
      await apriLista([{ ...ragionamento, testo: "" }]);
      expect(screen.getByText("Ragionamento").closest("button")).toBeNull();
    });

    it("un ragionamento in corso si apre anche se il testo non è ancora arrivato", () => {
      const inCorso: PassaggioVista = { ...ragionamento, stato: "in_corso", durata_ms: null, testo: "", espanso: true };
      render(<MessaggioAssistente messaggio={messaggio({ stato: "in_corso", passaggi: [inCorso] })} inStreaming />);
      expect(screen.getByText("Ragionamento").closest("button")).toHaveAttribute("aria-expanded", "true");
    });
  });

  it("messaggio in corso aperto da altrove: mostra Risposta in corso…", () => {
    render(<MessaggioAssistente messaggio={messaggio({ stato: "in_corso" })} inStreaming={false} />);
    expect(screen.getByText("Risposta in corso…")).toBeInTheDocument();
  });

  it("in corso senza passaggio di scrittura: mostra Scrittura risposta in attesa", () => {
    const { container } = render(<MessaggioAssistente messaggio={messaggio({ stato: "in_corso", passaggi: [strumento] })} inStreaming />);
    expect(screen.getByText("Scrittura risposta")).toBeInTheDocument();
    // Display-only: non entra nei conteggi della riga riassuntiva (in corso: conteggio + cronometro).
    expect(container.querySelector(".riassunto")).toHaveTextContent(/^1 passaggio · 1 strumento ·/);
  });

  it("a risposta completata non mostra Scrittura risposta in attesa", async () => {
    render(<MessaggioAssistente messaggio={messaggio({ passaggi: [strumento] })} />);
    await userEvent.click(screen.getByText(RIASSUNTO));
    expect(screen.queryByText("Scrittura risposta")).toBeNull();
  });

  it("il passaggio in corso mostra un cronometro che avanza", () => {
    vi.useFakeTimers();
    try {
      vi.setSystemTime(10_000);
      const inCorso: PassaggioVista = { ...strumento, stato: "in_corso", durata_ms: null, inizio_ms: 7_000 };
      const { container } = render(<MessaggioAssistente messaggio={messaggio({ stato: "in_corso", passaggi: [inCorso] })} inStreaming />);
      // Due cronometri: quello della riga del passaggio e quello della riga riassuntiva (dal primo passaggio).
      const riga = () => container.querySelector(".passaggio .cronometro");
      const totale = () => container.querySelector(".riassunto .cronometro");
      expect(riga()).toHaveTextContent("3,0 s");
      expect(totale()).toHaveTextContent("3,0 s");
      act(() => {
        vi.advanceTimersByTime(1000);
      });
      expect(riga()).toHaveTextContent("4,0 s");
      expect(totale()).toHaveTextContent("4,0 s");
    } finally {
      vi.useRealTimers();
    }
  });

  it("durante la generazione la lista ha la classe in-corso", () => {
    const { container, rerender } = render(
      <MessaggioAssistente messaggio={messaggio({ stato: "in_corso", passaggi: [strumento] })} inStreaming />,
    );
    expect(container.querySelector(".lista-passaggi.in-corso")).not.toBeNull();
    rerender(<MessaggioAssistente messaggio={messaggio({ passaggi: [strumento] })} />);
    expect(container.querySelector(".lista-passaggi.in-corso")).toBeNull();
  });

  it("il pulsante riassuntivo espone aria-expanded", async () => {
    render(<MessaggioAssistente messaggio={messaggio({ passaggi: [strumento] })} />);
    const pulsante = screen.getByText(RIASSUNTO).closest("button") as HTMLElement;
    expect(pulsante).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(pulsante);
    expect(pulsante).toHaveAttribute("aria-expanded", "true");
  });

  it("mostra il riquadro d'errore", () => {
    render(
      <MessaggioAssistente
        messaggio={messaggio({ stato: "errore", errore_codice: "x", errore_messaggio: "Qualcosa è andato storto" })}
      />,
    );
    expect(screen.getByText("Qualcosa è andato storto")).toBeInTheDocument();
  });

  it("i dettagli riuniscono fonti e metriche", () => {
    render(
      <MessaggioAssistente
        messaggio={messaggio({
          fonti: [{ id: "f1", posizione: 0, documento: "Linee guida CREA 2018", direttiva: "6", sezione: null, pagina: 87, url: "https://example.org", chunk_id: null }],
          modello_id: "gemma", livello_ragionamento: "medium", ttft_ms: 3300, token_al_secondo: 11,
        })}
      />,
    );
    expect(screen.queryByText("Etichetta della risposta")).toBeNull();
    expect(screen.getByRole("heading", { name: "Dettagli della risposta" })).toBeInTheDocument();
    // La fonte è un timbro: etichetta «Fonte» nella voce del timbro, poi documento, direttiva e pagina.
    const fonte = screen.getByText(/Linee guida CREA 2018 · direttiva 6 · pagina 87/);
    expect(fonte).toHaveClass("timbro-etichetta");
    expect(fonte.querySelector(".timbro-voce")).toHaveTextContent("Fonte");
    expect(screen.getByText("gemma · pensiero medio")).toBeInTheDocument();
    expect(screen.getByText("3,3 s")).toBeInTheDocument();
    expect(screen.getByText("11,0 token/s")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "link" })).toHaveAttribute("target", "_blank");
  });

  // Spec §9: nei dettagli il nome leggibile del modello, come nella barra laterale.
  it("con l'elenco modelli i dettagli mostrano il nome leggibile, non l'id", () => {
    const modelli = [
      { id: "google/gemma-4-e2b", nome: "Gemma 4 E2B", caricato: true, supporta_strumenti: true, ragionamento: null },
    ];
    render(
      <MessaggioAssistente
        messaggio={messaggio({ modello_id: "google/gemma-4-e2b", livello_ragionamento: "medium" })}
        modelli={modelli}
      />,
    );
    expect(screen.getByText("Gemma 4 E2B · pensiero medio")).toBeInTheDocument();
    expect(screen.queryByText(/google\/gemma-4-e2b/)).toBeNull();
  });

  it("senza elenco modelli (o modello non più installato) i dettagli mostrano l'id", () => {
    const { unmount } = render(
      <MessaggioAssistente messaggio={messaggio({ modello_id: "google/gemma-4-e2b" })} modelli={null} />,
    );
    expect(screen.getByText("google/gemma-4-e2b")).toBeInTheDocument();
    unmount();
    render(<MessaggioAssistente messaggio={messaggio({ modello_id: "google/gemma-4-e2b" })} modelli={[]} />);
    expect(screen.getByText("google/gemma-4-e2b")).toBeInTheDocument();
  });

  it("un livello vecchio «on» si legge «acceso»", () => {
    render(<MessaggioAssistente messaggio={messaggio({ modello_id: "gemma", livello_ragionamento: "on" })} />);
    expect(screen.getByText("gemma · pensiero acceso")).toBeInTheDocument();
  });

  it("senza dati i dettagli non compaiono", () => {
    render(<MessaggioAssistente messaggio={messaggio()} />);
    expect(screen.queryByText("Dettagli della risposta")).toBeNull();
  });

  it("le tabelle scorrono dentro un contenitore", () => {
    render(<MessaggioAssistente messaggio={messaggio({ contenuto: "| a | b |\n|---|---|\n| 1 | 2 |" })} />);
    expect(screen.getByRole("table").parentElement).toHaveClass("tabella-scorrevole");
  });
  // L'icona della riga riassuntiva dice lo stato della risposta: lavoro, errore o fatto.
  it("riga riassuntiva: rotellina in corso, croce in errore, spunta solo a risposta completata", () => {
    const riassunto = (container: HTMLElement) => container.querySelector(".riassunto") as HTMLElement;
    const { container, rerender } = render(
      <MessaggioAssistente messaggio={messaggio({ stato: "in_corso", passaggi: [strumento] })} inStreaming />,
    );
    expect(riassunto(container).querySelector(".spinner")).not.toBeNull();
    expect(riassunto(container).querySelector(".icona-spunta")).toBeNull();

    rerender(<MessaggioAssistente messaggio={messaggio({ stato: "errore", passaggi: [strumento] })} />);
    expect(riassunto(container).querySelector(".icona-croce")).not.toBeNull();
    expect(riassunto(container).querySelector(".spinner")).toBeNull();

    rerender(<MessaggioAssistente messaggio={messaggio({ stato: "completato", passaggi: [strumento] })} />);
    expect(riassunto(container).querySelector(".icona-spunta")).not.toBeNull();
    expect(riassunto(container).querySelector(".spinner")).toBeNull();
  });

  // Grafica v3: la prova sotto la risposta. Ogni strumento chiamato compare una volta sola come timbro.
  it("i dettagli timbrano gli strumenti usati, senza doppioni", () => {
    const { container } = render(
      <MessaggioAssistente messaggio={messaggio({ passaggi: [strumento, { ...strumento, id: "p2", strumento_invocazione_id: "i2" }] })} />,
    );
    const timbri = Array.from(container.querySelectorAll(".dettagli-risposta .timbro-etichetta")).map((t) => t.textContent);
    expect(timbri).toEqual(["Strumento cerca_prodotto"]);
  });

  it("una chiamata a uno strumento fallita non riceve il timbro", () => {
    const { container } = render(
      <MessaggioAssistente messaggio={messaggio({ stato: "errore", passaggi: [{ ...strumento, stato: "errore" }] })} />,
    );
    expect(container.querySelector(".dettagli-risposta .timbro-etichetta")).toBeNull();
  });

  // In corso la riga riassuntiva ha un cronometro che corre, non una durata ferma a "0,00 s".
  it("riga riassuntiva in corso: conteggio e cronometro", () => {
    const { container } = render(
      <MessaggioAssistente messaggio={messaggio({ stato: "in_corso", passaggi: [{ ...strumento, stato: "in_corso", durata_ms: null }] })} inStreaming />,
    );
    const riassunto = container.querySelector(".riassunto") as HTMLElement;
    expect(riassunto.textContent).toMatch(/^1 passaggio · 1 strumento ·/);
    expect(riassunto.querySelector(".cronometro")).not.toBeNull();
  });

  it("niente simboli di testo nei passaggi: solo icone SVG", () => {
    const { container } = render(
      <MessaggioAssistente messaggio={messaggio({ stato: "errore", passaggi: [strumento] })} />,
    );
    expect(container.querySelector(".lista-passaggi")?.textContent).not.toMatch(/[✓✗○▸▾]/);
    expect(container.querySelector(".passaggio .icona-spunta")).not.toBeNull();
  });

  // Un <section> con nome diventa un landmark "region": con una risposta lunga ce ne sarebbero
  // decine, tutti uguali. Il titolo resta, ma la sezione non è più un punto di riferimento.
  it("i dettagli hanno il titolo ma non sono un landmark", () => {
    render(<MessaggioAssistente messaggio={messaggio({ modello_id: "qwen" })} />);
    expect(screen.getByText("Dettagli della risposta")).toBeInTheDocument();
    expect(screen.queryByRole("region")).toBeNull();
    expect(screen.queryByRole("complementary")).toBeNull();
  });

  it("primo token e velocità: ogni valore con la sua unità resta unito", () => {
    render(<MessaggioAssistente messaggio={messaggio({ modello_id: "gemma", ttft_ms: 5700, token_al_secondo: 12.9 })} />);
    expect(screen.getByText("5,7 s")).toHaveClass("parte-valore");
    expect(screen.getByText("12,9 token/s")).toHaveClass("parte-valore");
  });

  it("le due durate hanno l'etichetta: «primo token» e «totale»", () => {
    const { container } = render(
      <MessaggioAssistente messaggio={messaggio({ modello_id: "gemma", ttft_ms: 5700, token_al_secondo: 12.9, durata_ms: 59600 })} />,
    );
    expect(container.querySelector(".dettagli-risposta")).toHaveTextContent("primo token 5,7 s · 12,9 token/s · totale 59,6 s");
  });

  // Spec esempi-cerca-copia §3.3: «Copia» solo su risposte completate con testo.
  describe("pulsante Copia", () => {
    it("c'è su una risposta completata con testo, anche senza altri dettagli", () => {
      render(<MessaggioAssistente messaggio={messaggio({ contenuto: "Ciao" })} />);
      expect(screen.getByRole("button", { name: "Copia" })).toBeInTheDocument();
    });

    it("non c'è durante lo streaming né su una risposta in corso", () => {
      const { rerender } = render(
        <MessaggioAssistente messaggio={messaggio({ stato: "in_corso", contenuto: "Ci" })} inStreaming />,
      );
      expect(screen.queryByRole("button", { name: "Copia" })).toBeNull();
      rerender(<MessaggioAssistente messaggio={messaggio({ stato: "in_corso", contenuto: "Ci" })} />);
      expect(screen.queryByRole("button", { name: "Copia" })).toBeNull();
    });

    it("non c'è su una risposta in errore né su una risposta vuota", () => {
      const { rerender } = render(
        <MessaggioAssistente messaggio={messaggio({ stato: "errore", contenuto: "Mezza", modello_id: "gemma" })} />,
      );
      expect(screen.queryByRole("button", { name: "Copia" })).toBeNull();
      rerender(<MessaggioAssistente messaggio={messaggio({ contenuto: "", modello_id: "gemma" })} />);
      expect(screen.queryByRole("button", { name: "Copia" })).toBeNull();
    });

    it("copia il Markdown salvato; «Copiata» e annuncio per 2000 ms, poi torna «Copia»", async () => {
      vi.useFakeTimers();
      try {
        copiaFinta.mockReset().mockResolvedValue(true);
        render(
          <MessaggioAssistente
            messaggio={messaggio({ contenuto: "**Sì**, i biscotti", modello_id: "gemma", ttft_ms: 1000 })}
          />,
        );
        // act asincrono: aspetta che la promessa di copiaTesto si risolva prima di controllare.
        await act(async () => {
          fireEvent.click(screen.getByRole("button", { name: "Copia" }));
        });
        expect(copiaFinta).toHaveBeenCalledWith("**Sì**, i biscotti");
        const pulsante = screen.getByRole("button", { name: "Copiata" });
        expect(pulsante).toHaveClass("fatto");
        expect(pulsante.querySelector(".icona-spunta")).not.toBeNull();
        const annuncio = screen.getByText("Risposta copiata");
        expect(annuncio).toHaveAttribute("aria-live", "polite");

        act(() => {
          vi.advanceTimersByTime(1999);
        });
        expect(screen.getByRole("button", { name: "Copiata" })).toBeInTheDocument();
        act(() => {
          vi.advanceTimersByTime(1);
        });
        expect(screen.getByRole("button", { name: "Copia" })).not.toHaveClass("fatto");
        expect(screen.queryByText("Risposta copiata")).toBeNull();
      } finally {
        vi.useRealTimers();
      }
    });

    it("copia non riuscita → «Copia non riuscita» per 2000 ms", async () => {
      vi.useFakeTimers();
      try {
        copiaFinta.mockReset().mockResolvedValue(false);
        render(<MessaggioAssistente messaggio={messaggio({ contenuto: "Ciao" })} />);
        await act(async () => {
          fireEvent.click(screen.getByRole("button", { name: "Copia" }));
        });
        expect(screen.getByRole("button", { name: "Copia non riuscita" })).toBeInTheDocument();
        expect(screen.queryByText("Risposta copiata")).toBeNull();
        act(() => {
          vi.advanceTimersByTime(2000);
        });
        expect(screen.getByRole("button", { name: "Copia" })).toBeInTheDocument();
      } finally {
        vi.useRealTimers();
      }
    });
  });
});
