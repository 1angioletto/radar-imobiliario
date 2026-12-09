# Marketing — como os agentes se conectam

Os agentes não conversam diretamente: cada um lê o que o anterior escreveu nesta pasta.
O comando `/campanha` roda o ciclo inteiro em ordem.

```
midia ──relatorios/──┐
orcamento ─orcamento/┤
garimpo ─referencias/┴─▶ marketing ──briefings/──▶ criacao (pecas/) ─┐
                                                   video (videos/) ──┴─▶ qa-anuncios ─┬─▶ midia (orgânico, agenda p/ revisão)
  ▲                                                                                   └─▶ trafego (pago, com sua confirmação)
  └──────────────────────────── mede o resultado na semana seguinte ─────────────────────────────┘
```

| Pasta | Quem escreve | Quem lê |
|---|---|---|
| `relatorios/AAAA-MM-DD.md` | midia | marketing, orcamento |
| `orcamento/AAAA-MM-DD.md`, `orcamento/historico.md` | orcamento | marketing, trafego |
| `referencias/AAAA-MM-DD-tema.md` | garimpo | marketing, video |
| `briefings/AAAA-MM-DD-tema.md` | marketing | criacao, video, qa-anuncios, midia |
| `pecas/AAAA-MM-DD-tema.md` | criacao (links do Canva) + seção QA | qa-anuncios, midia, trafego |
| `videos/AAAA-MM-DD-tema.md` | video (roteiro, prompts) + seção QA | qa-anuncios, midia, trafego |
| `trafego/campanhas.md` | trafego | orcamento, midia |
| `marca.md` | você | todos |

**Status do briefing:** `rascunho` → `pronto-para-criacao` → `pronto-para-qa` → (`ajustes-criacao` ↺) →
`pronto-para-midia` → `agendado-para-revisao` → `publicado`.

Nada é publicado sozinho: o `midia` só agenda **para revisão** no Metricool, e o `trafego` só ativa anúncio
ou mexe em verba depois que você confirma. O `orcamento` só lê e recomenda.
