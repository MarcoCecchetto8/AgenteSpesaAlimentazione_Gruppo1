import type { ConversazioneSintesi } from "../api/tipi";
import { VoceConversazione } from "./VoceConversazione";

interface Props {
  conversazioni: ConversazioneSintesi[]; // già ordinate dalla più recente (lo fa il backend)
  apertaId: string | null;
  suNuova: () => void;
  suApri: (id: string) => void;
  suRinomina: (id: string, titolo: string) => Promise<void>;
  suElimina: (id: string) => void;
}

// Colonna di sinistra (UI-01, UI-02): non ha stato proprio sulla lista,
// mostra solo ciò che gli passa App.
export function BarraLaterale({ conversazioni, apertaId, suNuova, suApri, suRinomina, suElimina }: Props) {
  return (
    <aside className="barra-laterale">
      <button className="pulsante-nuova" onClick={suNuova}>
        Nuova conversazione
      </button>
      <ul className="elenco-conversazioni">
        {conversazioni.map((c) => (
          <VoceConversazione
            key={c.id}
            conversazione={c}
            aperta={c.id === apertaId}
            suApri={() => suApri(c.id)}
            suRinomina={(titolo) => suRinomina(c.id, titolo)}
            suElimina={() => suElimina(c.id)}
          />
        ))}
      </ul>
    </aside>
  );
}
