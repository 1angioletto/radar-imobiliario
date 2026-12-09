// Medição de anúncios (Meta Pixel) e de visitas (Google Analytics 4).
// Só carrega depois que o visitante aceita no aviso de cookies (LGPD) e só se
// o ID estiver configurado no build (NEXT_PUBLIC_META_PIXEL_ID / NEXT_PUBLIC_GA_ID).
// Qualquer falha aqui é ignorada: medição nunca pode atrapalhar o site.

import { lerFbclid } from "@/lib/origem";

const PIXEL = process.env.NEXT_PUBLIC_META_PIXEL_ID?.trim() ?? "";
const GA = process.env.NEXT_PUBLIC_GA_ID?.trim() ?? "";
const CHAVE = "radar.consentimento";

export type Consentimento = "aceito" | "recusado";

type Fbq = ((...args: unknown[]) => void) & { callMethod?: (...a: unknown[]) => void; queue: unknown[]; loaded: boolean; version: string; push: unknown };
type Janela = Window & { fbq?: Fbq; _fbq?: Fbq; dataLayer?: unknown[]; gtag?: (...args: unknown[]) => void };

export const rastreioConfigurado = Boolean(PIXEL || GA);

let carregado = false;

export function lerConsentimento(): Consentimento | null {
  try {
    const v = localStorage.getItem(CHAVE);
    return v === "aceito" || v === "recusado" ? v : null;
  } catch {
    return null;
  }
}

export function salvarConsentimento(v: Consentimento): void {
  try {
    localStorage.setItem(CHAVE, v);
  } catch {
    // sem localStorage: vale só para esta visita
  }
}

function script(src: string) {
  const s = document.createElement("script");
  s.async = true;
  s.src = src;
  document.head.appendChild(s);
}

/** Carrega o Pixel e o GA4, uma vez, se houver consentimento. */
export function carregarRastreio(): boolean {
  if (carregado) return true;
  if (!rastreioConfigurado || lerConsentimento() !== "aceito") return false;
  try {
    const w = window as Janela;
    if (PIXEL && !w.fbq) {
      // mesmo stub do snippet oficial: enfileira as chamadas até o fbevents.js chegar
      const fbq = function (...args: unknown[]) {
        if (fbq.callMethod) fbq.callMethod(...args);
        else fbq.queue.push(args);
      } as Fbq;
      fbq.push = fbq;
      fbq.loaded = true;
      fbq.version = "2.0";
      fbq.queue = [];
      w.fbq = fbq;
      w._fbq = fbq;
      script("https://connect.facebook.net/en_US/fbevents.js");
      fbq("init", PIXEL);
    }
    if (GA && !w.gtag) {
      w.dataLayer = w.dataLayer ?? [];
      w.gtag = function () {
        // o gtag.js exige o objeto arguments, não um array
        // eslint-disable-next-line prefer-rest-params
        w.dataLayer!.push(arguments);
      };
      script(`https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(GA)}`);
      w.gtag("js", new Date());
      w.gtag("config", GA, { send_page_view: false }); // a troca de página é enviada por paginaVista
    }
    carregado = true;
  } catch {
    carregado = false;
  }
  return carregado;
}

/** Visita de página (o site troca de página sem recarregar). */
export function paginaVista(): void {
  if (!carregado) return;
  try {
    const w = window as Janela;
    w.fbq?.("track", "PageView");
    w.gtag?.("event", "page_view", { page_location: window.location.href, page_title: document.title });
  } catch {
    // ignora
  }
}

/** Toque em "Ver todos grátis" na página de campanha: sinal de intenção (evento Lead). Uma vez por visita. */
export function leadCampanha(cidade: string): void {
  if (!carregarRastreio()) return;
  try {
    const chave = `radar.lead.${cidade}`;
    if (sessionStorage.getItem(chave)) return;
    sessionStorage.setItem(chave, "1");
    const w = window as Janela;
    const id = `lead-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
    w.fbq?.("track", "Lead", { content_name: "ver-todos", content_category: cidade }, { eventID: id });
    w.gtag?.("event", "generate_lead", { cidade });
  } catch {
    // ignora
  }
}

function cookie(nome: string): string | undefined {
  const par = document.cookie.split("; ").find((c) => c.startsWith(`${nome}=`));
  return par ? decodeURIComponent(par.slice(nome.length + 1)) : undefined;
}

export interface Rastreio {
  consentimento: Consentimento | null;
  fbp?: string;
  fbc?: string;
  url?: string;
}

/** Dados que o servidor usa na API de Conversões. Sem consentimento, só diz que não houve. */
export function dadosRastreio(): Rastreio {
  const consentimento = lerConsentimento();
  if (consentimento !== "aceito") return { consentimento };
  try {
    const clique = lerFbclid();
    return {
      consentimento,
      fbp: cookie("_fbp"),
      fbc: cookie("_fbc") ?? (clique ? `fb.1.${clique.t}.${clique.v}` : undefined),
      url: window.location.href.slice(0, 500),
    };
  } catch {
    return { consentimento };
  }
}

/** Conta criada. Uma vez por conta; o eventID permite casar com a API de Conversões depois. */
export function cadastroConcluido(uid: string, segmento: string, metodo: "email" | "google" = "email"): void {
  if (!carregarRastreio()) return;
  try {
    const chave = `radar.cadastro.${uid}`;
    if (localStorage.getItem(chave)) return;
    localStorage.setItem(chave, "1");
    const w = window as Janela;
    w.fbq?.("track", "CompleteRegistration", { content_name: segmento, status: true }, { eventID: `cadastro-${uid}` });
    w.gtag?.("event", "sign_up", { method: metodo, segmento });
  } catch {
    // ignora
  }
}
