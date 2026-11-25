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

// Chiave numerica del giorno locale (AAAAMMGG): confrontare le chiavi evita
// i problemi di fuso orario che nascono confrontando le stringhe UTC.
function chiaveGiorno(data: Date): number {
  return data.getFullYear() * 10000 + (data.getMonth() + 1) * 100 + data.getDate();
}

// "Oggi", "Ieri" o la data ("23 novembre"). Una data successiva a "adesso" (orologi
// sfasati tra container e browser) finisce in "Oggi" e non in un gruppo strano.
export function gruppoGiorno(iso: string, adesso: Date): string {
  const data = new Date(iso);
  const giorno = chiaveGiorno(data);
  const oggi = chiaveGiorno(adesso);
  if (giorno >= oggi) return "Oggi";
  // Il giorno prima di "adesso", calcolato sul calendario locale (non sottraendo 24 ore).
  const ieri = new Date(adesso.getFullYear(), adesso.getMonth(), adesso.getDate() - 1);
  if (giorno === chiaveGiorno(ieri)) return "Ieri";
  return data.toLocaleDateString("it-IT", { day: "numeric", month: "long" });
}

// Raggruppa le voci già ordinate (dalla più recente) in gruppi consecutivi per giorno.
// Non riordina: se due voci dello stesso giorno sono separate da una di un altro giorno,
// restano in due gruppi, perché l'ordine della lista è quello che vede l'utente.
export function raggruppaPerGiorno<T extends { aggiornata_il: string }>(
  voci: T[],
  adesso: Date,
): { etichetta: string; voci: T[] }[] {
  const gruppi: { etichetta: string; voci: T[] }[] = [];
  for (const voce of voci) {
    const etichetta = gruppoGiorno(voce.aggiornata_il, adesso);
    const ultimo = gruppi[gruppi.length - 1];
    if (ultimo && ultimo.etichetta === etichetta) {
      ultimo.voci.push(voce);
    } else {
      gruppi.push({ etichetta, voci: [voce] });
    }
  }
  return gruppi;
}

// Ora "16:04": nelle liste dei giorni la data è già nel titolo del gruppo.
export function oraBreve(iso: string): string {
  return new Date(iso).toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
}

// Nomi dei livelli di ragionamento per l'utente. Un livello sconosciuto (es. "medium")
// resta com'è: meglio mostrarlo grezzo che inventare un'etichetta.
export function etichettaLivello(livello: string): string {
  const nomi: Record<string, string> = { off: "spento", on: "acceso" };
  return nomi[livello] ?? livello;
}

// Riga di fonte: "Linee guida CREA 2018 · direttiva 6 · sezione Dolci · pagina 87".
// Le parti assenti (null) vengono saltate, così non compaiono separatori vuoti.
export function descriviFonte(f: {
  documento: string;
  direttiva: string | null;
  sezione: string | null;
  pagina: number | null;
}): string {
  const parti = [
    f.documento,
    f.direttiva !== null ? `direttiva ${f.direttiva}` : null,
    f.sezione !== null ? `sezione ${f.sezione}` : null,
    f.pagina !== null ? `pagina ${f.pagina}` : null,
  ];
  return parti.filter((p): p is string => p !== null).join(" · ");
}
