# skills

Repositório para compartilhar as skills que uso na minha pipeline: as que eu escrevo e as de terceiros que adoto.

## Conteúdo

| Pasta | Tipo | Descrição |
|---|---|---|
| [skill-lint/](skill-lint/README.md) | própria | Valida a estrutura e a qualidade de outras skills: frontmatter, nomes, tamanho, links, custo de contexto e sobreposição entre skills. |

Skills de terceiros da pipeline ainda não foram adicionadas. Cada uma deve ficar em sua própria pasta, com a origem e a licença indicadas no README da pasta.

## Convenções

- Cada skill é uma pasta com um `SKILL.md` na raiz.
- Testes ficam em `evals/`. Os testes unitários rodam sem custo; os que executam o agente gastam cota da assinatura ou da API.
- Relatórios gerados (`evals/results/`) não são versionados.
