// La mascotte: un sacchetto di carta kraft della bottega visto di tre quarti (spec grafica v3 §5),
// con il soffietto laterale, due manici di carta ritorta e il timbrino verde della bottega.
// Disegnata in SVG nel codice, così:
// - prende i colori dal tema (variabili CSS --sacchetto, --sacchetto-ombra, --sacchetto-interno,
//   --sacchetto-chiaro, --sacchetto-tratto, --sacchetto-manico, --sacchetto-torsione, --timbro);
// - resta nitida a qualsiasi misura, dal marchio nella barra (36px) al benvenuto (112px);
// - si anima con il CSS (stili.css, sezione «Mascotte»), senza librerie.
//
// Stati:
// - "saluta": benvenuto della chat vuota e presentazione. Un saltello e un dondolio, poi sbatte gli occhi.
// - "attesa": l'agente sta lavorando (UI-04). Il sacchetto fruscia e si riempie: un prodotto per
//   ogni passaggio concluso (prop `pieni`), così l'attesa si legge anche senza leggere il testo.
// - "ferma": a riposo (marchio nella barra, nessuna conversazione aperta).
//
// È sempre decorativa (aria-hidden): lo stato lo dice il testo accanto, per esempio il
// role="status" dell'attesa. Uno screen reader non deve leggere «sacchetto, mela, baguette…».
//
// Ordine del disegno (chi è disegnato dopo copre chi viene prima): ombra sul banco, manico
// dietro, bocca del sacchetto, PRODOTTI, manico davanti, soffietto, facciata con la faccia.
// Così i prodotti sembrano davvero dentro: la facciata li copre dalla bocca in giù.

import { useEffect, useState } from "react";

export type StatoMascotte = "saluta" | "attesa" | "ferma";

// Quanti prodotti al massimo stanno nel sacchetto: oltre, il sacchetto resta pieno.
export const MASSIMO_PRODOTTI = 5;

// Bordo superiore della facciata, seghettato come la carta tagliata: 16 dentini da 2 tra x 11 e x 43.
const SEGHETTATO = Array.from({ length: 16 }, (_, i) => `L${13 + i * 2} ${i % 2 === 0 ? 20.2 : 22}`).join(" ");
const FACCIATA = `M11 22 ${SEGHETTATO} L44 67.5 H11 Z`;

// Manico di carta ritorta: un tratto scuro largo e, sopra, un tratto chiaro tratteggiato più
// sottile, che sembra la torsione della carta.
function Manico({ d }: { d: string }) {
  return (
    <>
      <path d={d} fill="none" stroke="var(--sacchetto-manico)" strokeWidth="3.4" strokeLinecap="round" />
      <path d={d} fill="none" stroke="var(--sacchetto-torsione)" strokeWidth="1.5" strokeLinecap="round" strokeDasharray="2.2 1.6" />
    </>
  );
}

// I prodotti che spuntano dal sacchetto, nell'ordine in cui entrano. Colori fissi (non del tema):
// sono oggetti illustrati, non colori dell'interfaccia. Ogni prodotto è spostato (translate) su un
// gruppo INTERNO: sul gruppo esterno .prodotto l'animazione d'entrata (CSS transform) lo cancellerebbe.
const PRODOTTI = [
  // 1. baguette, inclinata, con i tagli sulla crosta
  <g key="baguette" className="prodotto">
    <g transform="translate(2 4) rotate(20 38 15)">
      <rect x="34" y="0" width="8" height="30" rx="4" fill="#e6b86c" stroke="var(--sacchetto-tratto)" strokeWidth="1.6" />
      <path d="M37.2 5.5l3 2M36.4 10.5l3 2M35.6 15.5l3 2" stroke="#9a6328" strokeWidth="1.3" strokeLinecap="round" />
    </g>
  </g>,
  // 2. mela verde, con il riflesso e la foglia
  <g key="mela" className="prodotto">
    <g transform="translate(1 0)">
      <circle cx="20" cy="16" r="6.6" fill="#a3c96f" stroke="var(--sacchetto-tratto)" strokeWidth="1.6" />
      <circle cx="17.6" cy="13.6" r="1.6" fill="#ffffff" opacity="0.55" />
      <path d="M20 9.6q0-2.6 1.8-4" fill="none" stroke="var(--sacchetto-tratto)" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M21.4 7.8q3.8-2.4 5.8 0q-2.9 2.4-5.8 0z" fill="#5f8f3a" stroke="var(--sacchetto-tratto)" strokeWidth="1.1" strokeLinejoin="round" />
    </g>
  </g>,
  // 3. brick di latte con il tetto a capanna e la fascia verde
  <g key="latte" className="prodotto">
    <g transform="translate(3 5)">
      <path d="M42 9l4.2-4.6 4.2 4.6v15h-8.4z" fill="#ffffff" stroke="var(--sacchetto-tratto)" strokeWidth="1.6" strokeLinejoin="round" />
      <rect x="42" y="13.5" width="8.4" height="3.6" fill="#1e5e4a" />
    </g>
  </g>,
  // 4. porro: gambo bianco, foglie verdi
  <g key="porro" className="prodotto">
    <g transform="translate(4 3) rotate(-14 28 14)">
      <rect x="25.5" y="11" width="5" height="16" rx="2" fill="#f4f1e6" stroke="var(--sacchetto-tratto)" strokeWidth="1.5" />
      <path d="M26 12l-2-10M28 12l0-11M30 12l2.5-9" stroke="#5f8f3a" strokeWidth="2.3" strokeLinecap="round" />
    </g>
  </g>,
  // 5. pacco di biscotti con il timbro della bottega
  <g key="biscotti" className="prodotto">
    <g transform="translate(0 -2)">
      <rect x="11.5" y="13" width="11" height="13" rx="1.5" fill="#f7e6c4" stroke="var(--sacchetto-tratto)" strokeWidth="1.5" />
      <circle cx="17" cy="19" r="3" fill="none" stroke="#1e5e4a" strokeWidth="1.3" />
    </g>
  </g>,
];

interface Props {
  stato: StatoMascotte;
  pieni?: number; // prodotti nel sacchetto (solo in "attesa"): da 0 a MASSIMO_PRODOTTI
  className?: string;
}

// Festa del sacchetto (easter egg): chiunque chiami festaDelSacchetto() manda un evento alla
// finestra; ogni mascotte visibile lo ascolta e per DURATA_FESTA_MS si riempie di tutta la spesa,
// salta e fa gli occhi felici, poi torna al suo stato. Un evento della finestra evita di passare
// props attraverso mezza app: chi la scatena (campo di testo, benvenuto) non sa dove sono le mascotte.
export const EVENTO_FESTA = "festa-del-sacchetto";
export const DURATA_FESTA_MS = 2600;
export function festaDelSacchetto() {
  window.dispatchEvent(new Event(EVENTO_FESTA));
}

// Data «dopo Kirk» (richiesta dell'utente, spec grafica v3 §5): scrivendo «charlie kirk» nel campo,
// per DURATA_DATA_MS al posto della faccia della mascotte compare il tempo passato dalla morte di
// Charlie Kirk (10 settembre 2025) nella forma giorni.mesi.anni seguita da «D.K.» (dopo Kirk).
export const EVENTO_DATA_DK = "data-dopo-kirk";
export const DURATA_DATA_MS = 4000;
const GIORNO_ZERO = { anno: 2025, mese: 9, giorno: 10 };
export function mostraDataDopoKirk() {
  window.dispatchEvent(new Event(EVENTO_DATA_DK));
}
// Differenza tra due date in anni, mesi e giorni, come si fa a mano: si sottrae campo per campo e,
// se un campo va sotto zero, si «prende in prestito» dal campo più grande (un mese = i giorni del
// mese precedente, un anno = 12 mesi). Esempio: dal 10/09/2025 al 15/12/2026 → 5.3.1 D.K.
export function dataDopoKirk(oggi: Date): string {
  let anni = oggi.getFullYear() - GIORNO_ZERO.anno;
  let mesi = oggi.getMonth() + 1 - GIORNO_ZERO.mese;
  let giorni = oggi.getDate() - GIORNO_ZERO.giorno;
  if (giorni < 0) {
    mesi -= 1;
    giorni += new Date(oggi.getFullYear(), oggi.getMonth(), 0).getDate(); // giorni del mese precedente
  }
  if (mesi < 0) {
    anni -= 1;
    mesi += 12;
  }
  return `${giorni}.${mesi}.${anni} D.K.`;
}

export function Mascotte({ stato, pieni = 0, className }: Props) {
  const [festa, setFesta] = useState(false);
  const [dataDK, setDataDK] = useState<string | null>(null);
  useEffect(() => {
    let timer: number | undefined;
    function suData() {
      setDataDK(dataDopoKirk(new Date()));
      window.clearTimeout(timer);
      timer = window.setTimeout(() => setDataDK(null), DURATA_DATA_MS);
    }
    window.addEventListener(EVENTO_DATA_DK, suData);
    return () => {
      window.removeEventListener(EVENTO_DATA_DK, suData);
      window.clearTimeout(timer);
    };
  }, []);
  useEffect(() => {
    let timer: number | undefined;
    function suFesta() {
      setFesta(true);
      window.clearTimeout(timer); // una seconda festa durante la prima la allunga, non la spezza
      timer = window.setTimeout(() => setFesta(false), DURATA_FESTA_MS);
    }
    window.addEventListener(EVENTO_FESTA, suFesta);
    return () => {
      window.removeEventListener(EVENTO_FESTA, suFesta);
      window.clearTimeout(timer);
    };
  }, []);

  // In festa il sacchetto è pieno; in attesa entrano i prodotti dei passaggi conclusi;
  // negli altri stati è vuoto.
  const quanti = festa ? MASSIMO_PRODOTTI : stato === "attesa" ? Math.max(0, Math.min(pieni, MASSIMO_PRODOTTI)) : 0;
  return (
    <svg
      className={`mascotte mascotte-${festa ? "festa" : stato}${className ? ` ${className}` : ""}`}
      viewBox="0 0 64 72"
      aria-hidden="true"
      focusable="false"
      data-pieni={quanti}
    >
      {/* Ombra morbida sul banco: fuori dal gruppo che dondola, resta ferma a terra. */}
      <ellipse cx="33" cy="68.8" rx="23" ry="2.3" fill="#2b2118" opacity="0.13" />
      <g className="sacchetto">
        {/* Manico dietro: più in alto e spostato a destra, dà la profondità della vista di tre quarti. */}
        <Manico d="M28 20C28 7.5 46 7.5 46 19" />
        {/* Bocca del sacchetto: l'interno scuro visto dall'alto. */}
        <path d="M11 22L22 18.6H54L43 22Z" fill="var(--sacchetto-interno)" stroke="var(--sacchetto-tratto)" strokeWidth="1.6" strokeLinejoin="round" />
        {/* Ogni prodotto è montato solo quando arriva: così la sua animazione d'entrata parte allora. */}
        {PRODOTTI.slice(0, quanti)}
        <Manico d="M17 23C17 7 37 7 37 23" />
        {/* Soffietto laterale, più scuro, con la piega a V in alto e la piega centrale. */}
        <path d="M43 22L54 18.6L55 63.5L44 67.5Z" fill="var(--sacchetto-ombra)" stroke="var(--sacchetto-tratto)" strokeWidth="1.8" strokeLinejoin="round" />
        <path d="M43 22L48.6 26.4L54 18.6M48.6 26.4L49.6 65.4" fill="none" stroke="var(--sacchetto-interno)" strokeWidth="1.2" strokeLinejoin="round" />
        {/* Facciata con il bordo seghettato e la piega del fondo. */}
        <path d={FACCIATA} fill="var(--sacchetto)" stroke="var(--sacchetto-tratto)" strokeWidth="1.9" strokeLinejoin="round" />
        <path d="M11.6 61.5H43.7" stroke="var(--sacchetto-ombra)" strokeWidth="1.1" />
        {/* Al posto della faccia, la data «dopo Kirk» su due righe (vedi dataDopoKirk). */}
        {dataDK !== null && (
          <text className="data-dk" x="27.5" y="42" textAnchor="middle">
            <tspan x="27.5">{dataDK.replace(" D.K.", "")}</tspan>
            <tspan x="27.5" dy="7.5">D.K.</tspan>
          </text>
        )}
        {/* Faccia: guance rosate, occhi con il riflesso (sbattono, vedi CSS) e sorriso. */}
        {dataDK === null && (
          <>
            <ellipse cx="18.6" cy="46.2" rx="2.7" ry="1.7" fill="#ec9b83" opacity="0.75" />
            <ellipse cx="36" cy="46.2" rx="2.7" ry="1.7" fill="#ec9b83" opacity="0.75" />
          </>
        )}
        {/* I riflessi stanno nel gruppo degli occhi: quando gli occhi si chiudono, si chiudono anche loro. */}
        {dataDK !== null ? null : festa ? (
          // In festa gli occhi sono due archetti all'insù: il sacchetto «ride».
          <path className="occhi-felici" d="M20.4 41.6Q22.6 38.6 24.8 41.6M29.8 41.6Q32 38.6 34.2 41.6" fill="none" stroke="var(--sacchetto-tratto)" strokeWidth="1.8" strokeLinecap="round" />
        ) : (
          <g className="occhi">
            <ellipse cx="22.6" cy="40.6" rx="2.25" ry="2.85" fill="var(--sacchetto-tratto)" />
            <ellipse cx="32" cy="40.6" rx="2.25" ry="2.85" fill="var(--sacchetto-tratto)" />
            <circle cx="23.3" cy="39.6" r="0.85" fill="#ffffff" />
            <circle cx="32.7" cy="39.6" r="0.85" fill="#ffffff" />
          </g>
        )}
        {dataDK === null && (
          <path d="M24.8 45.6Q27.3 49.2 29.8 45.6" fill="none" stroke="var(--sacchetto-tratto)" strokeWidth="1.8" strokeLinecap="round" />
        )}
        {/* Timbrino della bottega: un cerchio con un rametto, nel verde del timbro. */}
        <circle cx="37.3" cy="56" r="3.4" fill="none" stroke="var(--timbro)" strokeWidth="1.1" />
        <path d="M37.3 58.2v-3.6M37.3 55.6q-1.9-.3-2-2q1.8 0 2 2M37.3 55.6q1.9-.3 2-2q-1.8 0-2 2" fill="none" stroke="var(--timbro)" strokeWidth="0.9" strokeLinecap="round" />
      </g>
    </svg>
  );
}
