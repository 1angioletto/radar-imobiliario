"use client";

import * as Popover from "@radix-ui/react-popover";
import { CreditCard, LogOut, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useConta, useSessao } from "@/lib/auth";
import { MODULOS } from "@/lib/modulos";
import type { Modulo } from "@/types";

function dataBr(iso: string | null | undefined) {
  return iso ? new Date(`${iso}T12:00:00`).toLocaleDateString("pt-BR") : null;
}

export default function MenuUsuario() {
  const { usuario, sair } = useSessao();
  const { data: conta } = useConta();
  if (!usuario) return null;
  const inicial = (usuario.email ?? "?").charAt(0).toUpperCase();

  return (
    <Popover.Root>
      <Popover.Trigger
        className="grid size-9 shrink-0 place-items-center rounded-full bg-brand-strong text-sm font-semibold text-white hover:bg-brand"
        aria-label="Sua conta"
      >
        {inicial}
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content align="end" sideOffset={8} className="z-50 w-72 rounded-2xl border bg-surface p-4 shadow-card">
          <p className="truncate text-sm font-medium">{usuario.email}</p>
          {conta && (
            <div className="mt-3 space-y-2 rounded-xl bg-surface-2 p-3 text-xs">
              <p className="flex justify-between"><span className="text-muted">Plano</span><span className="font-medium">{conta.plano}</span></p>
              <p className="flex justify-between gap-3">
                <span className="text-muted">Módulos</span>
                <span className="text-right font-medium">{conta.modulos.map((m) => MODULOS[m as Modulo]?.rotulo ?? m).join(", ")}</span>
              </p>
              <p className="flex justify-between gap-3">
                <span className="text-muted">Cidades</span>
                <span className="text-right font-medium">{conta.cidades.length ? conta.cidades.join(", ") : "Todas"}</span>
              </p>
              {conta.validade && (
                <p className="flex justify-between">
                  <span className="text-muted">{conta.vencida ? "Venceu em" : "Válido até"}</span>
                  <span className={conta.vencida ? "font-medium text-danger" : "font-medium"}>{dataBr(conta.validade)}</span>
                </p>
              )}
            </div>
          )}
          <Link
            href="/planos"
            className="mt-3 flex h-9 w-full items-center justify-center gap-2 rounded-xl bg-surface-2 text-sm font-medium hover:bg-surface-3"
          >
            <CreditCard size={15} /> Meu plano
          </Link>
          {conta?.papel === "admin" && (
            <Link
              href="/admin"
              className="mt-3 flex h-9 w-full items-center justify-center gap-2 rounded-xl bg-surface-2 text-sm font-medium hover:bg-surface-3"
            >
              <ShieldCheck size={15} /> Administração
            </Link>
          )}
          <button
            onClick={sair}
            className="mt-3 flex h-9 w-full items-center justify-center gap-2 rounded-xl border text-sm hover:bg-surface-2"
          >
            <LogOut size={15} /> Sair
          </button>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
