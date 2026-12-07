"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Plus } from "lucide-react";
import { useState } from "react";
import { Card, Skeleton } from "@/components/ui/primitives";
import { admin, type PlanoCatalogo } from "@/lib/api";
import { cn } from "@/lib/cn";
import { MODULOS } from "@/lib/modulos";
import type { Modulo } from "@/types";
import { Campo, Chips, inputCls, moedaCentavos } from "./ui";

const NOVO: PlanoCatalogo = { id: "", nome: "", modulos: ["venda"], max_cidades: 1, dias: 30, preco_centavos: 0, descricao: "", ativo: true, ordem: 99 };

function EditorPlano({ inicial, novo, aoSalvar }: { inicial: PlanoCatalogo; novo?: boolean; aoSalvar?: () => void }) {
  const qc = useQueryClient();
  const [p, setP] = useState(inicial);
  const [preco, setPreco] = useState((inicial.preco_centavos / 100).toFixed(2).replace(".", ","));
  const [erro, setErro] = useState<string | null>(null);
  const [salvo, setSalvo] = useState(false);
  const set = (k: Partial<PlanoCatalogo>) => { setP({ ...p, ...k }); setSalvo(false); };

  const salvar = useMutation({
    mutationFn: () => {
      const id = (novo ? p.nome : p.id).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
      return admin.salvarPlano({ ...p, id, preco_centavos: Math.round(Number(preco.replace(/\./g, "").replace(",", ".")) * 100) || 0 });
    },
    onSuccess: () => { setSalvo(true); setErro(null); qc.invalidateQueries({ queryKey: ["admin", "planos"] }); aoSalvar?.(); },
    onError: (e) => setErro((e as Error).message),
  });

  return (
    <Card className={cn("space-y-4 p-5", !p.ativo && "opacity-70")}>
      <div className="flex items-center justify-between gap-3">
        <input value={p.nome} onChange={(e) => set({ nome: e.target.value })} placeholder="Nome do plano"
          className="min-w-0 flex-1 bg-transparent text-base font-semibold outline-none placeholder:text-muted" />
        <label className="flex items-center gap-2 text-xs text-muted">
          <input type="checkbox" checked={p.ativo} onChange={(e) => set({ ativo: e.target.checked })} /> À venda
        </label>
      </div>
      <Campo rotulo="Módulos"><Chips opcoes={["venda", "aluguel"] as const} valor={p.modulos as ("venda" | "aluguel")[]} onChange={(m) => set({ modulos: m })} rotulo={(m) => MODULOS[m as Modulo].rotulo} /></Campo>
      <div className="grid grid-cols-3 gap-3">
        <Campo rotulo="Cidades" dica="0 = todas"><input type="number" min={0} value={p.max_cidades} onChange={(e) => set({ max_cidades: Number(e.target.value) })} className={inputCls} /></Campo>
        <Campo rotulo="Dias"><input type="number" min={1} value={p.dias} onChange={(e) => set({ dias: Number(e.target.value) })} className={inputCls} /></Campo>
        <Campo rotulo="Preço (R$)"><input inputMode="decimal" value={preco} onChange={(e) => { setPreco(e.target.value); setSalvo(false); }} className={inputCls} /></Campo>
      </div>
      <Campo rotulo="Descrição (aparece na página de planos)">
        <textarea value={p.descricao} onChange={(e) => set({ descricao: e.target.value })} rows={2} className={cn(inputCls, "h-auto py-2")} />
      </Campo>
      {erro && <p className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">{erro}</p>}
      <div className="flex items-center justify-between">
        <span className="text-xs text-muted">{novo ? "Novo plano" : `id: ${p.id}`} · {moedaCentavos(Math.round(Number(preco.replace(/\./g, "").replace(",", ".")) * 100) || 0)}/{p.dias} dias</span>
        <button onClick={() => salvar.mutate()} disabled={salvar.isPending || !p.nome.trim()}
          className="flex h-9 items-center gap-2 rounded-xl bg-brand-strong px-4 text-sm font-medium text-white hover:bg-brand disabled:opacity-50">
          {salvar.isPending && <Loader2 size={14} className="animate-spin" />} {salvo ? "Salvo" : novo ? "Criar plano" : "Salvar"}
        </button>
      </div>
    </Card>
  );
}

export default function Planos() {
  const { data, isLoading } = useQuery({ queryKey: ["admin", "planos"], queryFn: admin.planos });
  const [criando, setCriando] = useState(false);
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted">Pacotes prontos para liberar acesso manualmente (cortesia, parceria, venda por fora). O preço da venda pelo site fica na aba Preços.</p>
        {!criando && (
          <button onClick={() => setCriando(true)} className="flex h-9 shrink-0 items-center gap-1.5 rounded-xl border bg-surface px-3 text-sm hover:bg-surface-2">
            <Plus size={15} /> Novo plano
          </button>
        )}
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {criando && <EditorPlano inicial={NOVO} novo aoSalvar={() => setCriando(false)} />}
        {isLoading && Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-72" />)}
        {data?.map((p) => <EditorPlano key={p.id} inicial={p} />)}
      </div>
    </div>
  );
}
