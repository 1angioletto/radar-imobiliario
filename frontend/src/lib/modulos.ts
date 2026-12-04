import { Home, KeyRound, type LucideIcon } from "lucide-react";
import { moeda, moedaAbrev } from "@/lib/format";
import type { Modulo, Ordenacao } from "@/types";

/**
 * Configuração de cada módulo do produto. Páginas e componentes são os mesmos;
 * o que muda (rótulos, formato de preço, KPIs, ordenações) vem daqui.
 * Novo módulo = nova entrada aqui + dados com a finalidade correspondente.
 */
export interface ConfigModulo {
  id: Modulo;
  rotulo: string;
  Icone: LucideIcon;
  descricao: string;
  sufixoPreco: string;
  precoCurto: (v: number | null | undefined) => string;
  precoCompleto: (v: number | null | undefined) => string;
  rotuloM2: string;
  ordens: { valor: Ordenacao; rotulo: string }[];
  mostraRentabilidade: boolean;
}

export const MODULOS: Record<Modulo, ConfigModulo> = {
  venda: {
    id: "venda",
    rotulo: "Venda",
    Icone: Home,
    descricao: "Imóveis à venda comparados com o preço/m² mediano da própria região.",
    sufixoPreco: "",
    precoCurto: moedaAbrev,
    precoCompleto: moeda,
    rotuloM2: "/m²",
    ordens: [
      { valor: "score", rotulo: "Maior score" },
      { valor: "desconto", rotulo: "Maior desconto" },
      { valor: "rentabilidade", rotulo: "Maior rentabilidade" },
      { valor: "preco_asc", rotulo: "Menor preço" },
      { valor: "preco_desc", rotulo: "Maior preço" },
    ],
    mostraRentabilidade: true,
  },
  aluguel: {
    id: "aluguel",
    rotulo: "Aluguel",
    Icone: KeyRound,
    descricao: "Aluguéis comparados com o valor/m² mensal mediano da própria região.",
    sufixoPreco: "/mês",
    precoCurto: (v) => (v == null ? "—" : `${moeda(v)}/mês`),
    precoCompleto: (v) => (v == null ? "—" : `${moeda(v)}/mês`),
    rotuloM2: "/m² mês",
    ordens: [
      { valor: "score", rotulo: "Maior score" },
      { valor: "desconto", rotulo: "Maior desconto" },
      { valor: "preco_asc", rotulo: "Menor aluguel" },
      { valor: "preco_desc", rotulo: "Maior aluguel" },
    ],
    mostraRentabilidade: false,
  },
};

export const LISTA_MODULOS = Object.values(MODULOS);

/**
 * Módulos liberados para o usuário. Hoje: todos (ainda sem login).
 * Com autenticação, isso passa a vir da assinatura (e o backend também
 * filtra pelo plano — esconder no frontend não protege dado).
 */
export const MODULOS_LIBERADOS: Modulo[] = ["venda", "aluguel"];
