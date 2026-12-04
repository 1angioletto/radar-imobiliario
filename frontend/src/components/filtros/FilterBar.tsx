"use client";

import * as Popover from "@radix-ui/react-popover";
import { ChevronDown, X } from "lucide-react";
import { cn } from "@/lib/cn";
import { useFiltros } from "@/lib/filtros";
import { useFacets } from "@/lib/queries";
import MultiSelect from "./MultiSelect";

const capitalizar = (v: string) => v.charAt(0).toUpperCase() + v.slice(1);

function FiltroFaixa({
  rotulo, valor, onChange, sufixo, passos,
}: { rotulo: string; valor: number; onChange: (v: number) => void; sufixo: string; passos: number[] }) {
  const ativo = valor > 0;
  return (
    <Popover.Root>
      <Popover.Trigger
        className={cn(
          "inline-flex h-9 shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-sm transition-colors",
          ativo ? "border-brand/40 bg-brand-soft text-brand-strong dark:text-brand" : "bg-surface hover:bg-surface-2",
        )}
      >
        {ativo ? `${rotulo} ≥ ${valor}${sufixo}` : rotulo}
        <ChevronDown size={14} className="opacity-60" />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content align="start" sideOffset={6} className="z-50 w-72 rounded-xl border bg-surface p-4 shadow-card">
          <div className="mb-3 flex items-baseline justify-between">
            <span className="text-sm font-medium">{rotulo} mínimo</span>
            <span className="tabular text-sm font-semibold text-brand-strong dark:text-brand">{valor}{sufixo}</span>
          </div>
          <input
            type="range" min={0} max={100} step={5} value={valor}
            onChange={(e) => onChange(Number(e.target.value))}
            className="w-full accent-[var(--brand-strong)]"
          />
          <div className="mt-3 flex flex-wrap gap-1.5">
            {passos.map((p) => (
              <button
                key={p}
                onClick={() => onChange(p)}
                className={cn("rounded-full border px-2.5 py-1 text-xs", valor === p ? "border-brand-strong bg-brand-strong text-white" : "hover:bg-surface-2")}
              >
                {p === 0 ? "Qualquer" : `${p}${sufixo}`}
              </button>
            ))}
          </div>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}

export default function FilterBar() {
  const { q, setQ, ativos, limpar, modulo } = useFiltros();
  const { data: facets } = useFacets(modulo);

  return (
    <div className="-mx-1 flex items-center gap-2 overflow-x-auto px-1 py-1 [scrollbar-width:none]">
      <MultiSelect rotulo="Cidade" opcoes={facets?.cidades ?? []} selecionadas={q.cidades} onChange={(v) => setQ({ cidades: v })} />
      <MultiSelect rotulo="Bairro" opcoes={facets?.bairros ?? []} selecionadas={q.bairros} onChange={(v) => setQ({ bairros: v })} />
      <MultiSelect rotulo="Tipo" opcoes={facets?.tipos ?? []} selecionadas={q.tipos} onChange={(v) => setQ({ tipos: v })} formatar={capitalizar} />
      <MultiSelect
        rotulo="Classificação" opcoes={facets?.classificacoes ?? []}
        selecionadas={q.classificacoes} onChange={(v) => setQ({ classificacoes: v })}
      />
      <FiltroFaixa rotulo="Score" sufixo="" valor={q.score} onChange={(v) => setQ({ score: v })} passos={[0, 45, 65, 80]} />
      <FiltroFaixa rotulo="Desconto" sufixo="%" valor={q.desconto} onChange={(v) => setQ({ desconto: v })} passos={[0, 10, 20, 30]} />
      {ativos > 0 && (
        <button onClick={limpar} className="inline-flex h-9 shrink-0 items-center gap-1 rounded-full px-3 text-sm text-muted hover:text-text">
          <X size={14} /> Limpar ({ativos})
        </button>
      )}
    </div>
  );
}
