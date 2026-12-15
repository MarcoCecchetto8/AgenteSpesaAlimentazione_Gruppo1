import { Mascotte } from "./Mascotte";

// Saluto della chat vuota (spec grafica v3 §6): il sacchetto saluta, sotto una domanda e
// una riga che dice cosa si può chiedere. Le domande di esempio arrivano subito dopo (VistaChat).
export function Benvenuto() {
  return (
    <div className="benvenuto">
      <Mascotte stato="saluta" />
      <h2>Cosa mettiamo nel sacchetto?</h2>
      <p>Chiedimi di un prodotto confezionato, di un allergene o di quanto spesso mangiare un alimento.</p>
    </div>
  );
}
