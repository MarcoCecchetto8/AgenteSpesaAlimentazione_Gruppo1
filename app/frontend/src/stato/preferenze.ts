export type Tema = "chiaro" | "scuro";

// Tema di partenza: prima la scelta salvata, poi quella del sistema.
// Un valore salvato diverso da "chiaro"/"scuro" (file corrotto, vecchia versione) si ignora.
export function temaIniziale(salvato: string | null, preferisceScuro: boolean): Tema {
  if (salvato === "chiaro" || salvato === "scuro") return salvato;
  return preferisceScuro ? "scuro" : "chiaro";
}

// In navigazione privata o con i dati del sito bloccati localStorage lancia eccezioni:
// le due funzioni le assorbono, così l'app funziona comunque (la scelta non resta salvata).
export function leggiPreferenza(chiave: string): string | null {
  try {
    return localStorage.getItem(chiave);
  } catch {
    return null;
  }
}

export function salvaPreferenza(chiave: string, valore: string): void {
  try {
    localStorage.setItem(chiave, valore);
  } catch {
    // Niente da fare: la preferenza vale solo per questa sessione.
  }
}
