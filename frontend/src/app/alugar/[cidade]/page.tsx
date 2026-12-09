import { ArrowRight, BedDouble, ChartNoAxesColumnIncreasing, Flame, Lock, Ruler, Search } from "lucide-react";
import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import Foto from "@/components/imovel/Foto";
import LinkCadastro from "@/components/vendas/LinkCadastro";
import RodapeVendas from "@/components/vendas/RodapeVendas";
import { moeda, num } from "@/lib/format";

// Página de campanha: mostra uma amostra real antes de pedir o cadastro.
// Os UTMs do link ficam guardados no navegador (Providers) e vão junto no cadastro.

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const CADASTRO = "/entrar?perfil=pessoa";

interface ItemVitrine {
  bairro: string | null;
  tipo_imovel: string | null;
  preco: number | null;
  preco_normal: number | null;
  area_total_m2: number | null;
  quartos: number | null;
  percentual_abaixo_mediana: number | null;
  imagem_url: string | null;
}

interface Vitrine {
  cidade: string;
  total: number;
  bairros: number;
  oportunidades_fortes: number;
  amostra: ItemVitrine[];
}

type Params = { params: Promise<{ cidade: string }> };

async function buscar(slug: string): Promise<Vitrine | "nao-atendida" | null> {
  try {
    const res = await fetch(`${API}/api/publico/vitrine/${encodeURIComponent(slug)}?modulo=aluguel`, {
      next: { revalidate: 1800 },
    });
    if (res.status === 404) return "nao-atendida";
    return res.ok ? await res.json() : null;
  } catch {
    return null; // API fora do ar: a página abre mesmo assim, só sem a amostra
  }
}

async function carregar(slug: string): Promise<Vitrine | null> {
  const v = await buscar(slug);
  if (v === "nao-atendida") notFound();
  return v;
}

function nomeCidade(slug: string, v: Vitrine | null) {
  return v?.cidade ?? slug.split("-").map((p) => p.charAt(0).toUpperCase() + p.slice(1)).join(" ");
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { cidade } = await params;
  const v = await carregar(cidade);
  const nome = nomeCidade(cidade, v);
  return {
    title: `Aluguel em ${nome} abaixo do preço do bairro · Radar Imobiliário`,
    description: `Veja quais aluguéis em ${nome} estão abaixo do preço normal do bairro. Atualizado todos os dias. 7 dias grátis.`,
  };
}

const PASSOS = [
  { Icone: Search, texto: "Lemos todo dia os anúncios de aluguel da cidade nos principais portais." },
  { Icone: ChartNoAxesColumnIncreasing, texto: "Comparamos o preço de cada um com o normal do próprio bairro, por m²." },
  { Icone: Flame, texto: "Os que estão abaixo do normal sobem para o topo, com o link do anúncio." },
];

function Cartao({ item }: { item: ItemVitrine }) {
  const tipo = item.tipo_imovel ? item.tipo_imovel.charAt(0).toUpperCase() + item.tipo_imovel.slice(1) : "Imóvel";
  return (
    <div className="overflow-hidden rounded-3xl border bg-surface shadow-card">
      <div className="relative">
        <Foto src={item.imagem_url} alt={`${tipo} para alugar no ${item.bairro ?? "bairro"}`} className="aspect-[4/3] w-full" />
        {item.percentual_abaixo_mediana != null && (
          <span className="absolute top-3 left-3 rounded-full bg-[#F78524] px-3 py-1 text-sm font-semibold text-white shadow">
            {Math.round(item.percentual_abaixo_mediana)}% abaixo do bairro
          </span>
        )}
      </div>
      <div className="p-5">
        <p className="text-sm text-muted">{tipo} · {item.bairro ?? "Bairro não informado"}</p>
        <p className="mt-1 text-2xl font-semibold tabular">
          {moeda(item.preco)}<span className="text-base font-normal text-muted">/mês</span>
        </p>
        {item.preco_normal && (
          <p className="text-sm text-muted">
            No preço normal do bairro seria <span className="font-medium text-text">~{moeda(item.preco_normal)}</span>
          </p>
        )}
        <div className="mt-3 flex gap-4 text-sm text-muted">
          {item.area_total_m2 != null && <span className="flex items-center gap-1"><Ruler size={15} /> {num(item.area_total_m2)} m²</span>}
          {item.quartos != null && item.quartos > 0 && (
            <span className="flex items-center gap-1"><BedDouble size={15} /> {item.quartos} {item.quartos === 1 ? "quarto" : "quartos"}</span>
          )}
        </div>
      </div>
    </div>
  );
}

export default async function AluguelNaCidade({ params }: Params) {
  const { cidade } = await params;
  const v = await carregar(cidade);
  const nome = nomeCidade(cidade, v);
  const escondidas = v ? Math.max(0, v.oportunidades_fortes - v.amostra.length) : 0;

  return (
    <div className="bg-bg">
      <header className="absolute inset-x-0 top-0 z-20">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-5">
          <Link href="/" className="flex items-center gap-2.5 text-white">
            <Image src="/logo_radar.png" alt="" width={32} height={32} className="rounded-lg" />
            <span className="font-semibold tracking-tight">Radar Imobiliário</span>
          </Link>
          <Link href="/entrar" className="rounded-xl border border-white/25 px-4 py-2 text-sm font-medium text-white hover:bg-white/10">
            Entrar
          </Link>
        </div>
      </header>

      <section className="relative overflow-hidden bg-[#06281d] px-5 pt-28 pb-16 text-white sm:pt-36 sm:pb-20">
        <div className="absolute -top-40 -right-40 size-[30rem] rounded-full bg-emerald-500/20 blur-3xl" />
        <div className="relative mx-auto max-w-2xl text-center">
          <p className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-white/85">
            <span className="size-1.5 rounded-full bg-[#F78524]" /> {nome} · atualizado hoje
          </p>
          <h1 className="mt-5 text-3xl leading-tight font-semibold tracking-tight sm:text-5xl">
            Aluguel em {nome}: <span className="text-[#F78524]">compare antes de fechar.</span>
          </h1>
          {v && v.oportunidades_fortes > 0 ? (
            <p className="mx-auto mt-5 max-w-xl text-lg text-white/80">
              Hoje o Radar encontrou <strong className="text-white">{v.oportunidades_fortes} aluguéis bem abaixo do preço normal do bairro</strong>,
              entre {v.total} anúncios em {v.bairros} bairros de {nome}.
            </p>
          ) : (
            <p className="mx-auto mt-5 max-w-xl text-lg text-white/80">
              O Radar compara cada aluguel de {nome} com o preço normal do bairro e mostra quais estão abaixo.
            </p>
          )}
          <LinkCadastro href={CADASTRO} cidade={nome} className="mx-auto mt-8 flex h-12 w-fit items-center gap-2 rounded-xl bg-[#F78524] px-6 font-medium text-white shadow-lg shadow-[#F78524]/25 hover:bg-[#e2721a]">
            Ver todos grátis <ArrowRight size={18} />
          </LinkCadastro>
          <p className="mt-3 text-sm text-white/55">7 dias grátis · sem cartão · cadastro em 30 segundos</p>
        </div>
      </section>

      {v && v.amostra.length > 0 && (
        <section className="mx-auto max-w-5xl px-5 py-14">
          <h2 className="text-2xl font-semibold tracking-tight">Alguns exemplos de hoje</h2>
          <p className="mt-1 text-muted">Imóveis reais anunciados em {nome}, comparados com o preço normal do bairro.</p>
          <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {v.amostra.map((item, i) => <Cartao key={i} item={item} />)}
          </div>

          {escondidas > 0 && (
            <LinkCadastro href={CADASTRO} cidade={nome} className="mt-5 flex flex-col items-center gap-3 rounded-3xl border border-dashed bg-surface-2 p-8 text-center hover:border-brand-strong sm:flex-row sm:text-left">
              <span className="grid size-12 shrink-0 place-items-center rounded-2xl bg-brand-soft text-brand-strong dark:text-brand"><Lock size={22} /></span>
              <span className="flex-1">
                <span className="block text-lg font-semibold">Mais {escondidas} oportunidades em {nome}</span>
                <span className="block text-muted">Cadastre-se grátis para ver todas, com o link de cada anúncio e o mapa.</span>
              </span>
              <span className="flex items-center gap-1 font-medium text-brand-strong dark:text-brand">Ver todas <ArrowRight size={16} /></span>
            </LinkCadastro>
          )}
        </section>
      )}

      <section className="border-y bg-surface px-5 py-14">
        <div className="mx-auto max-w-5xl">
          <h2 className="text-2xl font-semibold tracking-tight">Como o Radar sabe que está barato?</h2>
          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            {PASSOS.map(({ Icone, texto }) => (
              <div key={texto} className="flex gap-3 rounded-2xl bg-surface-2 p-5">
                <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-brand-soft text-brand-strong dark:text-brand"><Icone size={18} /></span>
                <p className="text-sm">{texto}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="px-5 py-14 text-center">
        <h2 className="mx-auto max-w-xl text-2xl font-semibold tracking-tight">Antes de assinar o contrato, veja se o aluguel está no preço certo.</h2>
        <LinkCadastro href={CADASTRO} cidade={nome} className="mx-auto mt-6 flex h-12 w-fit items-center gap-2 rounded-xl bg-[#F78524] px-6 font-medium text-white hover:bg-[#e2721a]">
          Testar 7 dias grátis <ArrowRight size={18} />
        </LinkCadastro>
        <p className="mt-3 text-sm text-muted">Sem cartão. Cancele quando quiser.</p>
      </section>

      <RodapeVendas />
    </div>
  );
}
