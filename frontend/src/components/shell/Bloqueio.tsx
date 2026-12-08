"use client";

import { Lock, MessageCircle } from "lucide-react";
import Link from "next/link";
import type { Conta } from "@/lib/api";
import { CONTATO_URL } from "@/lib/empresa";
import { MODULOS } from "@/lib/modulos";
import type { Modulo } from "@/types";

// Link de contato comercial (NEXT_PUBLIC_CONTATO_URL sobrescreve, ex.: WhatsApp)
const CONTATO = process.env.NEXT_PUBLIC_CONTATO_URL || CONTATO_URL;

/** Tela no lugar dos dados quando o módulo não está no plano ou o plano venceu. */
export default function Bloqueio({ conta, modulo }: { conta: Conta; modulo: Modulo }) {
  const cfg = MODULOS[modulo];
  const vencida = conta.vencida;
  const outro = conta.modulos.find((m) => m !== modulo) as Modulo | undefined;

  return (
    <div className="mx-auto mt-10 max-w-lg rounded-3xl border bg-surface p-8 text-center shadow-card">
      <span className="mx-auto grid size-14 place-items-center rounded-2xl bg-brand-soft text-brand-strong dark:text-brand">
        {vencida ? <Lock size={24} /> : <cfg.Icone size={24} />}
      </span>
      <h1 className="mt-5 text-xl font-semibold tracking-tight">
        {vencida ? "Seu plano venceu" : `Adicione o módulo ${cfg.rotulo}`}
      </h1>
      <p className="mt-2 text-sm leading-relaxed text-muted">
        {vencida
          ? `O plano ${conta.plano} terminou. Renove para voltar a ver as oportunidades e o termômetro de bairros.`
          : `${cfg.descricao} Seu plano atual (${conta.plano}) não inclui este módulo.`}
      </p>
      <Link
        href="/planos"
        className="mt-6 inline-flex h-11 items-center gap-2 rounded-xl bg-brand-strong px-5 text-sm font-medium text-white hover:bg-brand"
      >
        <Lock size={16} /> {vencida ? "Renovar plano" : "Ver planos"}
      </Link>
      {CONTATO ? (
        <a
          href={CONTATO}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-3 flex items-center justify-center gap-2 text-sm text-muted hover:text-text"
        >
          <MessageCircle size={15} /> Prefere falar com a gente?
        </a>
      ) : null}
      {!vencida && outro && (
        <p className="mt-4 text-sm">
          <Link href={`/${outro}`} className="text-brand-strong hover:underline dark:text-brand">
            Voltar para {MODULOS[outro].rotulo}
          </Link>
        </p>
      )}
    </div>
  );
}
