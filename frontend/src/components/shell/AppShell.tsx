"use client";

import { BarChart3, Flame, Lock, Map, MapPinned, Moon, Sparkles, Sun } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { useTheme } from "next-themes";
import { Suspense, useEffect, useState } from "react";
import FilterBar from "@/components/filtros/FilterBar";
import PropertyDrawer from "@/components/imovel/PropertyDrawer";
import { cn } from "@/lib/cn";
import { useConta } from "@/lib/auth";
import { useModulo } from "@/lib/filtros";
import { LISTA_MODULOS } from "@/lib/modulos";
import Bloqueio from "./Bloqueio";
import MenuUsuario from "./MenuUsuario";

// hrefs relativos ao módulo atual (/venda/..., /aluguel/...)
const NAV = [
  { href: "", rotulo: "Visão geral", Icone: BarChart3 },
  { href: "/oportunidades", rotulo: "Oportunidades", Icone: Flame },
  { href: "/mapa", rotulo: "Mapa", Icone: Map },
  { href: "/regioes", rotulo: "Regiões", Icone: MapPinned },
  { href: "/ia", rotulo: "Analista IA", Icone: Sparkles },
];

/** Segmento da página atual sem o módulo: "/venda/mapa" → "/mapa". */
function useSubpagina() {
  const pathname = usePathname();
  return pathname.replace(/^\/(venda|aluguel)/, "");
}

function useHrefComFiltros() {
  const params = useSearchParams();
  const modulo = useModulo();
  return (href: string, paraModulo: string = modulo) => {
    href = `/${paraModulo}${href}`;
    const p = new URLSearchParams(params.toString());
    p.delete("imovel");
    p.delete("page");
    const s = p.toString();
    return s ? `${href}?${s}` : href;
  };
}

export function TemaToggle() {
  const { resolvedTheme, setTheme } = useTheme();
  const [montado, setMontado] = useState(false);
  useEffect(() => { setMontado(true); }, []);
  const escuro = montado && resolvedTheme === "dark";
  return (
    <button
      onClick={() => setTheme(escuro ? "light" : "dark")}
      className="grid size-9 shrink-0 place-items-center rounded-full border bg-surface hover:bg-surface-2"
      aria-label="Alternar tema"
    >
      {escuro ? <Sun size={16} /> : <Moon size={16} />}
    </button>
  );
}

function SeletorModulo() {
  const modulo = useModulo();
  const sub = useSubpagina();
  const comFiltros = useHrefComFiltros();
  const { data: conta } = useConta();
  return (
    <div className="flex shrink-0 rounded-full border bg-surface p-0.5" role="tablist" aria-label="Módulo">
      {LISTA_MODULOS.map(({ id, rotulo, Icone }) => {
        const liberado = !conta || conta.modulos.includes(id);
        const ativo = id === modulo;
        return (
          <Link
            key={id}
            href={comFiltros(sub, id)}
            role="tab"
            aria-selected={ativo}
            className={cn(
              "inline-flex h-8 items-center gap-1.5 rounded-full px-3 text-sm transition-colors",
              ativo ? "bg-brand-strong font-medium text-white" : "text-muted hover:text-text",
            )}
          >
            {liberado ? <Icone size={14} /> : <Lock size={13} />}
            <span className="hidden sm:inline">{rotulo}</span>
          </Link>
        );
      })}
    </div>
  );
}

function Nav() {
  const sub = useSubpagina();
  const comFiltros = useHrefComFiltros();
  return (
    <>
      {/* desktop */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r bg-surface px-3 py-5 lg:flex">
        <Link href={comFiltros("")} className="mb-8 flex items-center gap-2.5 px-2">
          <Image src="/logo_radar.png" alt="" width={34} height={34} className="rounded-lg" />
          <div className="leading-tight">
            <p className="text-[15px] font-semibold tracking-tight">Radar</p>
            <p className="text-[11px] text-muted">Imobiliário</p>
          </div>
        </Link>
        <nav className="space-y-0.5">
          {NAV.map(({ href, rotulo, Icone }) => {
            const ativo = sub === href;
            return (
              <Link
                key={href}
                href={comFiltros(href)}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition-colors",
                  ativo ? "bg-brand-soft font-medium text-brand-strong dark:text-brand" : "text-muted hover:bg-surface-2 hover:text-text",
                )}
              >
                <Icone size={17} />
                {rotulo}
              </Link>
            );
          })}
        </nav>
        <p className="mt-auto px-3 text-[11px] leading-relaxed text-muted">
          Dados da OLX e do VivaReal coletados diariamente. Score compara o preço/m² com a mediana da região.
        </p>
      </aside>

      {/* celular */}
      <nav className="fixed inset-x-0 bottom-0 z-30 flex border-t bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden">
        {NAV.map(({ href, rotulo, Icone }) => {
          const ativo = sub === href;
          return (
            <Link
              key={href}
              href={comFiltros(href)}
              className={cn("flex flex-1 flex-col items-center gap-0.5 py-2 text-[10px]", ativo ? "text-brand-strong dark:text-brand" : "text-muted")}
            >
              <Icone size={19} />
              {rotulo.split(" ")[0]}
            </Link>
          );
        })}
      </nav>
    </>
  );
}

/** Mostra os dados só se o módulo está no plano e o plano está válido. */
function ConteudoLiberado({ children }: { children: React.ReactNode }) {
  const modulo = useModulo();
  const { data: conta } = useConta();
  if (conta && (conta.vencida || !conta.modulos.includes(modulo))) {
    return <Bloqueio conta={conta} modulo={modulo} />;
  }
  return children;
}

export default function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <Suspense>
      <Nav />
      <div className="lg:pl-60">
        <div className="sticky top-0 z-20 border-b bg-bg/85 backdrop-blur-md">
          <div className="mx-auto flex max-w-[1400px] items-center gap-3 px-4 py-2.5 sm:px-6">
            <SeletorModulo />
            <div className="min-w-0 flex-1">
              <FilterBar />
            </div>
            <TemaToggle />
            <MenuUsuario />
          </div>
        </div>
        <main className="mx-auto max-w-[1400px] px-4 pt-6 pb-24 sm:px-6 lg:pb-10">
          <ConteudoLiberado>{children}</ConteudoLiberado>
        </main>
      </div>
      <PropertyDrawer />
    </Suspense>
  );
}
