"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Mail, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Card, CardHeader } from "@/components/ui/primitives";
import { admin } from "@/lib/api";
import { MODULOS } from "@/lib/modulos";
import type { Modulo } from "@/types";
import { Campo, Chips, dataBr, inputCls } from "./ui";

export default function Convites() {
  const qc = useQueryClient();
  const { data: convites } = useQuery({ queryKey: ["admin", "convites"], queryFn: admin.convites });
  const { data: planos } = useQuery({ queryKey: ["admin", "planos"], queryFn: admin.planos });
  const { data: cidadesDisp = [] } = useQuery({ queryKey: ["admin", "cidades"], queryFn: admin.cidades });
  const [email, setEmail] = useState("");
  const [planoId, setPlanoId] = useState("");
  const [cidades, setCidades] = useState<string[]>([]);
  const [msg, setMsg] = useState<{ ok: boolean; texto: string } | null>(null);
  useEffect(() => { if (planos && !planoId) setPlanoId(planos.find((p) => p.ativo)?.id ?? ""); }, [planos, planoId]);
  const plano = planos?.find((p) => p.id === planoId);

  const convidar = useMutation({
    mutationFn: () => admin.convidar(email.trim(), planoId, cidades),
    onSuccess: (r) => {
      setMsg({ ok: true, texto: r.destino === "conta"
        ? `${email} já tinha cadastro: o plano foi aplicado na conta.`
        : `Convite gravado: o plano é aplicado quando ${email} criar a conta.` });
      setEmail(""); setCidades([]);
      qc.invalidateQueries({ queryKey: ["admin"] });
    },
    onError: (e) => setMsg({ ok: false, texto: (e as Error).message }),
  });
  const remover = useMutation({
    mutationFn: admin.removerConvite,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin"] }),
  });

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
      <Card className="p-5">
        <h2 className="text-sm font-semibold">Liberar acesso por e-mail</h2>
        <p className="mt-1 text-xs text-muted">Se a pessoa já tem cadastro, o plano entra na hora. Senão, entra quando ela criar a conta.</p>
        <form className="mt-4 space-y-4" onSubmit={(e) => { e.preventDefault(); setMsg(null); convidar.mutate(); }}>
          <Campo rotulo="E-mail"><input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="cliente@imobiliaria.com.br" className={inputCls} /></Campo>
          <Campo rotulo="Plano">
            <select value={planoId} onChange={(e) => { setPlanoId(e.target.value); setCidades([]); }} className={inputCls}>
              {planos?.filter((p) => p.ativo).map((p) => <option key={p.id} value={p.id}>{p.nome} · {p.dias} dias</option>)}
            </select>
          </Campo>
          {plano && plano.max_cidades > 0 && (
            <Campo rotulo={`Cidades (até ${plano.max_cidades})`}><Chips opcoes={cidadesDisp} valor={cidades} onChange={setCidades} /></Campo>
          )}
          {msg && <p className={msg.ok ? "rounded-lg bg-brand-soft px-3 py-2 text-sm text-brand-strong dark:text-brand" : "rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger"}>{msg.texto}</p>}
          <button type="submit" disabled={convidar.isPending}
            className="flex h-10 w-full items-center justify-center gap-2 rounded-xl bg-brand-strong text-sm font-medium text-white hover:bg-brand disabled:opacity-60">
            {convidar.isPending ? <Loader2 size={15} className="animate-spin" /> : <Mail size={15} />} Liberar acesso
          </button>
        </form>
      </Card>

      <Card className="overflow-hidden">
        <CardHeader titulo="Convites pendentes" sub="Ainda não criaram a conta" />
        <ul className="mt-3 divide-y">
          {convites?.length === 0 && <li className="px-5 py-8 text-center text-sm text-muted">Nenhum convite pendente.</li>}
          {convites?.map((c) => (
            <li key={c.email} className="flex items-center gap-3 px-5 py-3">
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">{c.email}</p>
                <p className="text-xs text-muted">
                  {c.plano} · {c.modulos.map((m) => MODULOS[m as Modulo]?.rotulo ?? m).join(", ")} · {c.cidades.length ? c.cidades.join(", ") : "todas"} · até {dataBr(c.validade)}
                </p>
              </div>
              <button onClick={() => remover.mutate(c.email)} className="grid size-8 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-danger" aria-label={`Remover convite de ${c.email}`}>
                <Trash2 size={15} />
              </button>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
