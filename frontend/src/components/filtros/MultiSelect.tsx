"use client";

import * as Popover from "@radix-ui/react-popover";
import { Command } from "cmdk";
import { Check, ChevronDown } from "lucide-react";
import { cn } from "@/lib/cn";

export default function MultiSelect({
  rotulo, opcoes, selecionadas, onChange, formatar = (v) => v,
}: {
  rotulo: string;
  opcoes: string[];
  selecionadas: string[];
  onChange: (v: string[]) => void;
  formatar?: (v: string) => string;
}) {
  const ativo = selecionadas.length > 0;
  const alternar = (v: string) =>
    onChange(selecionadas.includes(v) ? selecionadas.filter((s) => s !== v) : [...selecionadas, v]);

  return (
    <Popover.Root>
      <Popover.Trigger
        className={cn(
          "inline-flex h-9 shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-sm transition-colors",
          ativo ? "border-brand/40 bg-brand-soft text-brand-strong dark:text-brand" : "bg-surface hover:bg-surface-2",
        )}
      >
        {rotulo}
        {ativo && (
          <span className="tabular rounded-full bg-brand-strong px-1.5 text-[11px] font-semibold text-white">
            {selecionadas.length}
          </span>
        )}
        <ChevronDown size={14} className="opacity-60" />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content align="start" sideOffset={6} className="z-50 w-64 rounded-xl border bg-surface p-1 shadow-card">
          <Command>
            {opcoes.length > 8 && (
              <Command.Input
                placeholder={`Buscar ${rotulo.toLowerCase()}...`}
                className="mb-1 h-9 w-full rounded-lg bg-surface-2 px-3 text-sm outline-none placeholder:text-muted"
              />
            )}
            <Command.List className="max-h-72 overflow-y-auto">
              <Command.Empty className="px-3 py-6 text-center text-sm text-muted">Nada encontrado</Command.Empty>
              {opcoes.map((o) => {
                const marcado = selecionadas.includes(o);
                return (
                  <Command.Item
                    key={o}
                    value={o}
                    onSelect={() => alternar(o)}
                    className="flex cursor-pointer items-center gap-2 rounded-lg px-2.5 py-2 text-sm data-[selected=true]:bg-surface-2"
                  >
                    <span className={cn("grid size-4 place-items-center rounded border", marcado && "border-brand-strong bg-brand-strong text-white")}>
                      {marcado && <Check size={12} strokeWidth={3} />}
                    </span>
                    <span className="truncate">{formatar(o)}</span>
                  </Command.Item>
                );
              })}
            </Command.List>
          </Command>
          {ativo && (
            <button onClick={() => onChange([])} className="mt-1 w-full rounded-lg px-2 py-1.5 text-xs text-muted hover:bg-surface-2">
              Limpar seleção
            </button>
          )}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
