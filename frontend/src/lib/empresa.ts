/**
 * Dados da empresa: aparecem no rodapé, nos Termos de uso, na Política de privacidade e no contato.
 * Mudou o texto dos termos? Atualize TERMOS_VERSAO aqui e no backend (services/pagamentos.py).
 */
export const EMPRESA = {
  marca: "Radar Imobiliário",
  razaoSocial: "", // vazio: os textos usam só o CNPJ
  cnpj: "40.979.223/0001-67",
  cidadeUf: "Boituva/SP", // foro dos Termos de uso
  email: "guilherme.897@hotmail.com",
} as const;

/** Quem responde pelo serviço, para os textos legais: "Razão Social, CNPJ …" ou "a empresa de CNPJ …". */
export const RESPONSAVEL = EMPRESA.razaoSocial
  ? `${EMPRESA.razaoSocial}, CNPJ ${EMPRESA.cnpj}`
  : `a empresa inscrita no CNPJ ${EMPRESA.cnpj}`;

export const TERMOS_VERSAO = "2026-12-07";
export const TERMOS_DATA = "7 de dezembro de 2026";

export const CONTATO_URL = `mailto:${EMPRESA.email}`;
