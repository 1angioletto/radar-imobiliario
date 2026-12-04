"use client";

import { ArrowDown, ArrowUp } from "lucide-react";
import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import { TermometroBairros } from "@/components/charts/TermometroBairros";
import { Card, CardHeader, EstadoErro, EstadoVazio, PageHeader, Skeleton } from "@/components/ui/primitives";
import { cn } from "@/lib/cn";
import { useFiltros } from "@/lib/filtros";
import { moeda, num, pct } from "@/lib/format";
import { useBairros } from "@/lib/queries";
import type { BairroAgg } from "@/types";

const MatrizBairros = dynamic(() => import("@/components/charts/MatrizBairros"), { ssr: false, loading: () => <Skeleton className="h-[340px]" /> });

type Coluna = "score_medio" | "desconto_medio" | "qtd_imoveis" | "preco_m2_medio" | "preco_medio";
const COLUNAS: { chave: Coluna; rotulo: string; fmt: (b: BairroAgg) => string }[] = [
  { chave: "score_medio", rotulo: "Score", fmt: (b) => num(b.score_medio, 0) },
  { chave: "desconto_medio", rotulo: "Desconto", fmt: (b) => pct(b.desconto_medio, 0) },
  { chave: "qtd_imoveis", rotulo: "Imóveis", fmt: (b) => num(b.qtd_imoveis) },
  { chave: "preco_m2_medio", rotulo: "R$/m²", fmt: (b) => moeda(b.preco_m2_medio) },
  { chave: "preco_medio", rotulo: "Preço médio", fmt: (b) => moeda(b.preco_medio) },
];

export default function Regioes() {
  const { filtros, q, setQ } = useFiltros();
  const { data, error, refetch, isPlaceholderData } = useBairros(filtros);
  const [ordem, setOrdem] = useState<{ col: Coluna; asc: boolean }>({ col: "score_medio", asc: false });
  const [minimo, setMinimo] = useState(3);

  const linhas = useMemo(() => {
    const l = (data ?? []).filter((b) => b.qtd_imoveis >= minimo);
    return l.sort((a, b) => {
      const va = Number(a[ordem.col] ?? -Infinity), vb = Number(b[ordem.col] ?? -Infinity);
      return ordem.asc ? va - vb : vb - va;
    });
  }, [data, ordem, minimo]);

  const filtrarBairro = (bairro: string) =>
    setQ({ bairros: q.bairros.includes(bairro) ? q.bairros : [...q.bairros, bairro] });

  if (error) return <EstadoErro mensagem={(error as Error).message} onRetry={() => refetch()} />;

  return (
    <div className="space-y-6">
      <PageHeader titulo="Regiões" sub="Bairros mais procurados, com mais desconto e melhor score" />

      <TermometroBairros />

      <Card className="pb-2">
        <CardHeader titulo="Matriz de bairros" sub="Canto superior direito = mais desconto e maior score · tamanho = nº de imóveis · clique para filtrar" />
        <div className="px-2 pt-2">{data ? <MatrizBairros bairros={data} onSelecionar={filtrarBairro} /> : <Skeleton className="mx-3 h-[340px]" />}</div>
      </Card>

      <Card className="overflow-hidden">
        <CardHeader
          titulo="Ranking de bairros"
          sub={`${linhas.length} bairros`}
          acao={
            <label className="flex items-center gap-2 text-xs text-muted">
              Mín. de imóveis
              <select value={minimo} onChange={(e) => setMinimo(Number(e.target.value))} className="h-8 rounded-lg border bg-surface px-2 text-xs text-text">
                {[1, 3, 5, 10, 20].map((n) => <option key={n} value={n}>{n}</option>)}
              </select>
            </label>
          }
        />
        {data && linhas.length === 0 ? (
          <div className="p-5"><EstadoVazio /></div>
        ) : (
          <div className={cn("mt-4 overflow-x-auto", isPlaceholderData && "opacity-60")}>
            <table className="w-full min-w-[640px] text-sm">
              <thead>
                <tr className="border-y bg-surface-2 text-left text-xs text-muted">
                  <th className="px-5 py-2.5 font-medium">Bairro</th>
                  {COLUNAS.map((c) => (
                    <th key={c.chave} className="px-3 py-2.5 text-right font-medium">
                      <button
                        onClick={() => setOrdem((o) => ({ col: c.chave, asc: o.col === c.chave ? !o.asc : false }))}
                        className={cn("inline-flex items-center gap-1 hover:text-text", ordem.col === c.chave && "text-text")}
                      >
                        {c.rotulo}
                        {ordem.col === c.chave && (ordem.asc ? <ArrowUp size={12} /> : <ArrowDown size={12} />)}
                      </button>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(data ? linhas : []).slice(0, 60).map((b) => (
                  <tr key={b.cidade + b.bairro} onClick={() => filtrarBairro(b.bairro)} className="cursor-pointer border-b last:border-0 hover:bg-surface-2">
                    <td className="px-5 py-2.5">
                      <p className="font-medium">{b.bairro}</p>
                      <p className="text-xs text-muted">{b.cidade}</p>
                    </td>
                    {COLUNAS.map((c) => (
                      <td key={c.chave} className={cn("tabular px-3 py-2.5 text-right", c.chave === "desconto_medio" && (b.desconto_medio ?? 0) > 0 && "text-forte")}>
                        {c.fmt(b)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            {!data && <div className="space-y-2 p-5">{Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-10" />)}</div>}
          </div>
        )}
      </Card>
    </div>
  );
}
