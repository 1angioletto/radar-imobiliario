"use client";

import { FirebaseError } from "firebase/app";
import {
  createUserWithEmailAndPassword,
  getAdditionalUserInfo,
  GoogleAuthProvider,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signInWithPopup,
} from "firebase/auth";
import { ArrowRight, Check, Flame, KeyRound, Loader2, MapPinned, PiggyBank } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import SeletorSegmento from "@/components/conta/SeletorSegmento";
import LoginGoogle from "@/components/entrar/LoginGoogle";
import RedeImoveis from "@/components/entrar/RedeImoveis";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { useSessao } from "@/lib/auth";
import { auth } from "@/lib/firebase";
import { lerOrigem } from "@/lib/origem";
import { cadastroConcluido } from "@/lib/rastreio";
import { ehSegmento, inicioPorModulos, type Segmento } from "@/lib/segmentos";

type Modo = "entrar" | "criar" | "recuperar";

const ERROS: Record<string, string> = {
  "auth/invalid-credential": "E-mail ou senha incorretos.",
  "auth/wrong-password": "E-mail ou senha incorretos.",
  "auth/user-not-found": "E-mail ou senha incorretos.",
  "auth/invalid-email": "Esse e-mail não parece válido.",
  "auth/email-already-in-use": "Já existe uma conta com esse e-mail. Entre com sua senha.",
  "auth/weak-password": "Use uma senha com pelo menos 8 caracteres.",
  "auth/too-many-requests": "Muitas tentativas. Espere alguns minutos e tente de novo.",
  "auth/network-request-failed": "Sem conexão. Verifique sua internet.",
  "auth/popup-blocked": "O navegador bloqueou a janela do Google. Permita pop-ups para este site e tente de novo.",
  "auth/operation-not-allowed": "O login com Google está indisponível no momento. Use e-mail e senha.",
  "auth/account-exists-with-different-credential": "Esse e-mail já tem conta com senha. Entre com e-mail e senha.",
  "auth/unauthorized-domain": "O login com Google está indisponível neste endereço. Use e-mail e senha.",
};

// fechar a janela do Google não é erro
const CANCELADO = new Set(["auth/popup-closed-by-user", "auth/cancelled-popup-request", "auth/user-cancelled"]);

const BENEFICIOS = [
  { Icone: Flame, texto: "Imóveis abaixo do preço/m² da própria região" },
  { Icone: MapPinned, texto: "Termômetro de bairros: onde vende e aluga mais rápido" },
  { Icone: PiggyBank, texto: "Rentabilidade estimada de cada imóvel à venda" },
];

function Formulario() {
  const router = useRouter();
  const params = useSearchParams();
  const voltar = params.get("voltar");
  // links de campanha: /entrar?perfil=pessoa abre direto no cadastro com o perfil marcado
  const perfil = params.get("perfil");
  const { usuario } = useSessao();
  const qc = useQueryClient();
  const [modo, setModo] = useState<Modo>(ehSegmento(perfil) ? "criar" : "entrar");
  const [segmento, setSegmento] = useState<Segmento | null>(ehSegmento(perfil) ? perfil : null);
  const criando = useRef(false); // segura o redirecionamento até gravar o perfil
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [confirmar, setConfirmar] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [comGoogle, setComGoogle] = useState(false);

  // destino: a página pedida ou o 1º módulo do plano (público final começa no Aluguel)
  const seguir = useCallback(async () => {
    if (voltar?.startsWith("/") && !voltar.startsWith("//")) return router.replace(voltar);
    try {
      const conta = await qc.fetchQuery({ queryKey: ["conta", auth.currentUser?.uid], queryFn: api.conta });
      router.replace(inicioPorModulos(conta.modulos));
    } catch {
      router.replace("/venda");
    }
  }, [voltar, router, qc]);

  // já logado (ou acabou de entrar): segue para onde ia
  useEffect(() => {
    if (usuario && !criando.current) seguir();
  }, [usuario, seguir]);

  const trocar = (m: Modo) => {
    setModo(m);
    setErro(null);
    setAviso(null);
  };

  const enviar = async (e: React.FormEvent) => {
    e.preventDefault();
    setErro(null);
    setAviso(null);
    if (!email.trim()) return setErro("Informe seu e-mail.");
    if (modo !== "recuperar" && senha.length < (modo === "criar" ? 8 : 1))
      return setErro(modo === "criar" ? "Use uma senha com pelo menos 8 caracteres." : "Informe sua senha.");
    if (modo === "criar" && senha !== confirmar) return setErro("As senhas não conferem.");
    if (modo === "criar" && !segmento) return setErro("Conte pra gente quem você é.");

    setEnviando(true);
    try {
      if (modo === "entrar") await signInWithEmailAndPassword(auth, email.trim(), senha);
      else if (modo === "criar" && segmento) {
        criando.current = true;
        const { user } = await createUserWithEmailAndPassword(auth, email.trim(), senha);
        try {
          qc.setQueryData(["conta", user.uid], await api.definirSegmento(segmento, lerOrigem()));
        } catch {
          // sem problema: o app pergunta o perfil de novo no 1º acesso
        }
        cadastroConcluido(user.uid, segmento); // Meta Pixel / GA4, se aceitou os cookies
        criando.current = false;
        await seguir();
      } else {
        await sendPasswordResetEmail(auth, email.trim());
        setAviso("Se existir uma conta com esse e-mail, você vai receber um link para criar uma nova senha.");
      }
    } catch (err) {
      criando.current = false;
      const codigo = err instanceof FirebaseError ? err.code : "";
      setErro(ERROS[codigo] ?? "Não foi possível continuar. Tente de novo.");
    } finally {
      setEnviando(false);
    }
  };

  const entrarComGoogle = async () => {
    setErro(null);
    setAviso(null);
    if (modo === "criar" && !segmento) return setErro("Conte pra gente quem você é.");
    setComGoogle(true);
    criando.current = true;
    try {
      const provedor = new GoogleAuthProvider();
      provedor.setCustomParameters({ prompt: "select_account" });
      const resultado = await signInWithPopup(auth, provedor);
      const { user } = resultado;
      // conta nova com o perfil já escolhido: grava como no cadastro por e-mail.
      // Sem perfil (veio pela aba Entrar), o app pergunta no 1º acesso.
      if (getAdditionalUserInfo(resultado)?.isNewUser && segmento) {
        try {
          qc.setQueryData(["conta", user.uid], await api.definirSegmento(segmento, lerOrigem()));
        } catch {
          // sem problema: o app pergunta o perfil de novo no 1º acesso
        }
        cadastroConcluido(user.uid, segmento, "google");
      }
      criando.current = false;
      await seguir();
    } catch (err) {
      criando.current = false;
      const codigo = err instanceof FirebaseError ? err.code : "";
      if (CANCELADO.has(codigo)) return;
      console.warn("Login com Google falhou:", codigo || err);
      setErro(ERROS[codigo] ?? "Não foi possível entrar com o Google. Tente de novo.");
    } finally {
      setComGoogle(false);
    }
  };

  const titulo = { entrar: "Entrar", criar: "Criar conta", recuperar: "Recuperar senha" }[modo];

  return (
    <div className="w-full max-w-sm">
      <div className="mb-8 flex items-center gap-2.5 lg:hidden">
        <Image src="/logo_radar.png" alt="" width={36} height={36} className="rounded-lg" />
        <span className="text-lg font-semibold tracking-tight">Radar Imobiliário</span>
      </div>

      <h1 className="text-2xl font-semibold tracking-tight">{titulo}</h1>
      <p className="mt-1 text-sm text-muted">
        {modo === "criar"
          ? "7 dias grátis, sem cartão."
          : modo === "recuperar"
            ? "Enviamos um link para você criar uma nova senha."
            : "Acesse as oportunidades da sua região."}
      </p>

      {modo !== "recuperar" && (
        <div className="mt-6 grid grid-cols-2 rounded-xl border bg-surface-2 p-1 text-sm">
          {(["entrar", "criar"] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => trocar(m)}
              className={cn("h-9 rounded-lg transition-colors", modo === m ? "bg-surface font-medium shadow-sm" : "text-muted hover:text-text")}
            >
              {m === "entrar" ? "Entrar" : "Criar conta"}
            </button>
          ))}
        </div>
      )}

      {modo === "criar" && (
        <div className="mt-6">
          <span className="text-sm font-medium">Quem é você?</span>
          <div className="mt-1.5">
            <SeletorSegmento valor={segmento} onChange={setSegmento} />
          </div>
        </div>
      )}

      {modo !== "recuperar" && (
        <LoginGoogle
          rotulo={modo === "criar" ? "Criar conta com Google" : "Entrar com Google"}
          carregando={comGoogle}
          desativado={comGoogle || enviando}
          onClick={entrarComGoogle}
        />
      )}

      <form onSubmit={enviar} className={cn("space-y-4", modo === "recuperar" && "mt-6")} noValidate>
        <label className="block">
          <span className="text-sm font-medium">E-mail</span>
          <input
            type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)}
            placeholder="voce@email.com"
            className="mt-1.5 h-11 w-full rounded-xl border bg-surface px-3.5 text-sm outline-none placeholder:text-muted focus:border-brand/60"
          />
        </label>
        {modo !== "recuperar" && (
          <label className="block">
            <span className="flex items-center justify-between text-sm font-medium">
              Senha
              {modo === "entrar" && (
                <button type="button" onClick={() => trocar("recuperar")} className="text-xs font-normal text-brand-strong hover:underline dark:text-brand">
                  Esqueci minha senha
                </button>
              )}
            </span>
            <input
              type="password" autoComplete={modo === "criar" ? "new-password" : "current-password"}
              value={senha} onChange={(e) => setSenha(e.target.value)}
              placeholder={modo === "criar" ? "Mínimo de 8 caracteres" : "Sua senha"}
              className="mt-1.5 h-11 w-full rounded-xl border bg-surface px-3.5 text-sm outline-none placeholder:text-muted focus:border-brand/60"
            />
          </label>
        )}
        {modo === "criar" && (
          <label className="block">
            <span className="text-sm font-medium">Confirme a senha</span>
            <input
              type="password" autoComplete="new-password" value={confirmar} onChange={(e) => setConfirmar(e.target.value)}
              className="mt-1.5 h-11 w-full rounded-xl border bg-surface px-3.5 text-sm outline-none focus:border-brand/60"
            />
          </label>
        )}

        {erro && <p className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger" role="alert">{erro}</p>}
        {aviso && <p className="flex gap-2 rounded-lg bg-brand-soft px-3 py-2 text-sm text-brand-strong dark:text-brand"><Check size={16} className="mt-0.5 shrink-0" />{aviso}</p>}

        <button
          type="submit" disabled={enviando || comGoogle}
          className="flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-brand-strong text-sm font-medium text-white transition-colors hover:bg-brand disabled:opacity-60"
        >
          {enviando ? <Loader2 size={16} className="animate-spin" /> : modo === "recuperar" ? <KeyRound size={16} /> : <ArrowRight size={16} />}
          {modo === "entrar" ? "Entrar" : modo === "criar" ? "Começar teste grátis" : "Enviar link"}
        </button>
      </form>

      {modo === "recuperar" && (
        <button onClick={() => trocar("entrar")} className="mt-4 text-sm text-muted hover:text-text">← Voltar para entrar</button>
      )}

      <p className="mt-8 text-xs leading-relaxed text-muted">
        {modo === "criar" ? "Ao criar a conta" : "Ao continuar"} você concorda com os{" "}
        <Link href="/termos" target="_blank" className="underline hover:text-text">Termos de uso</Link> e a{" "}
        <Link href="/privacidade" target="_blank" className="underline hover:text-text">Política de privacidade</Link>.
        Dados de imóveis compilados de anúncios públicos, com link para o anúncio original.
      </p>
    </div>
  );
}

export default function Entrar() {
  return (
    <div className="grid min-h-dvh lg:grid-cols-[1.05fr_1fr]">
      <aside className="relative hidden overflow-hidden bg-[#06281d] p-12 text-white lg:flex lg:flex-col">
        <div className="absolute -top-32 -right-32 size-[28rem] rounded-full bg-emerald-500/20 blur-3xl" />
        <div className="absolute -bottom-40 -left-20 size-[30rem] rounded-full bg-amber-400/10 blur-3xl" />
        <RedeImoveis />
        {/* sombra atrás do texto: a rede continua visível, o texto fica nítido */}
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-3/5 bg-gradient-to-t from-[#06281d] via-[#06281d]/80 to-transparent" />
        <div className="relative flex items-center gap-3">
          <Image src="/logo_radar.png" alt="" width={40} height={40} className="rounded-xl" />
          <span className="text-lg font-semibold tracking-tight">Radar Imobiliário</span>
        </div>
        <div className="relative mt-auto max-w-md">
          <h2 className="text-4xl leading-tight font-semibold tracking-tight">
            Encontre o imóvel certo <span className="text-emerald-300">antes do mercado.</span>
          </h2>
          <ul className="mt-8 space-y-4">
            {BENEFICIOS.map(({ Icone, texto }) => (
              <li key={texto} className="flex items-center gap-3 text-[15px] text-white/85">
                <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-white/10"><Icone size={18} /></span>
                {texto}
              </li>
            ))}
          </ul>
        </div>
        <p className="relative mt-12 text-xs text-white/50">Dados atualizados todos os dias.</p>
      </aside>
      <main className="flex items-center justify-center px-6 py-12">
        <Suspense>
          <Formulario />
        </Suspense>
      </main>
    </div>
  );
}
