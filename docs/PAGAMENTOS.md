# Pagamentos — Asaas

O site vende os planos do catálogo (`/admin` → Planos) com **assinatura mensal** ou **pagamento avulso**.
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
| `backend/app/routers/pagamentos.py` | `GET /api/planos` (público), `POST /api/pagamentos/checkout`, `POST /api/pagamentos/assinatura/cancelar`, `POST /api/pagamentos/webhook` |
| `frontend/src/app/page.tsx` | página de vendas (raiz do site) |
| `frontend/src/app/planos/page.tsx` | escolha do plano, cidades, forma de pagamento e checkout |
| Firestore | `pedidos/{id}`, `pagamentos_creditados/{payment_id}`, `contas/{uid}.assinatura` e `.asaas_cliente` |

**Regras**
- Plano com preço **R$ 0** não é vendido (aparece "Em breve"). Defina os preços em `/admin` → Planos.
- Mensal: cada cobrança paga soma **31 dias**. Avulso: soma os **dias do plano**. Se o cliente renova o mesmo
  plano antes de vencer, os dias são somados ao fim do período atual.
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
1. `/admin` → Planos: coloque o preço de cada plano.
2. No site, entre com uma conta de teste → **Meu plano** → escolha o plano → pague no sandbox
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
