"use client";

import { ArrowRight, Building2, Flame, Percent, Ruler } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import BarrasHorizontais from "@/components/charts/BarrasHorizontais";
import PropertyCard, { PropertyCardSkeleton } from "@/components/imovel/PropertyCard";
import Kpi from "@/components/ui/Kpi";
import { Card, CardHeader, EstadoErro, PageHeader, Skeleton } from "@/components/ui/primitives";
import { useFiltros } from "@/lib/filtros";
import { moeda, num, pct } from "@/lib/format";
import { useBairros, useImoveis, useStats } from "@/lib/queries";

export default function VisaoGeral() {
  const { filtros, q, setQ } = useFiltros();
  const params = useSearchParams();
  const stats = useStats(filtros);
  const bairros = useBairros(filtros);
  const top = useImoveis(filtros, { page: 1, pageSize: 8, ordenar: "score", busca: "" });
  const k = stats.data?.kpis;

  if (stats.error) return <EstadoErro mensagem={(stats.error as Error).message} onRetry={() => stats.refetch()} />;

  const rankingBairros = (bairros.data ?? [])
    .filter((b) => b.qtd_imoveis >= 3 && (b.desconto_medio ?? 0) > 0)
    .sort((a, b) => (b.score_medio ?? 0) - (a.score_medio ?? 0))
    .slice(0, 8);

  return (
    <div className="space-y-8">
      <PageHeader
        titulo="Visão geral"
        sub="Imóveis à venda comparados com o preço/m² mediano da própria região."
      />

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi rotulo="Imóveis analisados" Icone={Building2} carregando={!k} valor={num(k?.total_imoveis)}
          detalhe={k && `${k.cidades} cidades · ${k.bairros} bairros`} />
        <Kpi rotulo="Oportunidades fortes" Icone={Flame} destaque carregando={!k} valor={num(k?.oportunidades_fortes)}
          detalhe={k && k.total_imoveis > 0 && `${pct((k.oportunidades_fortes / k.total_imoveis) * 100, 0)} do total`} />
        <Kpi rotulo="Desconto médio" Icone={Percent} carregando={!k} valor={pct(k?.desconto_medio)}
          detalhe="entre imóveis abaixo da mediana" />
        <Kpi rotulo="Preço/m² médio" Icone={Ruler} carregando={!k} valor={moeda(k?.preco_m2_medio)}
          detalhe={k && `${num(k.possiveis_duplicados)} anúncios duplicados`} />
      </div>

      <section className="space-y-4">
        <div className="flex items-end justify-between">
          <div>
            <h2 className="text-lg font-semibold tracking-tight">Melhores oportunidades agora</h2>
            <p className="text-sm text-muted">Maior score com os filtros atuais</p>
          </div>
          <Link href={`/oportunidades${params.size ? `?${params}` : ""}`} className="inline-flex items-center gap-1 text-sm font-medium text-brand-strong hover:underline dark:text-brand">
            Ver todas <ArrowRight size={15} />
          </Link>
        </div>
        <div className={`grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4 ${top.isPlaceholderData ? "opacity-60" : ""}`}>
          {top.data
            ? top.data.items.map((i) => <PropertyCard key={i.id_imovel} imovel={i} />)
            : Array.from({ length: 4 }).map((_, i) => <PropertyCardSkeleton key={i} />)}
        </div>
      </section>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="pb-3">
          <CardHeader titulo="Bairros com maior score médio" sub="Mínimo de 3 anúncios · clique para filtrar" />
          <div className="mt-3 px-3">
            {bairros.data ? (
              <BarrasHorizontais
                itens={rankingBairros.map((b) => ({ rotulo: b.bairro, sub: `${b.qtd_imoveis} imóveis · ${pct(b.desconto_medio, 0)} desc.`, valor: b.score_medio ?? 0 }))}
                formatar={(v) => num(v, 0)}
                onClick={(bairro) => setQ({ bairros: q.bairros.includes(bairro) ? q.bairros : [...q.bairros, bairro] })}
              />
            ) : <Skeleton className="mx-2 h-64" />}
          </div>
        </Card>
        <Card className="pb-3">
          <CardHeader titulo="Imóveis por cidade" sub="Score médio ao lado · clique para filtrar" />
          <div className="mt-3 px-3">
            {stats.data ? (
              <BarrasHorizontais
                itens={stats.data.por_cidade.map((c) => ({ rotulo: c.cidade, sub: `score ${num(c.score_medio, 0)}`, valor: c.qtd }))}
                cor="var(--accent)"
                onClick={(cidade) => setQ({ cidades: q.cidades.includes(cidade) ? q.cidades : [...q.cidades, cidade] })}
              />
            ) : <Skeleton className="mx-2 h-64" />}
          </div>
        </Card>
      </div>
    </div>
  );
}
