"use client";

import { useQuery } from "@tanstack/react-query";
import { BadgeDollarSign, CreditCard, Mail, Users } from "lucide-react";
import { parseAsStringLiteral, useQueryState } from "nuqs";
import Convites from "@/components/admin/Convites";
import Planos from "@/components/admin/Planos";
import Precos from "@/components/admin/Precos";
import Usuarios from "@/components/admin/Usuarios";
import Kpi from "@/components/ui/Kpi";
import { PageHeader } from "@/components/ui/primitives";
import { admin } from "@/lib/api";
import { cn } from "@/lib/cn";

const ABAS = [
  { id: "usuarios", rotulo: "Usuários", Icone: Users },
  { id: "convites", rotulo: "Liberar acesso", Icone: Mail },
  { id: "precos", rotulo: "Preços", Icone: BadgeDollarSign },
  { id: "planos", rotulo: "Planos (liberação manual)", Icone: CreditCard },
] as const;

export default function PainelAdmin() {
  const [aba, setAba] = useQueryState("aba", parseAsStringLiteral(ABAS.map((a) => a.id)).withDefault("usuarios"));
  const { data: r } = useQuery({ queryKey: ["admin", "resumo"], queryFn: admin.resumo });
  const s = r?.por_situacao ?? {};
  const pagantes = (s.ativo ?? 0) + (s.vencendo ?? 0);

  return (
    <div className="space-y-6">
      <PageHeader titulo="Administração" sub="Usuários, acessos e planos do Radar" />
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi rotulo="Usuários" Icone={Users} carregando={!r} valor={r?.usuarios ?? 0} detalhe={r && `${r.convites} convite(s) pendente(s)`} />
        <Kpi rotulo="Com plano ativo" Icone={CreditCard} destaque carregando={!r} valor={pagantes} detalhe={r && `${s.vencendo ?? 0} vencem em 7 dias`} />
        <Kpi rotulo="Em teste" Icone={Users} carregando={!r} valor={s.teste ?? 0} detalhe="potenciais clientes" />
        <Kpi rotulo="Vencidos" Icone={Users} carregando={!r} valor={s.vencido ?? 0} detalhe={r && `${s.desativado ?? 0} desativado(s)`} />
      </div>

      <div className="flex gap-1 overflow-x-auto border-b">
        {ABAS.map(({ id, rotulo, Icone }) => (
          <button
            key={id}
            onClick={() => setAba(id === "usuarios" ? null : id)}
            className={cn(
              "-mb-px flex shrink-0 items-center gap-2 border-b-2 px-4 py-2.5 text-sm transition-colors",
              aba === id ? "border-brand-strong font-medium text-text" : "border-transparent text-muted hover:text-text",
            )}
          >
            <Icone size={15} /> {rotulo}
          </button>
        ))}
      </div>

      {aba === "usuarios" && <Usuarios />}
      {aba === "convites" && <Convites />}
      {aba === "precos" && <Precos />}
      {aba === "planos" && <Planos />}
    </div>
  );
}
