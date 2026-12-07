"use client";

import { Check } from "lucide-react";
import { cn } from "@/lib/cn";
import { SEGMENTOS, type Segmento } from "@/lib/segmentos";

/** Escolha do perfil (cadastro e primeiro acesso). */
export default function SeletorSegmento({
  valor, onChange,
}: { valor: Segmento | null; onChange: (s: Segmento) => void }) {
  return (
    <div role="radiogroup" aria-label="Quem é você?" className="grid gap-2">
      {SEGMENTOS.map(({ id, rotulo, detalhe, Icone }) => {
        const ativo = valor === id;
        return (
          <button
            key={id}
            type="button"
            role="radio"
            aria-checked={ativo}
            onClick={() => onChange(id)}
            className={cn(
              "flex items-center gap-3 rounded-xl border bg-surface px-3.5 py-2.5 text-left transition-colors",
              ativo ? "border-brand-strong ring-2 ring-brand/25" : "hover:border-brand/40",
            )}
          >
            <span className={cn("grid size-9 shrink-0 place-items-center rounded-lg", ativo ? "bg-brand-strong text-white" : "bg-surface-2 text-muted")}>
              <Icone size={17} />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block text-sm font-medium">{rotulo}</span>
              <span className="block text-xs text-muted">{detalhe}</span>
            </span>
            {ativo && <Check size={16} className="shrink-0 text-brand-strong dark:text-brand" />}
          </button>
        );
      })}
    </div>
  );
}
