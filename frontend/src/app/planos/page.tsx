"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CalendarClock, Check, Loader2, Lock, Minus, Plus, Repeat, Trash2, UserPlus, Users } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Chips } from "@/components/admin/ui";
import { Skeleton } from "@/components/ui/primitives";
import { equipe, pagamentos, type FormaPagamento, type TabelaPrecos } from "@/lib/api";
import { useConta, useSessao } from "@/lib/auth";
import { cn } from "@/lib/cn";
import { precoCentavos } from "@/lib/format";
import { MODULOS } from "@/lib/modulos";
import { aVenda, cotar } from "@/lib/precos";
import { inicioPorModulos } from "@/lib/segmentos";
import type { Modulo } from "@/types";

const inputCls = "mt-1.5 h-11 w-full rounded-xl border bg-surface px-3.5 text-sm outline-none placeholder:text-muted focus:border-brand/60";
const ORDEM: Modulo[] = ["aluguel", "venda"];

/** 000.000.000-00 ou 00.000.000/0000-00 enquanto digita. */
function mascaraDoc(v: string) {
  const d = v.replace(/\D/g, "").slice(0, 14);
  if (d.length <= 11) return d.replace(/(\d{3})(\d)/, "$1.$2").replace(/(\d{3})(\d)/, "$1.$2").replace(/(\d{3})(\d{1,2})$/, "$1-$2");
  return d.replace(/(\d{2})(\d)/, "$1.$2").replace(/(\d{3})(\d)/, "$1.$2").replace(/(\d{3})(\d)/, "$1/$2").replace(/(\d{4})(\d{1,2})$/, "$1-$2");
}

const dataBr = (iso?: string | null) => (iso ? new Date(`${iso.slice(0, 10)}T12:00:00`).toLocaleDateString("pt-BR") : "—");

function Contador({ valor, min, max, onChange }: { valor: number; min: number; max: number; onChange: (n: number) => void }) {
  const btn = "grid size-9 place-items-center rounded-lg border bg-surface hover:bg-surface-2 disabled:opacity-40";
  return (
    <div className="mt-1.5 flex items-center gap-2">
      <button type="button" className={btn} disabled={valor <= min} onClick={() => onChange(valor - 1)} aria-label="Menos"><Minus size={15} /></button>
      <span className="w-10 text-center text-lg font-semibold tabular">{valor}</span>
      <button type="button" className={btn} disabled={valor >= max} onClick={() => onChange(valor + 1)} aria-label="Mais"><Plus size={15} /></button>
    </div>
  );
}

function MontarPlano({ tabela, profissional }: { tabela: TabelaPrecos; profissional: boolean }) {
  const params = useSearchParams();
  const daUrl = (params.get("modulos") ?? "").split(",").filter((m) => aVenda(tabela, m));
  const padrao = ORDEM.filter((m) => aVenda(tabela, m) && (profissional || m === "aluguel"));
  const [modulos, setModulos] = useState<string[]>(daUrl.length ? daUrl : padrao.length ? padrao : ORDEM.filter((m) => aVenda(tabela, m)).slice(0, 1));
  const [cidades, setCidades] = useState<string[]>([]);
  const [usuarios, setUsuarios] = useState(() => Math.min(tabela.max_usuarios, Math.max(1, Number(params.get("usuarios")) || 1)));
  const [forma, setForma] = useState<FormaPagamento>("mensal");
  const [nome, setNome] = useState("");
  const [doc, setDoc] = useState("");
  const [aceite, setAceite] = useState(false);
  const { data: cidadesDisp = [], isLoading: carregandoCidades } = useQuery({ queryKey: ["precos", "cidades"], queryFn: pagamentos.cidades });

  const c = cotar(tabela, modulos, Math.max(1, cidades.length), usuarios);
  const pagar = useMutation({
    mutationFn: () => pagamentos.checkout({ modulos, cidades, usuarios, forma, nome, cpf_cnpj: doc, aceite_termos: aceite }),
    onSuccess: ({ url }) => window.location.assign(url), // página segura do Asaas
  });
  const pronto = modulos.length > 0 && cidades.length > 0 && nome.trim().length >= 3 && doc.replace(/\D/g, "").length >= 11 && aceite;

  return (
    <form onSubmit={(e) => { e.preventDefault(); pagar.mutate(); }} className="grid gap-6 lg:grid-cols-[1fr_20rem]">
      <div className="space-y-6 rounded-3xl border bg-surface p-6 shadow-card">
        <div>
          <span className="text-sm font-medium">1. O que você quer ver</span>
          <div className="mt-1.5 grid gap-2 sm:grid-cols-2">
            {ORDEM.map((m) => {
              const cfg = MODULOS[m];
              const ativo = modulos.includes(m);
              const disponivel = aVenda(tabela, m);
              return (
                <button
                  key={m} type="button" disabled={!disponivel} aria-pressed={ativo}
                  onClick={() => setModulos(ativo ? modulos.filter((x) => x !== m) : ORDEM.filter((x) => x === m || modulos.includes(x)))}
                  className={cn("flex gap-3 rounded-xl border p-3 text-left disabled:opacity-50", ativo ? "border-brand-strong ring-2 ring-brand/25" : "hover:border-brand/40")}
                >
                  <cfg.Icone size={18} className="mt-0.5 shrink-0 text-brand-strong dark:text-brand" />
                  <span className="flex-1">
                    <span className="block text-sm font-medium">{cfg.rotulo}</span>
                    <span className="block text-xs text-muted">{disponivel ? `${precoCentavos(tabela.modulos[m])} por cidade/mês` : "Em breve"}</span>
                  </span>
                  {ativo && <Check size={16} className="text-brand-strong dark:text-brand" />}
                </button>
              );
            })}
          </div>
          {tabela.desconto_pacote_pct > 0 && (
            <p className="mt-2 text-xs text-muted">Levando Aluguel + Venda: <strong className="text-[#c25e0c] dark:text-[#F78524]">{tabela.desconto_pacote_pct}% de desconto</strong> no pacote.</p>
          )}
        </div>

        <div>
          <span className="text-sm font-medium">2. Cidades <span className="font-normal text-muted">(até {tabela.max_cidades})</span></span>
          {carregandoCidades ? <Skeleton className="mt-2 h-9" /> : (
            <Chips opcoes={cidadesDisp} valor={cidades} onChange={(v) => setCidades(v.slice(0, tabela.max_cidades))} />
          )}
        </div>

        {(profissional || usuarios > 1) && (
          <div>
            <span className="text-sm font-medium">3. Usuários <span className="font-normal text-muted">(você + sua equipe)</span></span>
            <Contador valor={usuarios} min={1} max={tabela.max_usuarios} onChange={setUsuarios} />
            <p className="mt-1 text-xs text-muted">
              {tabela.usuarios_incluidos} incluído{tabela.usuarios_incluidos > 1 ? "s" : ""}
              {tabela.preco_usuario_extra > 0 && ` · cada usuário a mais: ${precoCentavos(tabela.preco_usuario_extra)}/mês`}. Você convida a equipe depois de pagar.
            </p>
          </div>
        )}

        <div>
          <span className="text-sm font-medium">{profissional || usuarios > 1 ? "4" : "3"}. Como prefere pagar?</span>
          <div className="mt-1.5 grid gap-2 sm:grid-cols-2">
            {([
              { id: "mensal", Icone: Repeat, titulo: "Assinatura mensal", texto: "Renova sozinha todo mês. Cancele quando quiser." },
              { id: "avulso", Icone: CalendarClock, titulo: `Avulso (${tabela.dias_avulso} dias)`, texto: "Paga uma vez. Renova quando quiser." },
            ] as const).map(({ id, Icone, titulo, texto }) => (
              <button key={id} type="button" onClick={() => setForma(id)} aria-pressed={forma === id}
                className={cn("flex gap-3 rounded-xl border p-3 text-left", forma === id ? "border-brand-strong ring-2 ring-brand/25" : "hover:border-brand/40")}>
                <Icone size={18} className="mt-0.5 shrink-0 text-brand-strong dark:text-brand" />
                <span><span className="block text-sm font-medium">{titulo}</span><span className="block text-xs text-muted">{texto}</span></span>
              </button>
            ))}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="text-sm font-medium">Nome completo ou razão social</span>
            <input value={nome} onChange={(e) => setNome(e.target.value)} autoComplete="name" className={inputCls} />
          </label>
          <label className="block">
            <span className="text-sm font-medium">CPF ou CNPJ</span>
            <input value={doc} onChange={(e) => setDoc(mascaraDoc(e.target.value))} inputMode="numeric" className={inputCls} placeholder="000.000.000-00" />
          </label>
        </div>
        <p className="-mt-3 text-xs text-muted">Exigidos pelo sistema de pagamentos para emitir a cobrança.</p>
      </div>

      {/* Resumo do preço (o servidor recalcula ao cobrar) */}
      <aside className="h-fit space-y-4 rounded-3xl border bg-surface p-6 shadow-card lg:sticky lg:top-6">
        <p className="text-sm font-medium">Resumo</p>
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between gap-3">
            <dt className="text-muted">{modulos.map((m) => MODULOS[m as Modulo].rotulo).join(" + ") || "Nenhum módulo"} × {cidades.length || 1} cidade{cidades.length > 1 ? "s" : ""}</dt>
            <dd className="tabular">{precoCentavos(c.subtotal)}</dd>
          </div>
          {c.desconto > 0 && (
            <div className="flex justify-between gap-3 text-[#c25e0c] dark:text-[#F78524]"><dt>Desconto do pacote ({c.descontoPct}%)</dt><dd className="tabular">−{precoCentavos(c.desconto)}</dd></div>
          )}
          {c.extras > 0 && (
            <div className="flex justify-between gap-3"><dt className="text-muted">{c.extras} usuário{c.extras > 1 ? "s" : ""} a mais</dt><dd className="tabular">{precoCentavos(c.valorUsuarios)}</dd></div>
          )}
        </dl>
        <div className="flex items-baseline justify-between border-t pt-4">
          <span className="text-sm text-muted">{forma === "mensal" ? "Por mês" : `Por ${tabela.dias_avulso} dias`}</span>
          <span className="text-2xl font-semibold tracking-tight tabular">{precoCentavos(c.total)}</span>
        </div>
        {cidades.length === 0 && <p className="text-xs text-muted">Escolha pelo menos uma cidade.</p>}
        <label className="flex items-start gap-2.5 text-xs leading-relaxed text-muted">
          <input type="checkbox" checked={aceite} onChange={(e) => setAceite(e.target.checked)} className="mt-0.5 size-4 shrink-0 accent-[#F78524]" />
          <span>
            Li e aceito os <Link href="/termos" target="_blank" className="underline hover:text-text">Termos de uso</Link> e a{" "}
            <Link href="/privacidade" target="_blank" className="underline hover:text-text">Política de privacidade</Link>.
            {forma === "mensal" && " A assinatura renova todo mês até eu cancelar."} Posso desistir em até 7 dias com reembolso integral.
          </span>
        </label>
        {pagar.error && <p className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger" role="alert">{(pagar.error as Error).message}</p>}
        <button type="submit" disabled={!pronto || pagar.isPending}
          className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-[#F78524] font-medium text-white hover:bg-[#e2721a] disabled:opacity-50">
          {pagar.isPending ? <Loader2 size={18} className="animate-spin" /> : <Lock size={16} />} Ir para o pagamento
        </button>
        <p className="text-center text-xs text-muted">Pix, boleto ou cartão na página segura do Asaas. O acesso é liberado assim que o pagamento é confirmado.</p>
      </aside>
    </form>
  );
}

function Equipe() {
  const qc = useQueryClient();
  const { data, isLoading, error } = useQuery({ queryKey: ["equipe"], queryFn: equipe.listar });
  const [email, setEmail] = useState("");
  const atualizar = () => qc.invalidateQueries({ queryKey: ["equipe"] });
  const convidar = useMutation({ mutationFn: () => equipe.convidar(email), onSuccess: () => { setEmail(""); atualizar(); } });
  const remover = useMutation({ mutationFn: equipe.remover, onSuccess: atualizar });
  if (error) return null;

  return (
    <div className="rounded-3xl border bg-surface p-6 shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-2 font-semibold"><Users size={18} /> Sua equipe</p>
        {data && <p className="text-sm text-muted">{data.usuarios} usuários no plano · {data.vagas} vaga{data.vagas === 1 ? "" : "s"} livre{data.vagas === 1 ? "" : "s"}</p>}
      </div>
      <p className="mt-1 text-sm text-muted">Quem você convidar entra com o próprio e-mail e senha e usa o seu plano.</p>
      {isLoading ? <Skeleton className="mt-4 h-20" /> : (
        <ul className="mt-4 divide-y rounded-xl border">
          {data?.membros.length === 0 && <li className="p-3 text-sm text-muted">Ninguém na equipe ainda.</li>}
          {data?.membros.map((m) => (
            <li key={m.email} className="flex items-center justify-between gap-3 p-3 text-sm">
              <span className="min-w-0 truncate">{m.email}</span>
              <span className="flex shrink-0 items-center gap-3">
                <span className="text-xs text-muted">{m.situacao === "convidado" ? "Convite enviado" : "Ativo"}</span>
                <button onClick={() => { if (confirm(`Remover ${m.email} da equipe?`)) remover.mutate(m.email); }} className="text-muted hover:text-danger" aria-label={`Remover ${m.email}`}>
                  <Trash2 size={15} />
                </button>
              </span>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={(e) => { e.preventDefault(); convidar.mutate(); }} className="mt-4 flex gap-2">
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="email@dacorretora.com.br"
          className="h-10 min-w-0 flex-1 rounded-xl border bg-surface px-3.5 text-sm outline-none placeholder:text-muted focus:border-brand/60" />
        <button type="submit" disabled={!email.includes("@") || convidar.isPending || data?.vagas === 0}
          className="flex h-10 shrink-0 items-center gap-2 rounded-xl bg-brand-strong px-4 text-sm font-medium text-white hover:bg-brand disabled:opacity-50">
          {convidar.isPending ? <Loader2 size={15} className="animate-spin" /> : <UserPlus size={15} />} Convidar
        </button>
      </form>
      {(convidar.error || remover.error) && <p className="mt-2 text-sm text-danger">{((convidar.error || remover.error) as Error).message}</p>}
      <p className="mt-2 text-xs text-muted">Peça para a pessoa criar a conta em <strong>/entrar</strong> com esse e-mail; ela já entra na sua equipe.</p>
    </div>
  );
}

function MeuPlano() {
  const { data: conta } = useConta();
  const { usuario } = useSessao();
  const qc = useQueryClient();
  const cancelar = useMutation({
    mutationFn: pagamentos.cancelarAssinatura,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["conta", usuario?.uid] }),
  });
  if (!conta) return <Skeleton className="h-28 rounded-3xl" />;
  const a = conta.assinatura;
  return (
    <div className="rounded-3xl border bg-surface p-6 shadow-card">
      <p className="text-sm text-muted">Seu plano</p>
      <p className="mt-1 text-lg font-semibold">{conta.plano}</p>
      <p className="mt-1 text-sm text-muted">
        {conta.modulos.map((m) => MODULOS[m as Modulo]?.rotulo ?? m).join(" + ") || "Nenhum módulo"}
        {conta.cidades.length > 0 && ` · ${conta.cidades.join(", ")}`} ·{" "}
        {conta.vencida ? <span className="text-danger">venceu em {dataBr(conta.validade)}</span> : `válido até ${dataBr(conta.validade)}`}
      </p>
      {a?.status === "ativa" && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-surface-2 p-3 text-sm">
          <span className="flex items-center gap-2"><Repeat size={15} /> Assinatura mensal ativa</span>
          <button onClick={() => { if (confirm("Cancelar a renovação? O acesso continua até o fim do período pago.")) cancelar.mutate(); }}
            disabled={cancelar.isPending} className="text-sm text-danger hover:underline disabled:opacity-50">
            {cancelar.isPending ? "Cancelando…" : "Cancelar assinatura"}
          </button>
        </div>
      )}
      {a?.status === "cancelada" && <p className="mt-4 text-sm text-muted">Assinatura cancelada: o acesso segue até {dataBr(conta.validade)}.</p>}
      {cancelar.error && <p className="mt-3 text-sm text-danger">{(cancelar.error as Error).message}</p>}
    </div>
  );
}

export default function Planos() {
  const { usuario } = useSessao();
  const qc = useQueryClient();
  const { data: conta } = useConta();
  const { data: tabela, isLoading } = useQuery({ queryKey: ["precos"], queryFn: pagamentos.precos });

  // voltando do Asaas (outra aba ou botão voltar): confere se o pagamento já liberou o plano
  useEffect(() => {
    const atualizar = () => qc.invalidateQueries({ queryKey: ["conta", usuario?.uid] });
    window.addEventListener("focus", atualizar);
    return () => window.removeEventListener("focus", atualizar);
  }, [qc, usuario?.uid]);

  const algoAVenda = !!tabela && ORDEM.some((m) => aVenda(tabela, m));
  const profissional = !!conta && conta.segmento !== "pessoa";

  return (
    <div className="min-h-dvh bg-bg">
      <header className="border-b bg-surface">
        <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-5">
          <Link href={conta ? inicioPorModulos(conta.modulos) : "/venda"} className="flex items-center gap-2 text-sm text-muted hover:text-text">
            <ArrowLeft size={16} /> Voltar ao Radar
          </Link>
          <Image src="/logo_radar.png" alt="Radar Imobiliário" width={30} height={30} className="rounded-lg" />
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-8 px-5 py-10">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Meu plano</h1>
          <p className="mt-1 text-sm text-muted">Monte o plano do seu jeito: módulos, cidades e usuários.</p>
        </div>

        <MeuPlano />

        {conta?.membro_de_equipe ? (
          <p className="rounded-3xl border bg-surface p-6 text-sm text-muted">Seu acesso é pela equipe da sua imobiliária. Para mudar o plano, fale com o responsável pela conta.</p>
        ) : (
          <>
            {conta && conta.usuarios > 1 && !conta.vencida && <Equipe />}
            <section className="space-y-4">
              <h2 className="text-lg font-semibold">{conta?.assinatura?.status === "ativa" ? "Mudar de plano" : "Montar meu plano"}</h2>
              {isLoading || !conta ? <Skeleton className="h-96 rounded-3xl" /> : !algoAVenda || !tabela ? (
                <p className="rounded-3xl border bg-surface p-6 text-sm text-muted">Os planos ainda não estão à venda. Fale com a nossa equipe para contratar.</p>
              ) : (
                <MontarPlano tabela={tabela} profissional={profissional} />
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
