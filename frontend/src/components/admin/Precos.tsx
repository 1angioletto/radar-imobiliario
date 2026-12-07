"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Card, Skeleton } from "@/components/ui/primitives";
import { admin, type TabelaPrecos } from "@/lib/api";
import { precoCentavos } from "@/lib/format";
import { cotar } from "@/lib/precos";
import { Campo, inputCls } from "./ui";

const paraReais = (c: number) => (c / 100).toFixed(2).replace(".", ",");
const paraCentavos = (v: string) => Math.round(Number(v.replace(/\./g, "").replace(",", ".")) * 100) || 0;

/** Tabela de preços do plano montado pelo cliente (página de vendas e /planos). */
export default function Precos() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["admin", "precos"], queryFn: admin.precos });
  const [t, setT] = useState<TabelaPrecos | null>(null);
  const [reais, setReais] = useState({ aluguel: "0,00", venda: "0,00", extra: "0,00" });
  const [salvo, setSalvo] = useState(false);

  useEffect(() => {
    if (!data) return;
    setT(data);
    setReais({ aluguel: paraReais(data.modulos.aluguel), venda: paraReais(data.modulos.venda), extra: paraReais(data.preco_usuario_extra) });
  }, [data]);

  const montar = (): TabelaPrecos | null => t && {
    ...t,
    modulos: { aluguel: paraCentavos(reais.aluguel), venda: paraCentavos(reais.venda) },
    preco_usuario_extra: paraCentavos(reais.extra),
  };
  const salvar = useMutation({
    mutationFn: () => admin.salvarPrecos(montar()!),
    onSuccess: () => { setSalvo(true); qc.invalidateQueries({ queryKey: ["admin", "precos"] }); qc.invalidateQueries({ queryKey: ["precos"] }); },
  });

  if (isLoading || !t) return <Skeleton className="h-96" />;
  const atual = montar()!;
  const num = (k: keyof TabelaPrecos) => (e: React.ChangeEvent<HTMLInputElement>) => { setT({ ...t, [k]: Number(e.target.value) }); setSalvo(false); };
  const real = (k: keyof typeof reais) => (e: React.ChangeEvent<HTMLInputElement>) => { setReais({ ...reais, [k]: e.target.value }); setSalvo(false); };
  const exemplos = [
    { rotulo: "Público final: Aluguel, 1 cidade", m: ["aluguel"], c: 1, u: 1 },
    { rotulo: "Corretor: Venda, 2 cidades", m: ["venda"], c: 2, u: 1 },
    { rotulo: "Imobiliária: pacote, 3 cidades, 5 usuários", m: ["venda", "aluguel"], c: 3, u: 5 },
  ];

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
      <Card className="space-y-6 p-6">
        <p className="text-sm text-muted">
          Preço mensal = valor de cada módulo × cidades − desconto do pacote + usuários extras. Módulo com R$ 0 não é vendido.
          A assinatura mensal e o avulso usam o mesmo valor.
        </p>
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo rotulo="Aluguel — R$ por cidade/mês"><input inputMode="decimal" value={reais.aluguel} onChange={real("aluguel")} className={inputCls} /></Campo>
          <Campo rotulo="Venda — R$ por cidade/mês"><input inputMode="decimal" value={reais.venda} onChange={real("venda")} className={inputCls} /></Campo>
          <Campo rotulo="Desconto do pacote Aluguel + Venda (%)"><input type="number" min={0} max={90} value={t.desconto_pacote_pct} onChange={num("desconto_pacote_pct")} className={inputCls} /></Campo>
          <Campo rotulo="Dias do pagamento avulso"><input type="number" min={1} value={t.dias_avulso} onChange={num("dias_avulso")} className={inputCls} /></Campo>
          <Campo rotulo="Usuários incluídos"><input type="number" min={1} value={t.usuarios_incluidos} onChange={num("usuarios_incluidos")} className={inputCls} /></Campo>
          <Campo rotulo="R$ por usuário extra/mês"><input inputMode="decimal" value={reais.extra} onChange={real("extra")} className={inputCls} /></Campo>
          <Campo rotulo="Máximo de cidades por plano"><input type="number" min={1} value={t.max_cidades} onChange={num("max_cidades")} className={inputCls} /></Campo>
          <Campo rotulo="Máximo de usuários por plano"><input type="number" min={1} value={t.max_usuarios} onChange={num("max_usuarios")} className={inputCls} /></Campo>
        </div>
        {salvar.error && <p className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">{(salvar.error as Error).message}</p>}
        <button onClick={() => salvar.mutate()} disabled={salvar.isPending}
          className="flex h-10 items-center gap-2 rounded-xl bg-brand-strong px-5 text-sm font-medium text-white hover:bg-brand disabled:opacity-50">
          {salvar.isPending && <Loader2 size={14} className="animate-spin" />} {salvo ? "Salvo" : "Salvar preços"}
        </button>
      </Card>
      <Card className="h-fit space-y-3 p-6">
        <p className="text-sm font-medium">Exemplos com estes valores</p>
        {exemplos.map((e) => {
          const vendavel = e.m.every((m) => atual.modulos[m as "aluguel" | "venda"] > 0);
          return (
            <div key={e.rotulo} className="flex items-center justify-between gap-3 rounded-xl bg-surface-2 p-3 text-sm">
              <span className="text-muted">{e.rotulo}</span>
              <span className="shrink-0 font-semibold tabular">{vendavel ? `${precoCentavos(cotar(atual, e.m, e.c, e.u).total)}/mês` : "não vende"}</span>
            </div>
          );
        })}
      </Card>
    </div>
  );
}
