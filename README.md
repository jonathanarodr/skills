# skills

Coleção de skills de agente para engenharia do dia a dia: as que eu escrevo e as de terceiros que uso na minha pipeline. A ideia é que outras pessoas também possam usar, adaptar e contribuir a partir daqui.

Inspirado no formato de [mattpocock/skills](https://github.com/mattpocock/skills): skills pequenas, fáceis de adaptar e independentes entre si.

## Skills

| Skill | Origem | Descrição |
|---|---|---|
| [skill-doctor](skills/skill-doctor/README.md) | própria | Valida a estrutura e a qualidade de outras skills: frontmatter, nomes, tamanho, links, custo de contexto e sobreposição entre skills. |

Skills de terceiros ainda não foram adicionadas. Cada uma deve ficar em sua própria pasta em `skills/`, com a origem e a licença indicadas no README dela.

## Instalação

Copie a pasta da skill para o diretório de skills do seu agente. Para o Claude Code:

```bash
# pessoal, disponível em todos os projetos
cp -R skills/skill-doctor ~/.claude/skills/

# ou só para um projeto
cp -R skills/skill-doctor .claude/skills/
```

Depois de copiar, a skill aparece na próxima sessão.

## Convenções

- Cada skill é uma pasta em `skills/` com um `SKILL.md` na raiz. O nome da pasta é igual ao campo `name`.
- Testes ficam em `evals/`. Os unitários rodam sem custo; os que executam o agente gastam cota da assinatura ou da API.
- Relatórios gerados (`evals/results/`) não são versionados.

## Contribuir

Abra uma issue ou um pull request. Para uma skill nova, siga a estrutura de `skills/skill-doctor` e rode o `skill-doctor` nela antes de enviar.

## Licença

Este repositório é distribuído sob a [licença MIT](LICENSE). Você pode usar, copiar, modificar e redistribuir as skills, inclusive em projetos comerciais, desde que mantenha o aviso de copyright.
