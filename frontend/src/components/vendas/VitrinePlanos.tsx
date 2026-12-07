"use client";

import { useQuery } from "@tanstack/react-query";
import { Check } from "lucide-react";
import Link from "next/link";
import { Skeleton } from "@/components/ui/primitives";
import { pagamentos } from "@/lib/api";
import { cn } from "@/lib/cn";
import { precoCentavos } from "@/lib/format";
import { MODULOS } from "@/lib/modulos";
import type { Modulo } from "@/types";

/** Planos do catálogo (editáveis no /admin → Planos). */
export default function VitrinePlanos() {
  const { data, isLoading, isError } = useQuery({ queryKey: ["planos-publicos"], queryFn: pagamentos.planos, staleTime: 10 * 60_000 });

  if (isError) return <p className="text-center text-sm text-muted">Não foi possível carregar os planos agora.</p>;
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {isLoading && Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-80 rounded-3xl" />)}
      {data?.map((p, i) => {
        const destaque = i === 0; // 1º do catálogo: plano do público final
        const aVenda = p.preco_centavos > 0;
        return (
          <div key={p.id} className={cn("flex flex-col rounded-3xl border bg-surface p-6 shadow-card", destaque && "border-[#F78524] ring-2 ring-[#F78524]/25")}>
            {destaque && <span className="mb-3 self-start rounded-full bg-[#F78524]/15 px-2.5 py-0.5 text-xs font-semibold text-[#c25e0c] dark:text-[#F78524]">Para quem vai alugar</span>}
            <h3 className="text-lg font-semibold">{p.nome}</h3>
            <p className="mt-1 min-h-10 text-sm text-muted">{p.descricao}</p>
            <p className="mt-5">
              {aVenda ? (
                <>
                  <span className="text-3xl font-semibold tracking-tight">{precoCentavos(p.preco_centavos)}</span>
                  <span className="text-sm text-muted"> /mês</span>
                </>
              ) : (
                <span className="text-xl font-semibold text-muted">Em breve</span>
              )}
            </p>
            <ul className="mt-5 flex-1 space-y-2 text-sm">
              {p.modulos.map((m) => (
                <li key={m} className="flex gap-2"><Check size={16} className="mt-0.5 shrink-0 text-brand-strong dark:text-brand" />Módulo {MODULOS[m as Modulo]?.rotulo ?? m}</li>
              ))}
              <li className="flex gap-2"><Check size={16} className="mt-0.5 shrink-0 text-brand-strong dark:text-brand" />{p.max_cidades ? `${p.max_cidades} cidade${p.max_cidades > 1 ? "s" : ""} à sua escolha` : "Todas as cidades"}</li>
              <li className="flex gap-2"><Check size={16} className="mt-0.5 shrink-0 text-brand-strong dark:text-brand" />Pix, boleto ou cartão</li>
            </ul>
            <Link
              href={aVenda ? `/planos?plano=${p.id}` : "/entrar"}
              className={cn(
                "mt-6 flex h-11 items-center justify-center rounded-xl text-sm font-medium transition-colors",
                destaque ? "bg-[#F78524] text-white hover:bg-[#e2721a]" : "bg-brand-strong text-white hover:bg-brand",
              )}
            >
              {aVenda ? "Assinar" : "Testar grátis"}
            </Link>
          </div>
        );
      })}
    </div>
  );
}
