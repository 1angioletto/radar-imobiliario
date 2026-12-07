import {
  ArrowRight, BellRing, Building2, ChartNoAxesColumnIncreasing, Flame, Handshake, MapPinned, PiggyBank, Search, ShieldCheck,
} from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import CabecalhoVendas from "@/components/vendas/CabecalhoVendas";
import SimuladorPreco from "@/components/vendas/SimuladorPreco";

export const metadata: Metadata = {
  title: "Radar Imobiliário · Não pague mais do que o bairro vale",
  description:
    "O Radar compara cada imóvel com o preço normal do bairro e mostra onde está a oportunidade. Aluguel e venda, atualizado todos os dias. 7 dias grátis.",
};

const PASSOS = [
  { Icone: Search, titulo: "Coletamos os anúncios", texto: "Todo dia lemos os anúncios públicos das cidades atendidas e guardamos o histórico de preços." },
  { Icone: ChartNoAxesColumnIncreasing, titulo: "Comparamos com o bairro", texto: "Cada imóvel é comparado com o preço por m² normal do próprio bairro, separando aluguel e venda." },
  { Icone: Flame, titulo: "Você vê a oportunidade", texto: "Os que estão abaixo do normal sobem para o topo, com link direto para o anúncio original." },
];

const PARA_QUEM_ALUGA = [
  { Icone: PiggyBank, titulo: "Não pague acima do bairro", texto: "Veja na hora se o aluguel está caro, justo ou abaixo do normal da região." },
  { Icone: MapPinned, titulo: "Bairros com muita procura", texto: "O termômetro mostra onde os imóveis saem rápido, para você decidir antes dos outros." },
  { Icone: BellRing, titulo: "Imóveis novos todo dia", texto: "Anúncios novos e quedas de preço aparecem assim que entram no ar." },
];

const PARA_PROFISSIONAIS = [
  { Icone: Flame, texto: "Imóveis à venda abaixo do preço por m² da região, com score de oportunidade" },
  { Icone: PiggyBank, texto: "Rentabilidade estimada de aluguel de cada imóvel à venda" },
  { Icone: MapPinned, texto: "Termômetro de liquidez por bairro: onde vende e aluga mais rápido" },
  { Icone: Building2, texto: "Duplicados detectados: o mesmo imóvel anunciado por várias imobiliárias" },
];

const PERGUNTAS = [
  { p: "Preciso de cartão para testar?", r: "Não. O teste de 7 dias é grátis e não pede cartão. Você só paga se escolher um plano." },
  { p: "Como o preço é calculado?", r: "Cada módulo (Aluguel ou Venda) tem um valor por cidade. Levando os dois, você ganha desconto no pacote. Para imobiliárias, cada usuário além dos incluídos soma um valor por mês." },
  { p: "Como eu pago?", r: "Por Pix, boleto ou cartão de crédito, na página segura do Asaas, nosso parceiro de pagamentos. Pode ser assinatura mensal ou um período avulso." },
  { p: "Posso cancelar quando quiser?", r: "Sim. A assinatura é cancelada em um clique na página do seu plano e o acesso continua até o fim do período já pago." },
  { p: "De onde vêm os dados?", r: "De anúncios públicos de portais imobiliários, atualizados todos os dias. Cada imóvel tem o link para o anúncio original." },
  { p: "O Radar garante que é um bom negócio?", r: "Não. O Radar mostra dados e comparações para você decidir melhor; visite o imóvel e confira a documentação antes de fechar." },
];

export default function PaginaVendas() {
  return (
    <div className="bg-bg">
      <CabecalhoVendas />

      {/* Público final: aluguel */}
      <section className="relative overflow-hidden bg-[#06281d] px-5 pt-36 pb-24 text-white">
        <div className="absolute -top-40 -right-40 size-[34rem] rounded-full bg-emerald-500/20 blur-3xl" />
        <div className="absolute -bottom-48 -left-24 size-[30rem] rounded-full bg-[#F78524]/15 blur-3xl" />
        <div className="relative mx-auto max-w-3xl text-center">
          <p className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-white/85">
            <span className="size-1.5 rounded-full bg-[#F78524]" /> Dados atualizados todos os dias
          </p>
          <h1 className="mt-6 text-4xl leading-[1.1] font-semibold tracking-tight sm:text-6xl">
            Não pague mais do que <span className="text-[#F78524]">o bairro vale.</span>
          </h1>
          <p className="mx-auto mt-6 max-w-xl text-lg text-white/75">
            O Radar compara cada aluguel com o preço normal do bairro e mostra onde estão os imóveis abaixo do preço — antes de todo mundo.
          </p>
          <div className="mt-10 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link href="/entrar?perfil=pessoa" className="flex h-12 items-center gap-2 rounded-xl bg-[#F78524] px-6 font-medium text-white shadow-lg shadow-[#F78524]/25 hover:bg-[#e2721a]">
              Testar 7 dias grátis <ArrowRight size={18} />
            </Link>
            <a href="#profissionais" className="flex h-12 items-center rounded-xl border border-white/25 px-6 font-medium text-white hover:bg-white/10">
              Sou imobiliária ou corretor
            </a>
          </div>
          <p className="mt-4 text-sm text-white/55">Sem cartão. Cancele quando quiser.</p>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 py-20">
        <div className="grid gap-4 sm:grid-cols-3">
          {PARA_QUEM_ALUGA.map(({ Icone, titulo, texto }) => (
            <div key={titulo} className="rounded-3xl border bg-surface p-6 shadow-card">
              <span className="grid size-11 place-items-center rounded-2xl bg-brand-soft text-brand-strong dark:text-brand"><Icone size={20} /></span>
              <h3 className="mt-4 font-semibold">{titulo}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-muted">{texto}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="como-funciona" className="scroll-mt-8 border-y bg-surface px-5 py-20">
        <div className="mx-auto max-w-6xl">
          <h2 className="text-center text-3xl font-semibold tracking-tight">Como funciona</h2>
          <ol className="mt-12 grid gap-8 sm:grid-cols-3">
            {PASSOS.map(({ Icone, titulo, texto }, i) => (
              <li key={titulo} className="text-center">
                <span className="mx-auto grid size-14 place-items-center rounded-2xl bg-[#06281d] text-white"><Icone size={22} /></span>
                <p className="mt-4 text-xs font-semibold tracking-wider text-[#c25e0c] uppercase dark:text-[#F78524]">Passo {i + 1}</p>
                <h3 className="mt-1 font-semibold">{titulo}</h3>
                <p className="mx-auto mt-1.5 max-w-xs text-sm leading-relaxed text-muted">{texto}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Profissionais: venda */}
      <section id="profissionais" className="scroll-mt-8 px-5 py-20">
        <div className="mx-auto grid max-w-6xl items-center gap-12 lg:grid-cols-2">
          <div>
            <p className="text-sm font-semibold text-[#c25e0c] dark:text-[#F78524]">Para imobiliárias, corretores e investidores</p>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight">Ache o negócio antes do mercado.</h2>
            <p className="mt-4 text-muted">
              Os imóveis à venda mais baratos que a própria região, com score de oportunidade, rentabilidade e a liquidez de cada bairro — num painel só.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/entrar?perfil=imobiliaria" className="flex h-11 items-center gap-2 rounded-xl bg-brand-strong px-5 text-sm font-medium text-white hover:bg-brand">
                <Building2 size={16} /> Sou imobiliária
              </Link>
              <Link href="/entrar?perfil=corretor" className="flex h-11 items-center gap-2 rounded-xl border bg-surface px-5 text-sm font-medium hover:bg-surface-2">
                <Handshake size={16} /> Sou corretor(a)
              </Link>
              <Link href="/entrar?perfil=investidor" className="flex h-11 items-center gap-2 rounded-xl border bg-surface px-5 text-sm font-medium hover:bg-surface-2">
                <ChartNoAxesColumnIncreasing size={16} /> Sou investidor(a)
              </Link>
            </div>
          </div>
          <ul className="grid gap-3">
            {PARA_PROFISSIONAIS.map(({ Icone, texto }) => (
              <li key={texto} className="flex items-center gap-4 rounded-2xl border bg-surface p-4 shadow-card">
                <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-[#06281d] text-white"><Icone size={18} /></span>
                <span className="text-sm">{texto}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section id="planos" className="scroll-mt-8 border-y bg-surface-2 px-5 py-20">
        <div className="mx-auto max-w-6xl">
          <h2 className="text-center text-3xl font-semibold tracking-tight">Monte seu plano</h2>
          <p className="mx-auto mt-3 max-w-lg text-center text-muted">Pague só pelas cidades que você quer. Imobiliárias escolhem quantos usuários precisam. Comece com 7 dias grátis.</p>
          <div className="mt-12"><SimuladorPreco /></div>
        </div>
      </section>

      <section className="mx-auto max-w-3xl px-5 py-20">
        <h2 className="text-center text-3xl font-semibold tracking-tight">Perguntas frequentes</h2>
        <div className="mt-10 divide-y rounded-3xl border bg-surface shadow-card">
          {PERGUNTAS.map(({ p, r }) => (
            <details key={p} className="group px-6 py-4">
              <summary className="cursor-pointer list-none font-medium marker:hidden">
                <span className="flex items-center justify-between gap-4">{p}<span className="text-muted transition-transform group-open:rotate-45">+</span></span>
              </summary>
              <p className="mt-2 text-sm leading-relaxed text-muted">{r}</p>
            </details>
          ))}
        </div>
      </section>

      <section className="px-5 pb-20">
        <div className="mx-auto flex max-w-6xl flex-col items-center gap-6 rounded-3xl bg-[#06281d] px-6 py-14 text-center text-white">
          <ShieldCheck size={28} className="text-[#F78524]" />
          <h2 className="max-w-xl text-3xl font-semibold tracking-tight">Encontramos as oportunidades. Você faz o melhor negócio.</h2>
          <Link href="/entrar?perfil=pessoa" className="flex h-12 items-center gap-2 rounded-xl bg-[#F78524] px-6 font-medium text-white hover:bg-[#e2721a]">
            Testar 7 dias grátis <ArrowRight size={18} />
          </Link>
        </div>
      </section>

      <footer className="border-t px-5 py-8 text-center text-xs text-muted">
        © {new Date().getFullYear()} Radar Imobiliário · Dados compilados de anúncios públicos, com link para o anúncio original.
      </footer>
    </div>
  );
}
