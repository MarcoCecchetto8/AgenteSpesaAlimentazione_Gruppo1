import type { Fonte } from "../api/tipi";

// Fonti citate sotto la risposta (UI-05). Solo `documento` è sempre presente.
export function Fonti({ fonti }: { fonti: Fonte[] }) {
  if (fonti.length === 0) return null;
  return (
    <div className="fonti">
      <strong>Fonti</strong>
      <ul>
        {fonti.map((f) => {
          // Mettiamo insieme solo i pezzi che esistono.
          const parti = [f.documento];
          if (f.direttiva !== null) parti.push(`direttiva ${f.direttiva}`);
          if (f.sezione !== null) parti.push(`sezione ${f.sezione}`);
          if (f.pagina !== null) parti.push(`pagina ${f.pagina}`);
          return (
            <li key={f.id}>
              {parti.join(" · ")}
              {f.url !== null && (
                <>
                  {" "}
                  <a href={f.url} target="_blank" rel="noopener noreferrer">
                    link
                  </a>
                </>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
