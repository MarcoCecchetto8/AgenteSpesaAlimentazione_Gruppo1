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
  const chiusi = passaggi.filter((p) => p.durata_ms !== null);
  const durata =
    chiusi.length === 0
      ? 0
      : Math.max(...chiusi.map((p) => p.inizio_ms + (p.durata_ms ?? 0))) -
        Math.min(...chiusi.map((p) => p.inizio_ms));
  return `${conteggioPassaggi(passaggi)} · ${formattaDurata(durata)}`;
}

// Prima parte della riga riassuntiva, senza durata: "9 passaggi · 4 strumenti".
// Durante la generazione la riga usa questa più un cronometro che corre (ListaPassaggi):
// la durata dei soli passaggi chiusi resterebbe ferma su "0,00 s" e sembrerebbe un blocco.
export function conteggioPassaggi(passaggi: { tipo: string }[]): string {
  const strumenti = passaggi.filter((p) => p.tipo === "strumento").length;
  const nPassaggi = `${passaggi.length} ${passaggi.length === 1 ? "passaggio" : "passaggi"}`;
  const nStrumenti = `${strumenti} ${strumenti === 1 ? "strumento" : "strumenti"}`;
  return `${nPassaggi} · ${nStrumenti}`;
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

// Toglie accenti e maiuscole: "Perché" -> "perche". NFD separa la lettera dal suo accento
// ("é" diventa "e" + accento a parte); poi si cancellano gli accenti (U+0300–U+036F).
function senzaAccenti(testo: string): string {
  return testo.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

// Testo cercato nella forma usata per il confronto: niente accenti, maiuscole e spazi ai lati
// (spec esempi-cerca-copia §3.2). Così «perche» trova «Perché».
export function normalizzaRicerca(testo: string): string {
  return senzaAccenti(testo).trim();
}

// Dove sta la ricerca nel titolo ORIGINALE (per il <mark>), oppure null se non c'è.
// Non basta cercare nel titolo normalizzato e usare quella posizione: se il titolo è in NFD
// (lettera + accento separati) l'accento sparisce e le posizioni si spostano. Allora si
// normalizza una lettera alla volta e si ricorda da quale lettera originale viene ogni
// carattere (`origine`).
export function trovaInTitolo(titolo: string, ricerca: string): { inizio: number; fine: number } | null {
  const cercato = normalizzaRicerca(ricerca);
  if (cercato === "") return null;
  let normale = "";
  const origine: number[] = [];
  for (let i = 0; i < titolo.length; i++) {
    for (const carattere of senzaAccenti(titolo[i])) {
      normale += carattere;
      origine.push(i);
    }
  }
  const posizione = normale.indexOf(cercato);
  if (posizione === -1) return null;
  // fine esclusa, come in slice(): l'ultima lettera trovata più uno.
  return { inizio: origine[posizione], fine: origine[posizione + cercato.length - 1] + 1 };
}

// Ora "16:04": nelle liste dei giorni la data è già nel titolo del gruppo.
export function oraBreve(iso: string): string {
  return new Date(iso).toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
}

// I quattro livelli di intensità di pensiero, uguali per ogni modello che ragiona
// (ADR-010). `valore` è quello del contratto, inviato all'agente; `etichetta` è
// quella che legge l'utente. L'ordine è quello dei pulsanti nel menu.
export const LIVELLI_PENSIERO: { valore: string; etichetta: string }[] = [
  { valore: "off", etichetta: "off" },
  { valore: "low", etichetta: "bassa" },
  { valore: "medium", etichetta: "media" },
  { valore: "high", etichetta: "alta" },
];

// Il livello da mostrare per un modello che ragiona. Le conversazioni salvate prima
// di ADR-010 possono avere "on" (o nessun livello): per la nuova regola non è valido,
// quindi si mostra il predefinito "medium".
export function livelloValido(valore: string | null): string {
  const trovato = LIVELLI_PENSIERO.find((l) => l.valore === valore);
  return trovato ? trovato.valore : "medium";
}

// Vero se la conversazione aperta ha un livello da correggere: il suo modello ragiona ma
// il livello salvato non è uno dei quattro (es. "on" di prima di ADR-010, o null). Allora
// l'App lo salva come "medium", così all'agente arriva lo stesso livello che vede l'utente.
// Senza elenco modelli, o con un modello che non c'è più, non si sa se ragiona: si lascia stare.
// I tipi elencano solo i campi usati, così nei test bastano oggetti piccoli.
export function livelloDaNormalizzare(
  conversazione: { modello_id: string | null; livello_ragionamento: string | null } | null,
  modelli: { id: string; ragionamento: unknown }[] | null,
): boolean {
  if (conversazione === null || modelli === null) return false;
  const modello = modelli.find((m) => m.id === conversazione.modello_id);
  if (modello === undefined || modello.ragionamento === null) return false;
  return !LIVELLI_PENSIERO.some((l) => l.valore === conversazione.livello_ragionamento);
}

// Nome del livello per l'utente ("medium" -> "media"). Un valore sconosciuto (es. "on"
// salvato in un messaggio vecchio) resta com'è: meglio mostrarlo grezzo che inventarlo.
export function etichettaLivello(livello: string): string {
  return LIVELLI_PENSIERO.find((l) => l.valore === livello)?.etichetta ?? livello;
}

// Una parola che indica la taglia del modello: "9B", "24B", "E2B", "A2B", "1.5B".
// Una lettera facoltativa, un numero (anche con decimali) e la B di "billion".
const TAGLIA = /^[A-Za-z]?\d+(\.\d+)?B$/i;

// Nome breve per la pillola: "Gemma 4 E2B" -> "Gemma 4", "Lfm2 24B A2B" -> "Lfm2".
// Si tolgono le taglie solo dalla FINE: ci si ferma alla prima parola che non lo è,
// così "Qwen3.8 27B UD" resta intero. Se non resta nulla ("9B") si tiene la prima parola.
export function nomeBreve(nome: string): string {
  const parole = nome.split(" ").filter((p) => p !== "");
  let fine = parole.length;
  while (fine > 0 && TAGLIA.test(parole[fine - 1])) fine--;
  if (fine === 0) return parole[0] ?? nome;
  return parole.slice(0, fine).join(" ");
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
