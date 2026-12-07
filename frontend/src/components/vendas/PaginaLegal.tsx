import Image from "next/image";
import Link from "next/link";
import { TERMOS_DATA } from "@/lib/empresa";
import RodapeVendas from "./RodapeVendas";

/** Moldura das páginas de texto legal (Termos de uso, Privacidade). */
export default function PaginaLegal({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <div className="min-h-dvh bg-bg">
      <header className="border-b bg-[#06281d] text-white">
        <div className="mx-auto flex h-16 max-w-3xl items-center px-5">
          <Link href="/" className="flex items-center gap-2.5">
            <Image src="/logo_radar.png" alt="" width={32} height={32} className="rounded-lg" />
            <span className="font-semibold tracking-tight">Radar Imobiliário</span>
          </Link>
        </div>
      </header>
      <main className="mx-auto max-w-3xl px-5 py-12">
        <h1 className="text-3xl font-semibold tracking-tight">{titulo}</h1>
        <p className="mt-2 text-sm text-muted">Última atualização: {TERMOS_DATA}</p>
        <article className="legal mt-10 space-y-4 text-[15px] leading-relaxed">{children}</article>
      </main>
      <RodapeVendas />
    </div>
  );
}
