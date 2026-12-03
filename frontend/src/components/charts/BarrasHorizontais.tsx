"use client";

import { num } from "@/lib/format";

/** Barras horizontais em HTML (leve, acessível e responsivo, sem lib de gráfico). */
export default function BarrasHorizontais({
  itens, formatar = (v) => num(v), cor = "var(--brand)", onClick,
}: {
  itens: { rotulo: string; sub?: string; valor: number }[];
  formatar?: (v: number) => string;
  cor?: string;
  onClick?: (rotulo: string) => void;
}) {
  const max = Math.max(...itens.map((i) => i.valor), 1);
  return (
    <ul className="space-y-1">
      {itens.map((i) => (
        <li key={i.rotulo + (i.sub ?? "")}>
          <button
            onClick={() => onClick?.(i.rotulo)}
            disabled={!onClick}
            className="grid w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 rounded-lg px-2 py-1.5 text-left enabled:hover:bg-surface-2"
          >
            <span className="min-w-0">
              <span className="block truncate text-sm">{i.rotulo}</span>
              <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-surface-2">
                <span className="block h-full rounded-full" style={{ width: `${(i.valor / max) * 100}%`, background: cor }} />
              </span>
            </span>
            <span className="tabular text-right text-sm font-medium">
              {formatar(i.valor)}
              {i.sub && <span className="block text-[11px] font-normal text-muted">{i.sub}</span>}
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}
