"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { X } from "lucide-react";
import { cn } from "@/lib/cn";

/** Painel lateral (desktop) / folha inferior (celular). */
export function Sheet({
  aberto, onFechar, titulo, children, className,
}: { aberto: boolean; onFechar: () => void; titulo: string; children: React.ReactNode; className?: string }) {
  return (
    <Dialog.Root open={aberto} onOpenChange={(o) => !o && onFechar()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/40 backdrop-blur-[2px]" />
        <Dialog.Content
          className={cn(
            "fixed z-50 flex flex-col bg-surface shadow-2xl outline-none",
            "inset-x-0 bottom-0 max-h-[92dvh] rounded-t-3xl",
            "sm:inset-y-0 sm:right-0 sm:left-auto sm:max-h-none sm:w-[min(640px,100vw)] sm:rounded-none sm:rounded-l-3xl",
            className,
          )}
        >
          <Dialog.Title className="sr-only">{titulo}</Dialog.Title>
          <Dialog.Description className="sr-only">Detalhes</Dialog.Description>
          <Dialog.Close
            className="absolute top-3 right-3 z-10 grid size-9 place-items-center rounded-full bg-surface/80 backdrop-blur hover:bg-surface-2"
            aria-label="Fechar"
          >
            <X size={18} />
          </Dialog.Close>
          <div className="flex-1 overflow-y-auto">{children}</div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
