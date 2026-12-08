"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Search, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Sheet } from "@/components/ui/Sheet";
import { EstadoErro, Skeleton } from "@/components/ui/primitives";
import { admin, type UsuarioAdmin } from "@/lib/api";
import { cn } from "@/lib/cn";
import { MODULOS } from "@/lib/modulos";
import { SEGMENTOS, rotuloSegmento, type Segmento } from "@/lib/segmentos";
import type { Modulo } from "@/types";
import { BadgeSituacao, Campo, Chips, dataBr, inputCls, tempoRelativo } from "./ui";

const ROTULO_MOD = (m: string) => MODULOS[m as Modulo]?.rotulo ?? m;

function EditarUsuario({ u, fechar }: { u: UsuarioAdmin; fechar: () => void }) {
  const qc = useQueryClient();
  const { data: planos } = useQuery({ queryKey: ["admin", "planos"], queryFn: admin.planos });
  const { data: cidadesDisp = [] } = useQuery({ queryKey: ["admin", "cidades"], queryFn: admin.cidades });
  const [modo, setModo] = useState<"catalogo" | "manual">("catalogo");
  const [planoId, setPlanoId] = useState(u.plano_id ?? "");
  const [cidades, setCidades] = useState<string[]>(u.cidades);
  const [dias, setDias] = useState<string>("");
  const [modulos, setModulos] = useState<string[]>(u.modulos);
  const [nomePlano, setNomePlano] = useState(u.plano ?? "");
  const [validade, setValidade] = useState(u.validade ?? "");
  const [semVenc, setSemVenc] = useState(!u.validade);
  const [ativo, setAtivo] = useState(u.ativo);
  const [papel, setPapel] = useState(u.papel);
  const [segmento, setSegmento] = useState<Segmento | "">(u.segmento ?? "");
  const [usuarios, setUsuarios] = useState(String(u.usuarios ?? 1));
  const [erro, setErro] = useState<string | null>(null);

  const plano = planos?.find((p) => p.id === planoId);
  useEffect(() => { if (planos && !planoId) setPlanoId(planos.find((p) => p.ativo)?.id ?? ""); }, [planos, planoId]);

  const salvar = useMutation({
    mutationFn: async () => {
      if (modo === "catalogo") {
        await admin.aplicarPlano(u.uid, planoId, cidades, dias ? Number(dias) : undefined);
        const extra = segmento && segmento !== u.segmento ? { segmento } : {};
        if (papel !== u.papel || ativo !== u.ativo || "segmento" in extra) await admin.editarUsuario(u.uid, { papel, ativo, ...extra });
      } else {
        await admin.editarUsuario(u.uid, {
          plano: nomePlano || "Personalizado", modulos, cidades, ativo, papel, usuarios: Math.max(1, Number(usuarios) || 1),
          ...(segmento ? { segmento } : {}),
          ...(semVenc ? { sem_vencimento: true } : { validade }),
        });
      }
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin"] });
      fechar();
    },
    onError: (e) => setErro((e as Error).message),
  });

  return (
    <div className="space-y-6 p-6 pt-14">
      <div>
        <p className="text-lg font-semibold">{u.email}</p>
        <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-muted">
          <BadgeSituacao s={u.situacao} /> {u.plano} · cadastro {dataBr(u.criado_em)} · último acesso {tempoRelativo(u.ultimo_acesso)}
        </p>
      </div>

      <div className="grid grid-cols-2 rounded-xl border bg-surface-2 p-1 text-sm">
        {(["catalogo", "manual"] as const).map((m) => (
          <button key={m} onClick={() => setModo(m)}
            className={cn("h-9 rounded-lg", modo === m ? "bg-surface font-medium shadow-sm" : "text-muted")}>
            {m === "catalogo" ? "Plano do catálogo" : "Personalizado"}
          </button>
        ))}
      </div>

      {modo === "catalogo" ? (
        <div className="space-y-4">
          <Campo rotulo="Plano">
            <select value={planoId} onChange={(e) => setPlanoId(e.target.value)} className={inputCls}>
              {planos?.filter((p) => p.ativo || p.id === planoId).map((p) => (
                <option key={p.id} value={p.id}>{p.nome} · {p.modulos.map(ROTULO_MOD).join(" + ")} · {p.max_cidades || "todas as"} cidade(s) · {p.dias} dias</option>
              ))}
            </select>
          </Campo>
          {plano && plano.max_cidades > 0 && (
            <Campo rotulo={`Cidades (até ${plano.max_cidades})`}>
              <Chips opcoes={cidadesDisp} valor={cidades} onChange={setCidades} />
            </Campo>
          )}
          <Campo rotulo="Duração (dias)" dica={`Vazio = ${plano?.dias ?? 30} dias do plano, contados a partir de hoje.`}>
            <input type="number" min={1} value={dias} onChange={(e) => setDias(e.target.value)} placeholder={String(plano?.dias ?? 30)} className={inputCls} />
          </Campo>
        </div>
      ) : (
        <div className="space-y-4">
          <Campo rotulo="Nome do plano"><input value={nomePlano} onChange={(e) => setNomePlano(e.target.value)} className={inputCls} /></Campo>
          <Campo rotulo="Módulos"><Chips opcoes={["venda", "aluguel"] as const} valor={modulos as ("venda" | "aluguel")[]} onChange={setModulos} rotulo={ROTULO_MOD} /></Campo>
          <Campo rotulo="Cidades" dica="Nenhuma selecionada = todas as cidades.">
            <Chips opcoes={cidadesDisp} valor={cidades} onChange={setCidades} />
          </Campo>
          <Campo rotulo="Usuários (titular + equipe)"><input type="number" min={1} value={usuarios} onChange={(e) => setUsuarios(e.target.value)} className={inputCls} /></Campo>
          <Campo rotulo="Validade">
            <div className="mt-1.5 flex items-center gap-3">
              <input type="date" value={validade} disabled={semVenc} onChange={(e) => setValidade(e.target.value)} className={cn(inputCls, "mt-0 max-w-48 disabled:opacity-40")} />
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={semVenc} onChange={(e) => setSemVenc(e.target.checked)} /> Sem vencimento</label>
            </div>
          </Campo>
        </div>
      )}

      <div className="grid grid-cols-2 gap-4 border-t pt-5">
        <Campo rotulo="Perfil" dica="Usado para separar o público das campanhas.">
          <select value={segmento} onChange={(e) => setSegmento(e.target.value as Segmento)} className={inputCls}>
            {!segmento && <option value="">Sem perfil</option>}
            {SEGMENTOS.map((s) => <option key={s.id} value={s.id}>{s.rotulo}</option>)}
          </select>
        </Campo>
        <div />
        <Campo rotulo="Acesso">
          <select value={ativo ? "1" : "0"} onChange={(e) => setAtivo(e.target.value === "1")} className={inputCls}>
            <option value="1">Ativo</option><option value="0">Desativado</option>
          </select>
        </Campo>
        <Campo rotulo="Papel">
          <select value={papel} onChange={(e) => setPapel(e.target.value as "cliente" | "admin")} className={inputCls}>
            <option value="cliente">Cliente</option><option value="admin">Administrador</option>
          </select>
        </Campo>
      </div>

      {erro && <p className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">{erro}</p>}
      <button
        onClick={() => { setErro(null); salvar.mutate(); }} disabled={salvar.isPending}
        className="flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-brand-strong text-sm font-medium text-white hover:bg-brand disabled:opacity-60"
      >
        {salvar.isPending && <Loader2 size={16} className="animate-spin" />} Salvar alterações
      </button>
    </div>
  );
}

export default function Usuarios() {
  const [busca, setBusca] = useState("");
  const [termo, setTermo] = useState("");
  const [segmento, setSegmento] = useState("");
  const [editando, setEditando] = useState<UsuarioAdmin | null>(null);
  useEffect(() => { const t = setTimeout(() => setTermo(busca), 300); return () => clearTimeout(t); }, [busca]);
  const { data, error, isLoading, refetch } = useQuery({
    queryKey: ["admin", "usuarios", termo, segmento],
    queryFn: () => admin.usuarios(termo, segmento),
  });
  const { data: resumo } = useQuery({ queryKey: ["admin", "resumo"], queryFn: admin.resumo });
  const filtros = [
    { id: "", rotulo: "Todos", n: resumo?.usuarios },
    ...SEGMENTOS.map((s) => ({ id: s.id, rotulo: s.curto, n: resumo?.por_segmento?.[s.id] ?? 0 })),
    { id: "sem", rotulo: "Sem perfil", n: resumo?.por_segmento?.sem ?? 0 },
  ];

  return (
    <div className="space-y-4">
      <label className="relative block max-w-md">
        <Search size={16} className="absolute top-1/2 left-3.5 -translate-y-1/2 text-muted" />
        <input value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Buscar por e-mail ou plano"
          className="h-10 w-full rounded-xl border bg-surface pr-3 pl-10 text-sm outline-none placeholder:text-muted focus:border-brand/50" />
      </label>

      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filtrar por perfil">
        {filtros.map((f) => (
          <button key={f.id} type="button" onClick={() => setSegmento(f.id)} aria-pressed={segmento === f.id}
            className={cn("h-8 rounded-full border px-3 text-xs transition-colors",
              segmento === f.id ? "border-brand-strong bg-brand-soft font-medium text-brand-strong dark:text-brand" : "bg-surface text-muted hover:text-text")}>
            {f.rotulo}{f.n != null && <span className="ml-1.5 tabular opacity-70">{f.n}</span>}
          </button>
        ))}
      </div>

      {error ? <EstadoErro mensagem={(error as Error).message} onRetry={() => refetch()} /> : (
        <div className="overflow-x-auto rounded-2xl border bg-surface shadow-card">
          <table className="w-full min-w-[860px] text-sm">
            <thead>
              <tr className="border-b bg-surface-2 text-left text-xs text-muted">
                {["Usuário", "Perfil", "Plano", "Módulos", "Cidades", "Validade", "Último acesso", ""].map((h) => <th key={h} className="px-4 py-2.5 font-medium">{h}</th>)}
              </tr>
            </thead>
            <tbody>
              {isLoading && Array.from({ length: 4 }).map((_, i) => (
                <tr key={i}><td colSpan={8} className="px-4 py-2"><Skeleton className="h-8" /></td></tr>
              ))}
              {data?.map((u) => (
                <tr key={u.uid} onClick={() => setEditando(u)} className="cursor-pointer border-b last:border-0 hover:bg-surface-2">
                  <td className="px-4 py-3">
                    <p className="flex items-center gap-1.5 font-medium">{u.email}{u.papel === "admin" && <ShieldCheck size={14} className="text-brand-strong dark:text-brand" />}</p>
                    <p className="text-xs text-muted">
                      {u.titular ? `equipe de ${u.titular_email ?? "outra conta"}` : `desde ${dataBr(u.criado_em)}`}
                      {!u.titular && u.usuarios > 1 && ` · ${u.usuarios} usuários`}
                    </p>
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">
                    {u.segmento ? rotuloSegmento(u.segmento) : <span className="text-muted">—</span>}
                    {u.origem?.utm_source && (
                      <p className="max-w-40 truncate text-xs text-muted" title={[u.origem.utm_source, u.origem.utm_medium, u.origem.utm_campaign].filter(Boolean).join(" / ")}>
                        via {u.origem.utm_source}{u.origem.utm_campaign && ` · ${u.origem.utm_campaign}`}
                      </p>
                    )}
                  </td>
                  <td className="px-4 py-3"><p>{u.plano}</p><BadgeSituacao s={u.situacao} /></td>
                  <td className="px-4 py-3">{u.modulos.map(ROTULO_MOD).join(", ")}</td>
                  <td className="max-w-48 truncate px-4 py-3 text-muted">{u.cidades.length ? u.cidades.join(", ") : "Todas"}</td>
                  <td className="px-4 py-3 tabular">{u.validade ? dataBr(u.validade) : "Sem vencimento"}</td>
                  <td className="px-4 py-3 text-muted">{tempoRelativo(u.ultimo_acesso)}</td>
                  <td className="px-4 py-3 text-right text-xs font-medium text-brand-strong dark:text-brand">Editar</td>
                </tr>
              ))}
              {data?.length === 0 && <tr><td colSpan={8} className="px-4 py-10 text-center text-muted">Nenhum usuário encontrado.</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      <Sheet aberto={!!editando} onFechar={() => setEditando(null)} titulo="Editar usuário">
        {editando && <EditarUsuario key={editando.uid} u={editando} fechar={() => setEditando(null)} />}
      </Sheet>
    </div>
  );
}
