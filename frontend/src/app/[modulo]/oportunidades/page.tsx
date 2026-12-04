"use client";

import { ChevronLeft, ChevronRight, Search } from "lucide-react";
import { parseAsInteger, parseAsString, parseAsStringLiteral, useQueryStates } from "nuqs";
import { useEffect, useRef, useState } from "react";
import PropertyCard, { PropertyCardSkeleton } from "@/components/imovel/PropertyCard";
import { Button, EstadoErro, EstadoVazio, PageHeader } from "@/components/ui/primitives";
import { cn } from "@/lib/cn";
import { useFiltros } from "@/lib/filtros";
import { num } from "@/lib/format";
import { MODULOS } from "@/lib/modulos";
import { useImoveis } from "@/lib/queries";

const TODAS_ORDENS = ["score", "desconto", "rentabilidade", "preco_asc", "preco_desc"] as const;

const POR_PAGINA = 24;

export default function Oportunidades() {
  const { filtros, modulo } = useFiltros();
  const cfg = MODULOS[modulo];
  const [{ busca, ordenar, page }, setQ] = useQueryStates(
    {
      busca: parseAsString.withDefault(""),
      ordenar: parseAsStringLiteral(TODAS_ORDENS).withDefault("score"),
      page: parseAsInteger.withDefault(1),
    },
    { history: "replace" },
  );
  const [texto, setTexto] = useState(busca);

  useEffect(() => {
    const t = setTimeout(() => texto !== busca && setQ({ busca: texto || null, page: null }), 350);
    return () => clearTimeout(t);
  }, [texto, busca, setQ]);

  // filtro novo → volta à página 1 (mas respeita ?page= de um link aberto)
  const filtrosChave = JSON.stringify(filtros);
  const primeira = useRef(true);
  useEffect(() => {
    if (primeira.current) { primeira.current = false; return; }
    setQ({ page: null });
  }, [filtrosChave, setQ]);

  const { data, error, isPlaceholderData, refetch } = useImoveis(filtros, {
    page, pageSize: POR_PAGINA, busca,
    // ordenação que não existe no módulo (ex.: rentabilidade no aluguel) cai no score
    ordenar: cfg.ordens.some((o) => o.valor === ordenar) ? ordenar : "score",
  });

  const irPara = (p: number) => {
    setQ({ page: p > 1 ? p : null });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        titulo={`Oportunidades · ${cfg.rotulo}`}
        sub={data ? `${num(data.total)} imóveis encontrados` : "Buscando imóveis..."}
      />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <label className="relative flex-1">
          <Search size={16} className="absolute top-1/2 left-3.5 -translate-y-1/2 text-muted" />
          <input
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder="Buscar por título, bairro, cidade... (ex.: piscina)"
            className="h-10 w-full rounded-xl border bg-surface pr-3 pl-10 text-sm outline-none placeholder:text-muted focus:border-brand/50"
          />
        </label>
        <div className="flex gap-1 overflow-x-auto rounded-xl border bg-surface p-1">
          {cfg.ordens.map((o) => (
            <button
              key={o.valor}
              onClick={() => setQ({ ordenar: o.valor === "score" ? null : o.valor, page: null })}
              className={cn(
                "h-8 shrink-0 rounded-lg px-3 text-xs font-medium transition-colors",
                ordenar === o.valor ? "bg-brand-strong text-white" : "text-muted hover:text-text",
              )}
            >
              {o.rotulo}
            </button>
          ))}
        </div>
      </div>

      {error ? (
        <EstadoErro mensagem={(error as Error).message} onRetry={() => refetch()} />
      ) : data && data.total === 0 ? (
        <EstadoVazio />
      ) : (
        <div className={cn("grid grid-cols-1 gap-4 transition-opacity sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4", isPlaceholderData && "opacity-60")}>
          {data
            ? data.items.map((i) => <PropertyCard key={i.id_imovel} imovel={i} />)
            : Array.from({ length: 8 }).map((_, i) => <PropertyCardSkeleton key={i} />)}
        </div>
      )}

      {data && data.pages > 1 && (
        <nav className="flex items-center justify-center gap-3 pt-2">
          <Button tamanho="sm" disabled={page <= 1} onClick={() => irPara(page - 1)}><ChevronLeft size={15} /> Anterior</Button>
          <span className="tabular text-sm text-muted">Página {page} de {data.pages}</span>
          <Button tamanho="sm" disabled={page >= data.pages} onClick={() => irPara(page + 1)}>Próxima <ChevronRight size={15} /></Button>
        </nav>
      )}
    </div>
  );
}
