// Funzioni pure che trasformano numeri in testo per l'utente.

// Virgola decimale all'italiana: 18.2 -> "18,2".
function conVirgola(numero: number, decimali: number): string {
  return numero.toFixed(decimali).replace(".", ",");
}

// < 1 s: due decimali ("0,05 s"); < 60 s: un decimale ("18,2 s");
// altrimenti minuti e secondi ("1 min 05 s").
export function formattaDurata(ms: number): string {
  if (ms < 1000) return `${conVirgola(ms / 1000, 2)} s`;
  // 59950 e non 60000: "59,96" arrotondato a un decimale darebbe "60,0 s".
  if (ms < 59950) return `${conVirgola(ms / 1000, 1)} s`;
  const secondiTotali = Math.round(ms / 1000);
  const minuti = Math.floor(secondiTotali / 60);
  const secondi = String(secondiTotali % 60).padStart(2, "0");
  return `${minuti} min ${secondi} s`;
}

// Riga che sostituisce la lista a risposta finita: "9 passaggi · 4 strumenti · 18,2 s".
// La durata è il tempo reale trascorso: dall'inizio del primo passaggio alla fine
// dell'ultimo (`max(inizio + durata) - min(inizio)`). NON la somma delle durate:
// il ragionamento resta aperto mentre girano gli strumenti e gli strumenti
// paralleli si sovrappongono, quindi la somma conterebbe lo stesso tempo più volte.
// I passaggi ancora aperti (senza durata) non entrano nel calcolo.
export function rigaRiassunto(
  passaggi: { tipo: string; inizio_ms: number; durata_ms: number | null }[],
): string {
  const strumenti = passaggi.filter((p) => p.tipo === "strumento").length;
  const chiusi = passaggi.filter((p) => p.durata_ms !== null);
  const durata =
    chiusi.length === 0
      ? 0
      : Math.max(...chiusi.map((p) => p.inizio_ms + (p.durata_ms ?? 0))) -
        Math.min(...chiusi.map((p) => p.inizio_ms));
  const nPassaggi = `${passaggi.length} ${passaggi.length === 1 ? "passaggio" : "passaggi"}`;
  const nStrumenti = `${strumenti} ${strumenti === 1 ? "strumento" : "strumenti"}`;
  return `${nPassaggi} · ${nStrumenti} · ${formattaDurata(durata)}`;
}

// Prova a rendere leggibile un JSON salvato come testo; se non è JSON valido lo lascia com'è.
export function jsonLeggibile(testo: string | null): string {
  if (testo === null) return "";
  try {
    return JSON.stringify(JSON.parse(testo), null, 2);
  } catch {
    return testo;
  }
}

// Il "argomento principale" mostrato nell'etichetta: il primo valore testuale
// degli argomenti, per esempio cerca_prodotto · «Oro Saiwa» (ADR-006).
export function argomentoPrincipale(argomentiJson: string | null): string | null {
  if (argomentiJson === null) return null;
  try {
    const argomenti: unknown = JSON.parse(argomentiJson);
    if (typeof argomenti !== "object" || argomenti === null) return null;
    const primo = Object.values(argomenti).find((v) => typeof v === "string");
    return typeof primo === "string" ? primo : null;
  } catch {
    return null;
  }
}
