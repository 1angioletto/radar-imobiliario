"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Loader2 } from "lucide-react";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import SeletorSegmento from "@/components/conta/SeletorSegmento";
import { api } from "@/lib/api";
import { useSessao } from "@/lib/auth";
import { lerOrigem } from "@/lib/origem";
import { cadastroConcluido } from "@/lib/rastreio";
import { inicioPorModulos, type Segmento } from "@/lib/segmentos";

/** Tela de 1º acesso para quem ainda não escolheu o perfil (contas antigas ou cadastro interrompido). */
export default function EscolhaSegmento() {
  const { usuario } = useSessao();
  const qc = useQueryClient();
  const router = useRouter();
  const pathname = usePathname();
  const [segmento, setSegmento] = useState<Segmento | null>(null);

  const salvar = useMutation({
    mutationFn: (s: Segmento) => api.definirSegmento(s, lerOrigem()),
    onSuccess: (conta, s) => {
      qc.setQueryData(["conta", usuario?.uid], conta);
      // conta criada há menos de 1 dia (ex.: entrou com Google pela aba Entrar) conta como cadastro; não se repete por conta
      const criadaEm = Date.parse(usuario?.metadata.creationTime ?? "");
      if (usuario && Date.now() - criadaEm < 86_400_000) {
        const google = usuario.providerData.some((p) => p.providerId === "google.com");
        cadastroConcluido(usuario.uid, s, google ? "google" : "email");
      }
      const modulo = pathname.split("/")[1];
      if ((modulo === "venda" || modulo === "aluguel") && !conta.modulos.includes(modulo)) {
        router.replace(inicioPorModulos(conta.modulos));
      }
    },
  });

  return (
    <div className="grid min-h-dvh place-items-center px-6 py-12">
      <div className="w-full max-w-sm">
        <Image src="/logo_radar.png" alt="" width={44} height={44} className="rounded-xl" />
        <h1 className="mt-6 text-2xl font-semibold tracking-tight">Quem é você?</h1>
        <p className="mt-1 text-sm text-muted">Assim mostramos o que mais faz sentido para você.</p>
        <div className="mt-6">
          <SeletorSegmento valor={segmento} onChange={setSegmento} />
        </div>
        {salvar.error && (
          <p className="mt-4 rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger" role="alert">{(salvar.error as Error).message}</p>
        )}
        <button
          type="button"
          disabled={!segmento || salvar.isPending}
          onClick={() => segmento && salvar.mutate(segmento)}
          className="mt-6 flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-brand-strong text-sm font-medium text-white transition-colors hover:bg-brand disabled:opacity-50"
        >
          {salvar.isPending ? <Loader2 size={16} className="animate-spin" /> : <ArrowRight size={16} />} Continuar
        </button>
      </div>
    </div>
  );
}
