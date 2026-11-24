// Lettore del formato SSE (Server-Sent Events), scritto a mano.
//
// Il server manda testo fatto così, con una riga vuota tra un evento e l'altro:
//
//   event: testo_delta
//   data: {"testo":"ciao"}
//
// Il testo arriva a pezzi di dimensione qualsiasi (un pezzo può finire a metà
// di un evento), quindi teniamo un "buffer" e consegniamo solo gli eventi completi.

export interface EventoSse {
  evento: string;
  dati: string;
}

export class LettoreSse {
  // Testo ricevuto ma non ancora completo (manca la riga vuota finale).
  private buffer = "";

  aggiungi(pezzo: string): EventoSse[] {
    // Uniamo i fine riga "\r\n" in "\n": da qui in poi ne esiste uno solo.
    // Lo facciamo sul buffer intero, così funziona anche se "\r" e "\n"
    // arrivano in due pezzi diversi.
    this.buffer = (this.buffer + pezzo).replace(/\r\n/g, "\n");

    const blocchi = this.buffer.split("\n\n");
    // L'ultimo blocco è incompleto (o vuoto): lo teniamo per il prossimo pezzo.
    this.buffer = blocchi.pop() ?? "";

    const eventi: EventoSse[] = [];
    for (const blocco of blocchi) {
      const evento = leggiBlocco(blocco);
      if (evento !== null) eventi.push(evento);
    }
    return eventi;
  }
}

// Trasforma un blocco di righe in un evento; null se non contiene dati
// (per esempio un commento keep-alive).
function leggiBlocco(blocco: string): EventoSse | null {
  let evento = "message"; // nome predefinito dello standard SSE
  const righeDati: string[] = [];

  for (const riga of blocco.split("\n")) {
    if (riga.startsWith(":")) continue; // commento: si ignora
    if (riga.startsWith("event:")) {
      evento = riga.slice("event:".length).trim();
    } else if (riga.startsWith("data:")) {
      // Lo standard toglie un solo spazio dopo i due punti.
      righeDati.push(riga.slice("data:".length).replace(/^ /, ""));
    }
  }

  if (righeDati.length === 0) return null;
  // Più righe `data:` fanno un solo dato, separate da a capo.
  return { evento, dati: righeDati.join("\n") };
}
