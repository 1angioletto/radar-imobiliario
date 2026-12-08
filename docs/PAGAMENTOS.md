# Pagamentos — Asaas

O cliente **monta o plano**: módulos (Aluguel e/ou Venda) × cidades + usuários. Paga com **assinatura mensal**
ou **pagamento avulso**.
O cliente escolhe Pix, boleto ou cartão na página segura do Asaas; o plano é liberado sozinho
quando o Asaas confirma o pagamento (webhook).

```
/planos (site) ──checkout──▶ API ──cliente + cobrança/assinatura──▶ Asaas
                                ◀──── link da fatura (invoiceUrl) ────┘
cliente paga no Asaas ──▶ webhook /api/pagamentos/webhook ──▶ API confere o pagamento no Asaas
                                                              └─▶ estende a validade do plano (Firestore)
```

| Onde | O quê |
|---|---|
| `backend/app/services/pagamentos.py` | checkout, cancelamento, webhook, crédito idempotente |
| `backend/app/services/precos.py` | tabela de preços (`config/precos`) e cálculo — espelhado em `frontend/src/lib/precos.ts` |
| `backend/app/services/equipe.py` | equipe da imobiliária: convidar, listar, remover |
| `backend/app/routers/pagamentos.py` | `GET /api/precos` e `/api/precos/cidades` (públicos), `POST /api/pagamentos/checkout`, `POST /api/pagamentos/assinatura/cancelar`, `POST /api/pagamentos/webhook` |
| `backend/app/routers/equipe.py` | `GET/POST /api/equipe`, `DELETE /api/equipe/{email}` (só o titular) |
| `frontend/src/app/page.tsx` | página de vendas (raiz do site) |
| `frontend/src/app/planos/page.tsx` | "Meu plano": montar o plano, pagar, cancelar, gerenciar a equipe |
| `frontend/src/components/vendas/SimuladorPreco.tsx` | simulador de preço da página de vendas |
| Firestore | `pedidos/{id}`, `pagamentos_creditados/{payment_id}`, `contas/{uid}.assinatura` e `.asaas_cliente` |

**Preço (definido em `/admin` → Preços)**

```
preço/mês = Σ (valor do módulo por cidade) × nº de cidades
          − desconto do pacote (%; só quando leva Aluguel + Venda)
          + (usuários − usuários incluídos) × valor por usuário extra
```
- Módulo com valor **R$ 0** não é vendido (aparece "Em breve"). O avulso cobra o mesmo valor por `dias_avulso`.
- O preço é **sempre recalculado no servidor** no checkout; o site só mostra a simulação.
- O checkout exige o aceite dos **Termos de uso e da Política de privacidade**; o pedido guarda
  `termos_aceitos {versao, em}` (versão em `TERMOS_VERSAO`, no backend e em `frontend/src/lib/empresa.ts`).
- Público final segue a mesma regra (normalmente Aluguel × 1 cidade, 1 usuário).

**Equipe (imobiliárias)**
- Quem compra é o **titular**. Com mais de 1 usuário, ele convida a equipe em **Meu plano** pelo e-mail.
- Membro usa o plano do titular (módulos, cidades, validade); se o titular vence ou é desativado, a equipe perde o acesso junto.
- Vagas = usuários do plano − 1 (titular) − membros − convites pendentes. Membro não compra plano próprio
  nem convida; quem é removido fica sem plano.
- Quem já tem plano próprio ativo ou está em outra equipe não pode ser convidado.

**Regras de cobrança**
- Mensal: cada cobrança paga soma **31 dias**. Avulso: soma `dias_avulso`. Renovando a **mesma configuração**
  (módulos, cidades e usuários) antes de vencer, os dias são somados ao fim do período atual.
- Cada pagamento é creditado **uma única vez**, mesmo com webhook repetido ou `PAYMENT_CONFIRMED` + `PAYMENT_RECEIVED`.
- O webhook **não confia só no corpo**: busca o pagamento na API do Asaas e confere status e valor.
- Estorno/chargeback: o pedido fica `estornado` e aparece no log; **o acesso não é retirado sozinho** — revise no `/admin`.
- Cancelar a assinatura para as próximas cobranças; o acesso segue até o fim do período pago.

---

## Passo a passo (você faz uma vez)

### 1. Conta de testes (sandbox)
1. Crie uma conta em **https://sandbox.asaas.com** (é separada da conta real; dinheiro de mentira).
2. Em **Integrações → Chave de API**, gere a chave. Ela começa com `$aact_hmlg_`.
3. Gere um token aleatório para o webhook (no terminal: `openssl rand -hex 32`).

### 2. Guardar os segredos no Google Cloud (nunca no git)
A chave começa com `$`: use **aspas simples** para o terminal não interpretar.
```bash
printf '%s' '$aact_hmlg_SUA_CHAVE' | gcloud secrets create radar-asaas-api-key --data-file=- --project radar-imobiliario
```
```bash
printf '%s' 'SEU_TOKEN_DO_WEBHOOK' | gcloud secrets create radar-asaas-webhook-token --data-file=- --project radar-imobiliario
```
```bash
gcloud run services update radar-api --region us-central1 --project radar-imobiliario \
  --update-secrets RADAR_ASAAS_API_KEY=radar-asaas-api-key:latest,RADAR_ASAAS_WEBHOOK_TOKEN=radar-asaas-webhook-token:latest \
  --update-env-vars RADAR_ASAAS_URL=https://api-sandbox.asaas.com/v3
```

### 3. Cadastrar o webhook no Asaas
Em **Integrações → Webhooks → Adicionar**:
- **URL:** `https://radar-api-726278936008.us-central1.run.app/api/pagamentos/webhook`
- **Token de autenticação:** o mesmo token do passo 1.3
- **Tipo de envio:** sequencial · **API versão:** v3 · **Fila:** ativada
- **Eventos:** `PAYMENT_CONFIRMED`, `PAYMENT_RECEIVED`, `PAYMENT_REFUNDED`, `PAYMENT_PARTIALLY_REFUNDED`,
  `PAYMENT_CHARGEBACK_REQUESTED`, `PAYMENT_CHARGEBACK_DISPUTE`, `SUBSCRIPTION_DELETED`, `SUBSCRIPTION_INACTIVATED`

> Se a API ficar fora do ar, o Asaas tenta de novo; depois de 15 falhas seguidas a fila **pausa** e precisa ser
> reativada no painel do Asaas (os eventos ficam guardados por 14 dias).

### 4. Definir preços e testar
1. `/admin` → Preços: valor por cidade de cada módulo, desconto do pacote e valor do usuário extra.
2. No site, entre com uma conta de teste → **Meu plano** → monte o plano → pague no sandbox
   (Pix de teste ou o cartão de teste indicado na documentação do Asaas).
3. Confira: a validade do plano muda em instantes; em `gcloud run services logs read radar-api` aparece
   `Webhook Asaas PAYMENT_RECEIVED ... creditado`.

### 5. Ir para produção (dinheiro real)
1. Crie/valide a conta **real** em https://www.asaas.com (documentos, conta bancária para saque).
2. Gere a chave de **produção** (`$aact_prod_`) e um **novo** token de webhook; crie novas versões dos segredos:
   ```bash
   printf '%s' '$aact_prod_SUA_CHAVE' | gcloud secrets versions add radar-asaas-api-key --data-file=- --project radar-imobiliario
   ```
   ```bash
   printf '%s' 'NOVO_TOKEN' | gcloud secrets versions add radar-asaas-webhook-token --data-file=- --project radar-imobiliario
   ```
   ```bash
   gcloud run services update radar-api --region us-central1 --project radar-imobiliario --update-env-vars RADAR_ASAAS_URL=https://api.asaas.com/v3
   ```
3. Cadastre o webhook (passo 3) também na conta de produção.
4. Faça uma compra real de valor baixo e estorne pelo painel do Asaas para validar o ciclo completo.
