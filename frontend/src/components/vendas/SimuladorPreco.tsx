"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Check, Minus, Plus } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Skeleton } from "@/components/ui/primitives";
import { pagamentos } from "@/lib/api";
import { cn } from "@/lib/cn";
import { precoCentavos } from "@/lib/format";
import { MODULOS } from "@/lib/modulos";
import { aVenda, cotar } from "@/lib/precos";
import type { Modulo } from "@/types";

const ORDEM: Modulo[] = ["aluguel", "venda"];

function Contador({ rotulo, dica, valor, min, max, onChange }: {
  rotulo: string; dica?: string; valor: number; min: number; max: number; onChange: (n: number) => void;
}) {
  const btn = "grid size-10 place-items-center rounded-xl border bg-surface hover:bg-surface-2 disabled:opacity-40";
  return (
    <div className="flex items-center justify-between gap-4">
      <div><p className="font-medium">{rotulo}</p>{dica && <p className="text-xs text-muted">{dica}</p>}</div>
      <div className="flex items-center gap-2">
        <button type="button" className={btn} disabled={valor <= min} onClick={() => onChange(valor - 1)} aria-label={`Menos ${rotulo.toLowerCase()}`}><Minus size={16} /></button>
        <span className="w-8 text-center text-lg font-semibold tabular">{valor}</span>
        <button type="button" className={btn} disabled={valor >= max} onClick={() => onChange(valor + 1)} aria-label={`Mais ${rotulo.toLowerCase()}`}><Plus size={16} /></button>
      </div>
    </div>
  );
}

/** Monte seu plano: módulos × cidades + usuários (valores do /admin → Preços). */
export default function SimuladorPreco() {
  const { data: t, isLoading, isError } = useQuery({ queryKey: ["precos"], queryFn: pagamentos.precos, staleTime: 10 * 60_000 });
  const [modulos, setModulos] = useState<Modulo[]>(["aluguel"]);
  const [cidades, setCidades] = useState(1);
  const [usuarios, setUsuarios] = useState(1);

  if (isError) return <p className="text-center text-sm text-muted">Não foi possível carregar os preços agora.</p>;
  if (isLoading || !t) return <Skeleton className="mx-auto h-96 max-w-3xl rounded-3xl" />;
  const algo = ORDEM.some((m) => aVenda(t, m));
  if (!algo) {
    return (
      <div className="mx-auto max-w-xl rounded-3xl border bg-surface p-8 text-center shadow-card">
        <p className="text-lg font-semibold">Preços em breve</p>
        <p className="mt-2 text-sm text-muted">Enquanto isso, teste grátis por 7 dias — sem cartão.</p>
        <Link href="/entrar?perfil=pessoa" className="mt-5 inline-flex h-11 items-center gap-2 rounded-xl bg-[#F78524] px-5 text-sm font-medium text-white hover:bg-[#e2721a]">
          Testar 7 dias grátis <ArrowRight size={16} />
        </Link>
      </div>
    );
  }
  const escolhidos = modulos.filter((m) => aVenda(t, m));
  const c = cotar(t, escolhidos, cidades, usuarios);
  const destino = `/planos?modulos=${escolhidos.join(",")}&usuarios=${usuarios}`;

  return (
    <div className="mx-auto grid max-w-4xl gap-6 rounded-3xl border bg-surface p-6 shadow-card md:grid-cols-[1fr_17rem] md:p-8">
      <div className="space-y-6">
        <div>
          <p className="font-medium">O que você quer ver</p>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            {ORDEM.map((m) => {
              const ativo = modulos.includes(m);
              return (
                <button key={m} type="button" disabled={!aVenda(t, m)} aria-pressed={ativo}
                  onClick={() => setModulos(ativo ? modulos.filter((x) => x !== m) : ORDEM.filter((x) => x === m || modulos.includes(x)))}
                  className={cn("flex items-center gap-3 rounded-xl border p-3 text-left disabled:opacity-50", ativo ? "border-brand-strong ring-2 ring-brand/25" : "hover:border-brand/40")}>
                  <span className={cn("grid size-5 place-items-center rounded-md border", ativo && "border-brand-strong bg-brand-strong text-white")}>{ativo && <Check size={13} />}</span>
                  <span>
                    <span className="block text-sm font-medium">{MODULOS[m].rotulo}</span>
                    <span className="block text-xs text-muted">{aVenda(t, m) ? `${precoCentavos(t.modulos[m])} por cidade` : "Em breve"}</span>
                  </span>
                </button>
              );
            })}
          </div>
          {t.desconto_pacote_pct > 0 && <p className="mt-2 text-xs text-muted">Aluguel + Venda juntos: <strong className="text-[#c25e0c] dark:text-[#F78524]">{t.desconto_pacote_pct}% off</strong>.</p>}
        </div>
        <Contador rotulo="Cidades" dica={`até ${t.max_cidades}`} valor={cidades} min={1} max={t.max_cidades} onChange={setCidades} />
        <Contador
          rotulo="Usuários"
          dica={`para imobiliárias · ${t.usuarios_incluidos} incluído${t.usuarios_incluidos > 1 ? "s" : ""}${t.preco_usuario_extra ? `, +${precoCentavos(t.preco_usuario_extra)} cada a mais` : ""}`}
          valor={usuarios} min={1} max={t.max_usuarios} onChange={setUsuarios}
        />
      </div>

      <div className="flex flex-col justify-between rounded-2xl bg-[#06281d] p-6 text-white">
        <div>
          <p className="text-sm text-white/70">Seu plano</p>
          <p className="mt-2 text-4xl font-semibold tracking-tight tabular">{precoCentavos(c.total)}</p>
          <p className="text-sm text-white/70">por mês</p>
          <ul className="mt-5 space-y-1.5 text-sm text-white/85">
            <li>{escolhidos.map((m) => MODULOS[m].rotulo).join(" + ") || "Escolha um módulo"} · {cidades} cidade{cidades > 1 ? "s" : ""}</li>
            {c.desconto > 0 && <li className="text-[#F78524]">Pacote: −{precoCentavos(c.desconto)}</li>}
            {c.extras > 0 && <li>{c.extras} usuário{c.extras > 1 ? "s" : ""} a mais: {precoCentavos(c.valorUsuarios)}</li>}
            <li>Pix, boleto ou cartão</li>
          </ul>
        </div>
        <Link href={escolhidos.length ? destino : "#planos"}
          className={cn("mt-6 flex h-11 items-center justify-center gap-2 rounded-xl bg-[#F78524] text-sm font-medium hover:bg-[#e2721a]", !escolhidos.length && "pointer-events-none opacity-50")}>
          Assinar <ArrowRight size={16} />
        </Link>
        <Link href="/entrar?perfil=pessoa" className="mt-2 text-center text-xs text-white/70 hover:text-white">ou teste 7 dias grátis</Link>
      </div>
    </div>
  );
}
