"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CalendarClock, Check, Loader2, Lock, Repeat } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Chips } from "@/components/admin/ui";
import { Skeleton } from "@/components/ui/primitives";
import { pagamentos, type FormaPagamento, type PlanoPublico } from "@/lib/api";
import { useConta, useSessao } from "@/lib/auth";
import { cn } from "@/lib/cn";
import { precoCentavos } from "@/lib/format";
import { MODULOS } from "@/lib/modulos";
import { inicioPorModulos } from "@/lib/segmentos";
import type { Modulo } from "@/types";

const inputCls = "mt-1.5 h-11 w-full rounded-xl border bg-surface px-3.5 text-sm outline-none placeholder:text-muted focus:border-brand/60";

/** 000.000.000-00 ou 00.000.000/0000-00 enquanto digita. */
function mascaraDoc(v: string) {
  const d = v.replace(/\D/g, "").slice(0, 14);
  if (d.length <= 11) return d.replace(/(\d{3})(\d)/, "$1.$2").replace(/(\d{3})(\d)/, "$1.$2").replace(/(\d{3})(\d{1,2})$/, "$1-$2");
  return d.replace(/(\d{2})(\d)/, "$1.$2").replace(/(\d{3})(\d)/, "$1.$2").replace(/(\d{3})(\d)/, "$1/$2").replace(/(\d{4})(\d{1,2})$/, "$1-$2");
}

const dataBr = (iso?: string | null) => (iso ? new Date(`${iso.slice(0, 10)}T12:00:00`).toLocaleDateString("pt-BR") : "—");

function Checkout({ plano }: { plano: PlanoPublico }) {
  const { data: cidadesDisp = [], isLoading: carregandoCidades } = useQuery({
    queryKey: ["pagamentos", "cidades"], queryFn: pagamentos.cidades, enabled: plano.max_cidades > 0,
  });
  const [cidades, setCidades] = useState<string[]>([]);
  const [forma, setForma] = useState<FormaPagamento>("mensal");
  const [nome, setNome] = useState("");
  const [doc, setDoc] = useState("");

  const pagar = useMutation({
    mutationFn: () => pagamentos.checkout({ plano_id: plano.id, cidades, forma, nome, cpf_cnpj: doc }),
    // página segura do Asaas (Pix, boleto ou cartão)
    onSuccess: ({ url }) => window.location.assign(url),
  });

  const limite = plano.max_cidades;
  const faltaCidade = limite > 0 && cidades.length === 0;

  return (
    <form
      onSubmit={(e) => { e.preventDefault(); pagar.mutate(); }}
      className="space-y-5 rounded-3xl border bg-surface p-6 shadow-card"
    >
      <div>
        <p className="text-sm text-muted">Plano escolhido</p>
        <p className="text-lg font-semibold">{plano.nome} · {precoCentavos(plano.preco_centavos)}{forma === "mensal" ? "/mês" : ` por ${plano.dias} dias`}</p>
      </div>

      {limite > 0 && (
        <div>
          <span className="text-sm font-medium">Cidade{limite > 1 ? `s (até ${limite})` : ""}</span>
          {carregandoCidades ? <Skeleton className="mt-2 h-9" /> : (
            <Chips
              opcoes={cidadesDisp}
              valor={cidades}
              onChange={(v) => setCidades(limite === 1 ? v.slice(-1) : v.slice(0, limite))}
            />
          )}
        </div>
      )}

      <div>
        <span className="text-sm font-medium">Como prefere pagar?</span>
        <div className="mt-1.5 grid gap-2 sm:grid-cols-2">
          {([
            { id: "mensal", Icone: Repeat, titulo: "Assinatura mensal", texto: "Renova sozinha todo mês. Cancele quando quiser." },
            { id: "avulso", Icone: CalendarClock, titulo: `Avulso (${plano.dias} dias)`, texto: "Paga uma vez. Renova quando quiser." },
          ] as const).map(({ id, Icone, titulo, texto }) => (
            <button
              key={id} type="button" onClick={() => setForma(id)} aria-pressed={forma === id}
              className={cn("flex gap-3 rounded-xl border p-3 text-left", forma === id ? "border-brand-strong ring-2 ring-brand/25" : "hover:border-brand/40")}
            >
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
      <p className="text-xs text-muted">Exigidos pelo sistema de pagamentos para emitir a cobrança.</p>

      {pagar.error && <p className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger" role="alert">{(pagar.error as Error).message}</p>}

      <button
        type="submit" disabled={pagar.isPending || faltaCidade || nome.trim().length < 3 || doc.replace(/\D/g, "").length < 11}
        className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-[#F78524] font-medium text-white hover:bg-[#e2721a] disabled:opacity-50"
      >
        {pagar.isPending ? <Loader2 size={18} className="animate-spin" /> : <Lock size={16} />}
        Ir para o pagamento
      </button>
      <p className="text-center text-xs text-muted">Você escolhe Pix, boleto ou cartão na página segura do Asaas. O acesso é liberado assim que o pagamento é confirmado.</p>
    </form>
  );
}

function MinhaAssinatura() {
  const { data: conta } = useConta();
  const { usuario } = useSessao();
  const qc = useQueryClient();
  const cancelar = useMutation({
    mutationFn: pagamentos.cancelarAssinatura,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["conta", usuario?.uid] }),
  });
  if (!conta) return null;
  const a = conta.assinatura;
  return (
    <div className="rounded-3xl border bg-surface p-6 shadow-card">
      <p className="text-sm text-muted">Seu plano</p>
      <p className="mt-1 text-lg font-semibold">{conta.plano}</p>
      <p className="mt-1 text-sm text-muted">
        {conta.modulos.map((m) => MODULOS[m as Modulo]?.rotulo ?? m).join(" + ") || "Nenhum módulo"} ·{" "}
        {conta.vencida ? <span className="text-danger">venceu em {dataBr(conta.validade)}</span> : `válido até ${dataBr(conta.validade)}`}
      </p>
      {a?.status === "ativa" && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-surface-2 p-3 text-sm">
          <span className="flex items-center gap-2"><Repeat size={15} /> Assinatura mensal ativa</span>
          <button
            onClick={() => { if (confirm("Cancelar a renovação? O acesso continua até o fim do período pago.")) cancelar.mutate(); }}
            disabled={cancelar.isPending}
            className="text-sm text-danger hover:underline disabled:opacity-50"
          >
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
  const params = useSearchParams();
  const { usuario } = useSessao();
  const qc = useQueryClient();
  const { data: conta } = useConta();
  const { data: planos, isLoading } = useQuery({ queryKey: ["planos-publicos"], queryFn: pagamentos.planos });
  const [escolhido, setEscolhido] = useState<string | null>(params.get("plano"));
  const aVenda = planos?.filter((p) => p.preco_centavos > 0) ?? [];
  const plano = aVenda.find((p) => p.id === escolhido);

  // voltando do Asaas (outra aba ou botão voltar): confere se o pagamento já liberou o plano
  useEffect(() => {
    const atualizar = () => qc.invalidateQueries({ queryKey: ["conta", usuario?.uid] });
    window.addEventListener("focus", atualizar);
    return () => window.removeEventListener("focus", atualizar);
  }, [qc, usuario?.uid]);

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
          <h1 className="text-2xl font-semibold tracking-tight">Planos</h1>
          <p className="mt-1 text-sm text-muted">Escolha o plano, a forma de pagamento e pague com Pix, boleto ou cartão.</p>
        </div>

        <MinhaAssinatura />

        {isLoading ? <Skeleton className="h-40 rounded-3xl" /> : aVenda.length === 0 ? (
          <p className="rounded-3xl border bg-surface p-6 text-sm text-muted">Os planos ainda não estão à venda. Fale com a nossa equipe para contratar.</p>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {aVenda.map((p) => (
              <button
                key={p.id} onClick={() => setEscolhido(p.id)} aria-pressed={escolhido === p.id}
                className={cn("rounded-2xl border bg-surface p-4 text-left shadow-card transition-colors",
                  escolhido === p.id ? "border-brand-strong ring-2 ring-brand/25" : "hover:border-brand/40")}
              >
                <span className="flex items-center justify-between font-semibold">{p.nome}{escolhido === p.id && <Check size={16} className="text-brand-strong dark:text-brand" />}</span>
                <span className="mt-1 block text-xl font-semibold tracking-tight">{precoCentavos(p.preco_centavos)}<span className="text-sm font-normal text-muted">/mês</span></span>
                <span className="mt-2 block text-xs text-muted">{p.modulos.map((m) => MODULOS[m as Modulo]?.rotulo ?? m).join(" + ")} · {p.max_cidades ? `${p.max_cidades} cidade(s)` : "todas as cidades"}</span>
              </button>
            ))}
          </div>
        )}

        {plano && <Checkout key={plano.id} plano={plano} />}
      </main>
    </div>
  );
}
