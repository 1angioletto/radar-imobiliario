"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  carregarRastreio,
  lerConsentimento,
  paginaVista,
  rastreioConfigurado,
  salvarConsentimento,
  type Consentimento,
} from "@/lib/rastreio";

/** Aviso de cookies de medição (LGPD) e envio das visitas de página. */
export default function AvisoCookies() {
  const pathname = usePathname();
  const [decisao, setDecisao] = useState<Consentimento | null | "carregando">("carregando");

  useEffect(() => {
    setDecisao(lerConsentimento());
  }, []);

  useEffect(() => {
    if (decisao === "aceito" && carregarRastreio()) paginaVista();
  }, [decisao, pathname]);

  if (!rastreioConfigurado || decisao !== null) return null;

  const decidir = (v: Consentimento) => {
    salvarConsentimento(v);
    setDecisao(v);
  };

  return (
    <div
      role="dialog"
      aria-label="Aviso de cookies"
      className="fixed inset-x-3 bottom-20 z-50 mx-auto max-w-xl rounded-2xl border bg-surface p-4 text-sm shadow-card lg:bottom-4"
    >
      <p>
        Usamos cookies de medição (Meta e Google) para saber quais anúncios trazem visitas ao Radar. Você pode recusar
        sem perder nada do site. <Link href="/privacidade" className="underline">Política de privacidade</Link>
      </p>
      <div className="mt-3 flex justify-end gap-2">
        <button onClick={() => decidir("recusado")} className="rounded-xl border px-4 py-2 font-medium">
          Recusar
        </button>
        <button onClick={() => decidir("aceito")} className="rounded-xl bg-brand-strong px-4 py-2 font-medium text-white">
          Aceitar
        </button>
      </div>
    </div>
  );
}
