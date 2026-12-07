"use client";

import { Bath, BedDouble, Calendar, Car, ChevronLeft, ChevronRight, ExternalLink, MapPin, Ruler, TrendingDown, User } from "lucide-react";
import { useState } from "react";
import { BadgeClassificacao, ScoreRing, Skeleton } from "@/components/ui/primitives";
import { Sheet } from "@/components/ui/Sheet";
import { BadgeTermometro } from "@/components/ui/Termometro";
import { classificacaoTom, COR_TOM, dias, moeda, num, pct } from "@/lib/format";
import { MODULOS } from "@/lib/modulos";
import { useImovel } from "@/lib/queries";
import type { ImovelDetalhe } from "@/types";
import Foto from "./Foto";
import PropertyCard from "./PropertyCard";
import { useAbrirImovel } from "./useAbrirImovel";

const COMPOSICAO: { chave: keyof ImovelDetalhe["composicao_score"]; rotulo: string; max: number; dica: string }[] = [
  { chave: "preco", rotulo: "Preço vs. região", max: 45, dica: "Desconto do preço/m² sobre a mediana" },
  { chave: "queda", rotulo: "Queda de preço", max: 15, dica: "Redução no preço anunciado" },
  { chave: "dados", rotulo: "Confiabilidade", max: 15, dica: "Amostra do bairro, fotos e dados completos" },
  { chave: "liquidez", rotulo: "Liquidez do bairro", max: 10, dica: "Volume de anúncios no bairro" },
  { chave: "duplicidade", rotulo: "Exclusividade", max: 10, dica: "Menor preço entre anúncios iguais" },
  { chave: "tempo", rotulo: "Tempo anunciado", max: 5, dica: "Mais tempo, mais espaço para negociar" },
];

function Galeria({ imagens, titulo }: { imagens: string[]; titulo: string }) {
  const [i, setI] = useState(0);
  const total = imagens.length;
  if (!total) return <Foto src={null} alt="" className="aspect-[16/10] w-full" />;
  const ir = (d: number) => setI((v) => (v + d + total) % total);
  return (
    <div className="relative aspect-[16/10] w-full bg-black">
      <Foto key={imagens[i]} src={imagens[i]} alt={titulo} className="size-full object-contain" />
      {total > 1 && (
        <>
          <button onClick={() => ir(-1)} className="absolute top-1/2 left-3 grid size-9 -translate-y-1/2 place-items-center rounded-full bg-black/50 text-white backdrop-blur hover:bg-black/70" aria-label="Foto anterior"><ChevronLeft size={18} /></button>
          <button onClick={() => ir(1)} className="absolute top-1/2 right-3 grid size-9 -translate-y-1/2 place-items-center rounded-full bg-black/50 text-white backdrop-blur hover:bg-black/70" aria-label="Próxima foto"><ChevronRight size={18} /></button>
          <span className="tabular absolute bottom-3 left-3 rounded-full bg-black/60 px-2.5 py-1 text-xs text-white">{i + 1} / {total}</span>
        </>
      )}
    </div>
  );
}

function Info({ Icone, rotulo, valor }: { Icone: React.ElementType; rotulo: string; valor: React.ReactNode }) {
  return (
    <div className="rounded-xl bg-surface-2 px-3 py-2.5">
      <p className="flex items-center gap-1.5 text-[11px] text-muted"><Icone size={12} /> {rotulo}</p>
      <p className="tabular mt-0.5 text-sm font-medium">{valor}</p>
    </div>
  );
}

function Conteudo({ d }: { d: ImovelDetalhe }) {
  const tom = classificacaoTom(d.classificacao);
  const regiao = d.criterio_comparacao === "bairro" ? `bairro ${d.bairro}` : `município de ${d.cidade}`;
  const desconto = d.percentual_abaixo_mediana ?? 0;
  const barraMax = Math.max(d.preco_m2 ?? 0, d.mediana_preco_m2_regiao ?? 0) || 1;
  const cfg = MODULOS[d.finalidade === "aluguel" ? "aluguel" : "venda"];

  return (
    <>
      <Galeria imagens={d.imagens} titulo={d.titulo ?? "Imóvel"} />
      <div className="space-y-6 p-5 sm:p-6">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <BadgeClassificacao valor={d.classificacao} />
            <h2 className="mt-2 text-lg leading-snug font-semibold">{d.titulo}</h2>
            <p className="mt-1 flex items-center gap-1 text-sm text-muted">
              <MapPin size={14} className="shrink-0" /> {d.endereco_texto ?? `${d.bairro ?? "—"}, ${d.cidade}`}
            </p>
          </div>
          <ScoreRing score={d.score} classificacao={d.classificacao} tamanho={58} />
        </div>

        <div className="flex flex-wrap items-end gap-x-4 gap-y-1">
          <p className="tabular text-3xl font-semibold tracking-tight">{cfg.precoCompleto(d.preco)}</p>
          {d.preco_anterior && d.preco_anterior > (d.preco ?? 0) && (
            <p className="tabular flex items-center gap-1 pb-1 text-sm text-muted">
              <span className="line-through">{moeda(d.preco_anterior)}</span>
              <span className="flex items-center gap-0.5 font-medium text-forte"><TrendingDown size={14} /> {pct(d.percentual_queda_preco, 0)}</span>
            </p>
          )}
        </div>

        {/* preço/m² vs. mediana */}
        <section className="rounded-2xl border p-4">
          <p className="text-sm font-medium">
            {desconto > 0
              ? <>Valor/m²{cfg.sufixoPreco} <span style={{ color: COR_TOM[tom === "sem" ? "fraca" : tom] }}>{pct(desconto)} abaixo</span> da mediana do {regiao}</>
              : <>Valor/m²{cfg.sufixoPreco} {pct(Math.abs(desconto))} acima da mediana do {regiao}</>}
          </p>
          <div className="mt-3 space-y-2 text-xs">
            {[
              { rotulo: "Este imóvel", valor: d.preco_m2, cor: COR_TOM[tom === "sem" ? "fraca" : tom] },
              { rotulo: "Mediana da região", valor: d.mediana_preco_m2_regiao, cor: "var(--sem)" },
            ].map((b) => (
              <div key={b.rotulo} className="grid grid-cols-[110px_1fr_auto] items-center gap-3">
                <span className="text-muted">{b.rotulo}</span>
                <div className="h-2 overflow-hidden rounded-full bg-surface-2">
                  <div className="h-full rounded-full" style={{ width: `${((b.valor ?? 0) / barraMax) * 100}%`, background: b.cor }} />
                </div>
                <span className="tabular w-20 text-right font-medium">{moeda(b.valor)}</span>
              </div>
            ))}
          </div>
          {d.qtd_imoveis_regiao != null && (
            <p className="mt-3 text-[11px] text-muted">Comparado com {num(d.qtd_imoveis_regiao)} anúncios ativos do mesmo tipo.</p>
          )}
        </section>

        {d.liquidez_bairro && d.liquidez_bairro !== "Sem amostra" && (
          <section className="flex items-start justify-between gap-4 rounded-2xl border p-4">
            <div>
              <p className="text-sm font-medium">Procura no bairro {d.bairro}</p>
              <p className="mt-0.5 text-xs text-muted">
                {d.metodo_liquidez === "giro" && d.tempo_ate_sair_bairro != null
                  ? `Imóveis como este saem em ~${dias(d.tempo_ate_sair_bairro)} na mediana.`
                  : `Os anúncios ativos do bairro estão no ar há ${dias(d.idade_estoque_bairro)} na mediana.`}
              </p>
            </div>
            <BadgeTermometro valor={d.liquidez_bairro} className="shrink-0" />
          </section>
        )}

        {cfg.mostraRentabilidade && d.rentabilidade_bruta_pct != null && (
          <section className="flex items-center justify-between gap-4 rounded-2xl border border-brand/30 bg-brand-soft p-4">
            <div>
              <p className="text-sm font-medium">Rentabilidade bruta estimada</p>
              <p className="mt-0.5 text-xs text-muted">
                Aluguel estimado de {moeda(d.aluguel_estimado)}/mês pela mediana dos aluguéis
                {d.criterio_aluguel === "bairro" ? ` do bairro ${d.bairro}` : ` de ${d.cidade} (poucos aluguéis no bairro)`}
              </p>
            </div>
            <p className="tabular shrink-0 text-2xl font-semibold whitespace-nowrap text-brand-strong dark:text-brand">{pct(d.rentabilidade_bruta_pct)}<span className="text-sm font-normal text-muted"> a.a.</span></p>
          </section>
        )}

        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <Info Icone={Ruler} rotulo="Área" valor={d.area_total_m2 ? `${num(d.area_total_m2)} m²` : "—"} />
          <Info Icone={BedDouble} rotulo="Quartos" valor={d.quartos || "—"} />
          <Info Icone={Bath} rotulo="Banheiros" valor={d.banheiros || "—"} />
          <Info Icone={Car} rotulo="Vagas" valor={d.vagas_garagem ?? "—"} />
          <Info Icone={Calendar} rotulo="Anunciado há" valor={dias(d.dias_anunciado)} />
          <Info Icone={User} rotulo="Anunciante" valor={<span className="line-clamp-1">{d.anunciante ?? "—"}</span>} />
          <Info Icone={Calendar} rotulo="Condomínio" valor={d.condominio ? moeda(d.condominio) : "—"} />
          <Info Icone={Calendar} rotulo="IPTU" valor={d.iptu ? moeda(d.iptu) : "—"} />
        </div>

        <section>
          <h3 className="mb-3 text-sm font-semibold">Como o score foi calculado</h3>
          <div className="space-y-2.5">
            {COMPOSICAO.map((c) => {
              const v = d.composicao_score[c.chave] ?? 0;
              return (
                <div key={c.chave} className="grid grid-cols-[130px_1fr_auto] items-center gap-3 text-xs" title={c.dica}>
                  <span className="text-muted">{c.rotulo}</span>
                  <div className="h-1.5 overflow-hidden rounded-full bg-surface-2">
                    <div className="h-full rounded-full bg-brand" style={{ width: `${(v / c.max) * 100}%` }} />
                  </div>
                  <span className="tabular w-12 text-right">{num(v, 1)}<span className="text-muted">/{c.max}</span></span>
                </div>
              );
            })}
          </div>
          {d.motivo && <p className="mt-3 rounded-xl bg-surface-2 px-3 py-2 text-xs leading-relaxed text-muted">{d.motivo}</p>}
        </section>

        {d.descricao && (
          <section>
            <h3 className="mb-2 text-sm font-semibold">Descrição do anunciante</h3>
            <p className="text-sm leading-relaxed whitespace-pre-line text-muted">{d.descricao}</p>
          </section>
        )}

        {d.url_anuncio?.startsWith("http") && (
          <a
            href={d.url_anuncio} target="_blank" rel="noopener noreferrer"
            className="flex h-11 items-center justify-center gap-2 rounded-xl bg-brand-strong text-sm font-medium text-white hover:bg-brand"
          >
            Ver anúncio {nomePortal(d.url_anuncio)} <ExternalLink size={15} />
          </a>
        )}

        {d.comparaveis.length > 0 && (
          <section>
            <h3 className="mb-3 text-sm font-semibold">Outros no {d.bairro}</h3>
            <div className="grid grid-cols-2 gap-3">
              {d.comparaveis.slice(0, 4).map((c) => <PropertyCard key={c.id_imovel} imovel={c} compacto />)}
            </div>
          </section>
        )}
      </div>
    </>
  );
}

export default function PropertyDrawer() {
  const { aberto, fechar } = useAbrirImovel();
  const { data, isLoading, error } = useImovel(aberto);

  return (
    <Sheet aberto={!!aberto} onFechar={fechar} titulo={data?.titulo ?? "Imóvel"}>
      {isLoading && (
        <div className="space-y-4">
          <Skeleton className="aspect-[16/10] w-full rounded-none" />
          <div className="space-y-3 p-6">
            <Skeleton className="h-6 w-1/3" /><Skeleton className="h-5 w-3/4" /><Skeleton className="h-24 w-full" />
          </div>
        </div>
      )}
      {error && <p className="p-8 text-sm text-danger">{(error as Error).message}</p>}
      {data && <Conteudo d={data} />}
    </Sheet>
  );
}

function nomePortal(url: string): string {
  if (url.includes("vivareal.com.br")) return "no VivaReal";
  if (url.includes("olx.com.br")) return "na OLX";
  return "original";
}
