"use client";

import { Loader2 } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect } from "react";
import EscolhaSegmento from "@/components/conta/EscolhaSegmento";
import { useConta, useSessao } from "@/lib/auth";

/** Só renderiza o app com usuário logado (senão manda para /entrar e volta depois) e com perfil escolhido. */
export default function Protegido({ children }: { children: React.ReactNode }) {
  const { usuario, carregando } = useSessao();
  const { data: conta } = useConta();
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  useEffect(() => {
    if (!carregando && !usuario) {
      const voltar = `${pathname}${params.size ? `?${params}` : ""}`;
      router.replace(`/entrar?voltar=${encodeURIComponent(voltar)}`);
    }
  }, [carregando, usuario, pathname, params, router]);

  if (!usuario) {
    return (
      <div className="grid min-h-dvh place-items-center text-muted">
        <Loader2 className="animate-spin" />
      </div>
    );
  }
  // perfil ainda não escolhido (conta antiga ou cadastro interrompido): pergunta antes de abrir o app
  if (conta && !conta.segmento && conta.papel !== "admin") return <EscolhaSegmento />;
  return children;
}
