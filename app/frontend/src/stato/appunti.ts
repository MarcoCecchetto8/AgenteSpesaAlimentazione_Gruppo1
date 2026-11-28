// Copia un testo negli appunti del sistema (UI-04). Restituisce true se è riuscita.
// Non lancia mai eccezioni: chi la chiama deve solo scegliere tra «Copiata» e «Copia non riuscita».
export async function copiaTesto(testo: string): Promise<boolean> {
  try {
    // Modo moderno. Il browser lo offre solo in un "contesto sicuro" (https o localhost):
    // se l'app è aperta da un altro dispositivo via http://192.168..., navigator.clipboard non c'è.
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(testo);
      return true;
    }
    return copiaConRipiego(testo);
  } catch {
    return false;
  }
}

// Ripiego per i contesti non sicuri: il vecchio metodo che copia "ciò che è selezionato".
// Mettiamo il testo in una textarea temporanea, la selezioniamo, copiamo e la togliamo.
// execCommand è dichiarato superato, ma i browser lo supportano ancora proprio per questo caso.
function copiaConRipiego(testo: string): boolean {
  // Il focus passa alla textarea: ricordiamo dove era, per rimetterlo lì
  // (chi usa la tastiera resta sul pulsante «Copia»).
  const primaDellaCopia = document.activeElement as HTMLElement | null;
  const area = document.createElement("textarea");
  area.value = testo;
  // readonly: su telefono non apre la tastiera. Fissa e trasparente: non si vede né sposta la pagina.
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.opacity = "0";
  document.body.appendChild(area);
  // Focus e selezione: execCommand("copy") copia la selezione dell'elemento attivo.
  area.focus();
  area.select();
  try {
    return document.execCommand("copy");
  } finally {
    area.remove();
    primaDellaCopia?.focus();
  }
}
