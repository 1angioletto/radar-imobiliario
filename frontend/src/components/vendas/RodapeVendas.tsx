import Link from "next/link";
import { CONTATO_URL, EMPRESA } from "@/lib/empresa";

export default function RodapeVendas() {
  return (
    <footer className="border-t px-5 py-10 text-xs text-muted">
      <div className="mx-auto flex max-w-6xl flex-col items-center gap-4 text-center">
        <nav className="flex flex-wrap justify-center gap-x-6 gap-y-2 text-sm">
          <Link href="/termos" className="hover:text-text">Termos de uso</Link>
          <Link href="/privacidade" className="hover:text-text">Política de privacidade</Link>
          <a href={CONTATO_URL} className="hover:text-text">Contato: {EMPRESA.email}</a>
        </nav>
        <p>
          © {new Date().getFullYear()} {EMPRESA.marca}{EMPRESA.razaoSocial && ` · ${EMPRESA.razaoSocial}`} · CNPJ {EMPRESA.cnpj}
        </p>
        <p>Dados compilados de anúncios públicos, com link para o anúncio original.</p>
      </div>
    </footer>
  );
}
