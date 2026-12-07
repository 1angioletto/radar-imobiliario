"use client";

import { ArrowLeft, Loader2, ShieldAlert } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { TemaToggle } from "@/components/shell/AppShell";
import MenuUsuario from "@/components/shell/MenuUsuario";
import { useConta } from "@/lib/auth";

/** Só administradores (a API também recusa: 403 em /api/admin/*). */
export default function ShellAdmin({ children }: { children: React.ReactNode }) {
  const { data: conta, isLoading } = useConta();

  return (
    <div className="min-h-dvh">
      <header className="sticky top-0 z-20 border-b bg-bg/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1200px] items-center gap-3 px-4 py-2.5 sm:px-6">
          <Link href="/venda" className="flex items-center gap-2.5">
            <Image src="/logo_radar.png" alt="" width={30} height={30} className="rounded-lg" />
            <span className="text-[15px] font-semibold tracking-tight">Administração</span>
          </Link>
          <Link href="/venda" className="ml-2 hidden items-center gap-1 text-sm text-muted hover:text-text sm:flex">
            <ArrowLeft size={14} /> Voltar ao app
          </Link>
          <span className="flex-1" />
          <TemaToggle />
          <MenuUsuario />
        </div>
      </header>
      <main className="mx-auto max-w-[1200px] px-4 py-6 sm:px-6">
        {isLoading ? (
          <div className="grid place-items-center py-24 text-muted"><Loader2 className="animate-spin" /></div>
        ) : conta?.papel !== "admin" ? (
          <div className="mx-auto mt-16 max-w-md text-center">
            <ShieldAlert className="mx-auto text-danger" />
            <p className="mt-3 font-medium">Acesso restrito à administração</p>
            <Link href="/venda" className="mt-4 inline-block text-sm text-brand-strong hover:underline dark:text-brand">Voltar ao app</Link>
          </div>
        ) : (
          children
        )}
      </main>
    </div>
  );
}
