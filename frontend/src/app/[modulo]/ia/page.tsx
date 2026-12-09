"use client";

import { useMutation } from "@tanstack/react-query";
import { ArrowUp, Loader2, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Card, PageHeader } from "@/components/ui/primitives";
import { api } from "@/lib/api";
import { useFiltros } from "@/lib/filtros";

const SUGESTOES = {
  venda: [
    "Quais são os 5 melhores imóveis para comprar agora e por quê?",
    "Quais bairros têm mais desconto em relação ao mercado?",
    "Onde há sinais fortes de negociação (queda de preço, muito tempo anunciado)?",
    "Monte uma estratégia para investir até R$ 500 mil.",
  ],
  aluguel: [
    "Quais aluguéis estão mais abaixo do valor de mercado?",
    "Qual o aluguel mediano por bairro para uma casa de 3 quartos?",
    "Em quais bairros os imóveis demoram mais para alugar?",
    "Quanto cobrar de aluguel numa casa de 120 m² no Centro?",
  ],
};

type Msg = { papel: "user" | "ia"; texto: string; modelo?: string | null };

/** Markdown mínimo: **negrito**, listas e parágrafos (sem HTML do modelo). */
function Texto({ texto }: { texto: string }) {
  return (
    <div className="space-y-2 text-sm leading-relaxed">
      {texto.split(/\n{2,}/).map((bloco, i) => {
        const linhas = bloco.split("\n");
        const lista = linhas.every((l) => /^\s*([-*•]|\d+\.)\s/.test(l));
        const inline = (l: string) =>
          l.split(/(\*\*[^*]+\*\*)/g).map((p, j) => (p.startsWith("**") ? <strong key={j}>{p.slice(2, -2)}</strong> : p));
        if (lista)
          return <ul key={i} className="list-disc space-y-1 pl-5">{linhas.map((l, j) => <li key={j}>{inline(l.replace(/^\s*([-*•]|\d+\.)\s/, ""))}</li>)}</ul>;
        if (/^#{1,4}\s/.test(bloco)) return <p key={i} className="font-semibold">{inline(bloco.replace(/^#+\s/, ""))}</p>;
        return <p key={i}>{linhas.map((l, j) => <span key={j}>{inline(l)}{j < linhas.length - 1 && <br />}</span>)}</p>;
      })}
    </div>
  );
}

export default function AnalistaIA() {
  const { filtros, ativos, modulo } = useFiltros();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  // conversa nova ao trocar de módulo: o contexto de dados é outro
  useEffect(() => { setMsgs([]); }, [modulo]);
  const [texto, setTexto] = useState("");
  const fim = useRef<HTMLDivElement>(null);

  const perguntar = useMutation({
    mutationFn: (p: string) => api.perguntarIA(p, filtros),
    onSuccess: (r) => setMsgs((m) => [...m, { papel: "ia", texto: r.resposta, modelo: r.modelo }]),
    onError: (e) => setMsgs((m) => [...m, { papel: "ia", texto: `⚠️ ${(e as Error).message}` }]),
  });

  // chaves: no Chrome novo o scrollIntoView devolve uma Promise, e o React
  // trataria esse retorno como função de limpeza (quebrava a página)
  useEffect(() => {
    fim.current?.scrollIntoView({ behavior: "smooth" });
  }, [msgs, perguntar.isPending]);

  const enviar = (p: string) => {
    const t = p.trim();
    if (!t || perguntar.isPending) return;
    setMsgs((m) => [...m, { papel: "user", texto: t }]);
    setTexto("");
    perguntar.mutate(t);
  };

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6">
      <PageHeader
        titulo="Analista IA"
        sub={`Responde com base nos imóveis e bairros ${ativos ? "dos filtros atuais" : "de toda a base"} — não inventa dados.`}
      />

      {msgs.length === 0 && (
        <div className="grid gap-3 sm:grid-cols-2">
          {SUGESTOES[modulo].map((s) => (
            <button key={s} onClick={() => enviar(s)} className="rounded-2xl border bg-surface p-4 text-left text-sm shadow-card transition hover:border-brand/40">
              <Sparkles size={15} className="mb-2 text-brand-strong dark:text-brand" />
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="space-y-4">
        {msgs.map((m, i) =>
          m.papel === "user" ? (
            <div key={i} className="ml-auto max-w-[85%] rounded-2xl rounded-br-md bg-brand-strong px-4 py-2.5 text-sm text-white">{m.texto}</div>
          ) : (
            <Card key={i} className="p-4 sm:p-5">
              <Texto texto={m.texto} />
              {m.modelo && <p className="mt-3 text-[11px] text-muted">{m.modelo}</p>}
            </Card>
          ),
        )}
        {perguntar.isPending && (
          <Card className="flex items-center gap-2 p-4 text-sm text-muted"><Loader2 size={15} className="animate-spin" /> Analisando os dados...</Card>
        )}
        <div ref={fim} />
      </div>

      <form
        onSubmit={(e) => { e.preventDefault(); enviar(texto); }}
        className="sticky bottom-20 flex items-end gap-2 rounded-2xl border bg-surface p-2 shadow-card lg:bottom-6"
      >
        <textarea
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); enviar(texto); } }}
          rows={1}
          placeholder="Pergunte sobre preços, bairros, oportunidades..."
          className="max-h-40 min-h-10 flex-1 resize-none bg-transparent px-3 py-2 text-sm outline-none placeholder:text-muted"
        />
        <button type="submit" disabled={!texto.trim() || perguntar.isPending} className="grid size-10 place-items-center rounded-xl bg-brand-strong text-white disabled:opacity-40" aria-label="Enviar">
          <ArrowUp size={18} />
        </button>
      </form>
    </div>
  );
}
