"use client";

import { Info } from "lucide-react";
import { useMemo, useState } from "react";
import { Card, CardHeader, EstadoVazio, Skeleton } from "@/components/ui/primitives";
import { BadgeTermometro, BarraAquecimento } from "@/components/ui/Termometro";
import { cn } from "@/lib/cn";
import { useFiltros } from "@/lib/filtros";
import { dias, num } from "@/lib/format";
import { useLiquidez } from "@/lib/queries";
import type { LiquidezBairro } from "@/types";

const ROTULO_TIPO: Record<string, string> = { casa: "Casas", apartamento: "Apartamentos", terreno: "Terrenos" };

/** Tipo exibido: o filtrado, senão o de maior estoque (evita misturar casa e terreno no mesmo bairro). */
function useTipoPadrao(linhas: LiquidezBairro[] | undefined) {
  return useMemo(() => {
    const porTipo = new Map<string, number>();
    (linhas ?? []).filter((l) => l.nivel === "cidade").forEach((l) =>
      porTipo.set(l.tipo_imovel, (porTipo.get(l.tipo_imovel) ?? 0) + l.estoque_ativo),
    );
    const tipos = [...porTipo.entries()].filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).map(([t]) => t);
    return tipos;
  }, [linhas]);
}

function linhaTempo(l: LiquidezBairro) {
  if (l.metodo === "giro" && l.tempo_mediano_ate_sair != null)
    return `saem em ~${dias(l.tempo_mediano_ate_sair)} · ${num(l.meses_de_estoque, 1)} meses de estoque`;
  return `no ar há ${dias(l.idade_mediana_estoque)} (mediana)`;
}

export function TermometroBairros() {
  const { filtros, q, setQ } = useFiltros();
  const { data, isPlaceholderData } = useLiquidez(filtros);
  const tipos = useTipoPadrao(data);
  const [tipoEscolhido, setTipo] = useState<string | null>(null);
  const [todos, setTodos] = useState(false);
  const tipo = tipoEscolhido && tipos.includes(tipoEscolhido) ? tipoEscolhido : tipos[0];

  const cidades = (data ?? []).filter((l) => l.nivel === "cidade" && l.tipo_imovel === tipo && l.estoque_ativo > 0);
  const bairros = (data ?? [])
    .filter((l) => l.nivel === "bairro" && l.tipo_imovel === tipo)
    .filter((l) => todos || l.termometro !== "Amostra pequena")
    .sort((a, b) => (b.indice_aquecimento ?? -1) - (a.indice_aquecimento ?? -1));
  const metodoGiro = bairros.some((b) => b.metodo === "giro");

  return (
    <Card className="overflow-hidden">
      <CardHeader
        titulo="Termômetro de bairros"
        sub="Onde os imóveis saem rápido (procurados) e onde ficam parados · clique para filtrar"
        acao={
          tipos.length > 1 && (
            <div className="flex rounded-lg border p-0.5">
              {tipos.map((t) => (
                <button
                  key={t}
                  onClick={() => setTipo(t)}
                  className={cn("h-7 rounded-md px-2.5 text-xs", t === tipo ? "bg-surface-2 font-medium" : "text-muted hover:text-text")}
                >
                  {ROTULO_TIPO[t] ?? t}
                </button>
              ))}
            </div>
          )
        }
      />

      {cidades.length > 0 && (
        <div className="mx-5 mt-3 flex flex-wrap gap-x-5 gap-y-1 rounded-xl bg-surface-2 px-3 py-2 text-xs text-muted">
          {cidades.map((c) => (
            <span key={c.cidade}>
              <b className="font-medium text-text">{c.cidade}</b> · {num(c.estoque_ativo)} no ar · {linhaTempo(c)}
            </span>
          ))}
        </div>
      )}

      {!data ? (
        <div className="space-y-2 p-5">{Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-11" />)}</div>
      ) : bairros.length === 0 ? (
        <div className="p-5"><EstadoVazio titulo="Sem bairros com amostra suficiente" texto="Precisamos de pelo menos 5 anúncios por bairro." /></div>
      ) : (
        <ul className={cn("mt-3 divide-y", isPlaceholderData && "opacity-60")}>
          {bairros.slice(0, 40).map((b) => (
            <li key={`${b.cidade}-${b.bairro}`}>
              <button
                onClick={() => b.bairro && setQ({ bairros: q.bairros.includes(b.bairro) ? q.bairros : [...q.bairros, b.bairro] })}
                className="grid w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1.5 px-5 py-2.5 text-left hover:bg-surface-2 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_auto]"
              >
                <span className="min-w-0">
                  <span className="block truncate text-sm font-medium">{b.bairro}</span>
                  <span className="block text-xs text-muted">{b.cidade} · {num(b.estoque_ativo)} no ar · {linhaTempo(b)}</span>
                </span>
                <span className="order-3 col-span-2 sm:order-none sm:col-span-1"><BarraAquecimento indice={b.indice_aquecimento} /></span>
                <BadgeTermometro valor={b.termometro} />
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 border-t px-5 py-3 text-xs text-muted">
        <span className="flex items-start gap-1.5">
          <Info size={13} className="mt-0.5 shrink-0" />
          {metodoGiro
            ? "Medido pelo giro: saídas por mês, meses de estoque e tempo até sair (re-anúncios não contam)."
            : "Medido pela idade do estoque: há quanto tempo os anúncios ativos estão no ar vs. a cidade. Com coleta diária, passa a medir o giro real (saídas e tempo até vender)."}
        </span>
        <button onClick={() => setTodos((v) => !v)} className="shrink-0 text-brand-strong hover:underline dark:text-brand">
          {todos ? "Ocultar bairros com poucos anúncios" : "Mostrar bairros com poucos anúncios"}
        </button>
      </div>
    </Card>
  );
}

/** Versão compacta para a visão geral: os mais quentes e os mais frios. */
export function TermometroResumo({ href }: { href: string }) {
  const { filtros } = useFiltros();
  const { data } = useLiquidez(filtros);
  const tipos = useTipoPadrao(data);
  const tipo = tipos[0];
  const validos = (data ?? [])
    .filter((l) => l.nivel === "bairro" && l.tipo_imovel === tipo && l.termometro !== "Amostra pequena")
    .sort((a, b) => (b.indice_aquecimento ?? 0) - (a.indice_aquecimento ?? 0));
  const quentes = validos.slice(0, 4);
  const frios = validos.slice(-3).reverse().filter((f) => !quentes.includes(f));

  const Linha = ({ l }: { l: LiquidezBairro }) => (
    <li className="flex items-center justify-between gap-3 py-1.5">
      <span className="min-w-0">
        <span className="block truncate text-sm">{l.bairro}</span>
        <span className="block text-[11px] text-muted">{linhaTempo(l)}</span>
      </span>
      <BadgeTermometro valor={l.termometro} />
    </li>
  );

  return (
    <Card className="pb-3">
      <CardHeader
        titulo="Onde está saindo mais rápido"
        sub={tipo ? `${ROTULO_TIPO[tipo] ?? tipo} · termômetro por bairro` : "Termômetro por bairro"}
        acao={<a href={href} className="text-xs font-medium text-brand-strong hover:underline dark:text-brand">Ver todos</a>}
      />
      {!data ? (
        <Skeleton className="mx-5 mt-3 h-56" />
      ) : validos.length === 0 ? (
        <p className="px-5 pt-4 text-sm text-muted">Ainda sem amostra suficiente por bairro.</p>
      ) : (
        <div className="mt-2 grid gap-x-6 px-5 sm:grid-cols-2">
          <ul className="divide-y">{quentes.map((l) => <Linha key={l.bairro} l={l} />)}</ul>
          <ul className="divide-y">{frios.map((l) => <Linha key={l.bairro} l={l} />)}</ul>
        </div>
      )}
    </Card>
  );
}
