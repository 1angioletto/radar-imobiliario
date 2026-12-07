"use client";

import Image from "next/image";
import Link from "next/link";
import { useSessao } from "@/lib/auth";

export default function CabecalhoVendas() {
  const { usuario } = useSessao();
  return (
    <header className="absolute inset-x-0 top-0 z-20">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
        <Link href="/" className="flex items-center gap-2.5 text-white">
          <Image src="/logo_radar.png" alt="" width={34} height={34} className="rounded-lg" />
          <span className="font-semibold tracking-tight">Radar Imobiliário</span>
        </Link>
        <nav className="flex items-center gap-1 text-sm text-white/80">
          <a href="#como-funciona" className="hidden rounded-lg px-3 py-2 hover:text-white sm:block">Como funciona</a>
          <a href="#profissionais" className="hidden rounded-lg px-3 py-2 hover:text-white sm:block">Para profissionais</a>
          <a href="#planos" className="hidden rounded-lg px-3 py-2 hover:text-white sm:block">Planos</a>
          {usuario ? (
            <Link href="/venda" className="ml-2 rounded-xl bg-white px-4 py-2 font-medium text-[#06281d] hover:bg-white/90">Abrir o Radar</Link>
          ) : (
            <Link href="/entrar" className="ml-2 rounded-xl border border-white/25 px-4 py-2 font-medium text-white hover:bg-white/10">Entrar</Link>
          )}
        </nav>
      </div>
    </header>
  );
}
