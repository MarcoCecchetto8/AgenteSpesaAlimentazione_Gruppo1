// Saluto della chat vuota (spec §8). Il testo è una frase sola: la «B» sta in uno <span>
// senza spazi attorno, così i lettori di schermo leggono "Benvenuto" come una parola intera.
export function Benvenuto() {
  return (
    <h2 className="benvenuto">
      <span className="iniziale">B</span>envenuto, accomodati a tavola.
    </h2>
  );
}
