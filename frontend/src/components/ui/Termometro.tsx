import { Flame, Snowflake, ThermometerSun } from "lucide-react";
import { cn } from "@/lib/cn";
import type { Termometro } from "@/types";

/** Cores do termômetro: quente = laranja, morno = amarelo, frio = azul. */
export const COR_TERMOMETRO: Record<Termometro, string> = {
  Quente: "#ea580c",
  Morno: "#d97706",
  Frio: "#0284c7",
  "Amostra pequena": "var(--sem)",
};

const ICONE = { Quente: Flame, Morno: ThermometerSun, Frio: Snowflake, "Amostra pequena": ThermometerSun };

export function BadgeTermometro({ valor, className }: { valor: Termometro | string | null; className?: string }) {
  const t = (valor ?? "Amostra pequena") as Termometro;
  const cor = COR_TERMOMETRO[t] ?? COR_TERMOMETRO["Amostra pequena"];
  const Icone = ICONE[t] ?? ThermometerSun;
  return (
    <span
      className={cn("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold", className)}
      style={{ color: cor, background: `color-mix(in srgb, ${cor} 14%, transparent)` }}
    >
      <Icone size={12} /> {t}
    </span>
  );
}

/** Barra 0–100 em gradiente frio → quente, com marcador no índice. */
export function BarraAquecimento({ indice }: { indice: number | null }) {
  if (indice == null) return <div className="h-1.5 rounded-full bg-surface-2" />;
  return (
    <div className="relative h-1.5 rounded-full bg-gradient-to-r from-sky-500/70 via-amber-500/70 to-orange-600/80">
      <span
        className="absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-surface bg-text shadow"
        style={{ left: `${Math.max(0, Math.min(100, indice))}%` }}
      />
    </div>
  );
}
