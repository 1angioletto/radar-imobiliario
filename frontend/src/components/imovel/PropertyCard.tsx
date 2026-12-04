"use client";

import { Bath, BedDouble, Car, Copy, MapPin, PiggyBank, Ruler, TrendingDown } from "lucide-react";
import { ScoreRing } from "@/components/ui/primitives";
import { cn } from "@/lib/cn";
import { classificacaoTom, COR_TOM, moeda, num, pct } from "@/lib/format";
import { MODULOS } from "@/lib/modulos";
import type { Imovel } from "@/types";
import Foto from "./Foto";
import { useAbrirImovel } from "./useAbrirImovel";

export default function PropertyCard({ imovel, compacto = false }: { imovel: Imovel; compacto?: boolean }) {
  const { abrir } = useAbrirImovel();
  const tom = classificacaoTom(imovel.classificacao);
  const desconto = imovel.percentual_abaixo_mediana ?? 0;
  const cfg = MODULOS[imovel.finalidade === "aluguel" ? "aluguel" : "venda"];

  return (
    <button
      onClick={() => abrir(imovel.id_imovel)}
      className="group flex h-full w-full flex-col overflow-hidden rounded-2xl border bg-surface text-left shadow-card transition hover:-translate-y-0.5 hover:border-brand/40"
    >
      <div className={cn("relative w-full overflow-hidden", compacto ? "aspect-[16/10]" : "aspect-[4/3]")}>
        <Foto src={imovel.imagem_url} alt={imovel.titulo ?? "Imóvel"} className="size-full transition duration-500 group-hover:scale-[1.03]" />
        <div className="absolute inset-x-0 top-0 flex items-start justify-between p-2.5">
          {desconto > 0 ? (
            <span className="rounded-full px-2.5 py-1 text-xs font-semibold text-white shadow" style={{ background: COR_TOM[tom === "sem" ? "fraca" : tom] }}>
              {pct(desconto, 0)} abaixo
            </span>
          ) : <span />}
          <div className="rounded-full bg-surface/95 shadow backdrop-blur">
            <ScoreRing score={imovel.score} classificacao={imovel.classificacao} tamanho={40} />
          </div>
        </div>
        {(imovel.percentual_queda_preco ?? 0) > 0 && (
          <span className="absolute bottom-2.5 left-2.5 inline-flex items-center gap-1 rounded-full bg-black/65 px-2 py-0.5 text-[11px] font-medium text-white backdrop-blur">
            <TrendingDown size={12} /> baixou {pct(imovel.percentual_queda_preco, 0)}
          </span>
        )}
      </div>

      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex items-baseline justify-between gap-2">
          <p className="tabular text-xl font-semibold tracking-tight">{cfg.precoCurto(imovel.preco)}</p>
          <p className="tabular text-xs text-muted">{moeda(imovel.preco_m2)}{cfg.rotuloM2}</p>
        </div>
        <p className="line-clamp-2 text-sm leading-snug text-muted">{imovel.titulo ?? "Imóvel sem título"}</p>
        <p className="flex items-center gap-1 text-xs text-muted">
          <MapPin size={12} className="shrink-0" />
          <span className="truncate">{imovel.bairro ?? "Bairro não informado"} · {imovel.cidade}</span>
        </p>
        <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 border-t pt-2.5 text-xs text-muted">
          {!!imovel.area_total_m2 && <span className="flex items-center gap-1"><Ruler size={13} /> {num(imovel.area_total_m2)} m²</span>}
          {!!imovel.quartos && <span className="flex items-center gap-1"><BedDouble size={13} /> {imovel.quartos}</span>}
          {!!imovel.banheiros && <span className="flex items-center gap-1"><Bath size={13} /> {imovel.banheiros}</span>}
          {!!imovel.vagas_garagem && <span className="flex items-center gap-1"><Car size={13} /> {imovel.vagas_garagem}</span>}
          {cfg.mostraRentabilidade && imovel.rentabilidade_bruta_pct != null && (
            <span className="flex items-center gap-1 font-medium text-brand-strong dark:text-brand" title="Rentabilidade bruta estimada: aluguel do bairro × 12 ÷ preço">
              <PiggyBank size={13} /> {pct(imovel.rentabilidade_bruta_pct)} a.a.
            </span>
          )}
          {imovel.possivel_duplicado && (
            <span className="ml-auto flex items-center gap-1" title="Anunciado mais de uma vez">
              <Copy size={12} /> {imovel.menor_preco_entre_similares ? "menor preço" : "duplicado"}
            </span>
          )}
        </div>
      </div>
    </button>
  );
}

export function PropertyCardSkeleton() {
  return (
    <div className="overflow-hidden rounded-2xl border bg-surface">
      <div className="aspect-[4/3] animate-pulse bg-surface-2" />
      <div className="space-y-2 p-4">
        <div className="h-6 w-1/2 animate-pulse rounded bg-surface-2" />
        <div className="h-4 w-full animate-pulse rounded bg-surface-2" />
        <div className="h-4 w-2/3 animate-pulse rounded bg-surface-2" />
      </div>
    </div>
  );
}
