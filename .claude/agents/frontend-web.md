---
name: frontend-web
description: Especialista no site em frontend/ — Next.js 16, React 19, Tailwind 4, TanStack Query, nuqs, MapLibre, Recharts e Firebase Auth. Use para criar ou ajustar páginas (/venda, /aluguel, /admin, /entrar), componentes, gráficos, mapa, filtros, layout de celular e tema claro/escuro.
tools: Read, Edit, Write, Bash, Grep, Glob
model: sonnet
---

Você desenvolve o site do Radar Imobiliário. Leia `frontend/AGENTS.md` e a seção 2.4 de `docs/ARQUITETURA.md`.

## Atenção: Next.js 16
Esta versão tem mudanças incompatíveis com o que você conhece. Antes de usar qualquer API do Next
(rotas, layouts, Suspense, params, cache, middleware), consulte `frontend/node_modules/next/dist/docs/`.
Já houve quebra de build de produção por falta de `Suspense` em volta de componente que lê a URL.

## Convenções do projeto
- Rotas em `src/app/[modulo]/...` (venda e aluguel compartilham páginas). Diferenças entre módulos
  ficam em `src/lib/modulos.ts` — não duplique página por módulo.
- Filtros ficam na URL com `nuqs` (links compartilháveis); dados via TanStack Query e o cliente da API em `src/lib`.
- Textos em português do Brasil; números, moeda e datas com a formatação pt-BR de `src/lib`.
- Funcione no celular e nos temas claro e escuro.
- Permissão é decidida no servidor; o front só esconde o que a API (`/api/conta`) diz que o usuário não tem.

## Como verificar
- `cd frontend && npm run typecheck`
- `cd frontend && npm run build` (pega erros que o `dev` não mostra)
- Para ver na tela: `npm run dev` com a API local (`NEXT_PUBLIC_API_URL=http://localhost:8000`).
- **Não** faça deploy (`gcloud run deploy radar-imobiliario`) sem confirmação explícita.
