# skill-doctor

Valida skills de agente (pastas com `SKILL.md`) e propõe correções antes de publicar ou compartilhar.

Ele não altera nada sem confirmação: primeiro diagnostica, depois pergunta e só então aplica.

A ideia veio do `/skill-doctor` do Claude Code, mas o foco é outro. O comando original mostra quais skills você usa pouco e quanto espaço ocupam; hoje essa parte fica em `/plugin stats` e no Check 1 do `/doctor`. Esta skill verifica se cada skill está bem formada. A parte de uso (skills que nunca são chamadas) continua disponível, pelo adaptador do Claude Code.

## O que ele verifica

| Check | O que é | Gravidade |
|---|---|---|
| C0 | `SKILL.md` existe e o frontmatter YAML é válido | erro |
| C1 | `name` com formato válido, igual ao nome da pasta | erro |
| C2 | `description` presente, com até 1024 caracteres, em terceira pessoa e com "quando usar" | erro / aviso |
| C3 | Qualidade da descrição (julgamento, guiado por `references/description-guide.md`) | aviso |
| C4 | Corpo com menos de 500 linhas | aviso |
| C5 | Links relativos existem e não estão aninhados mais de um nível | erro / aviso |
| C6 | Scripts citados existem | erro |
| C7 | Chaves de frontmatter não padronizadas | info |
| C8 | Duas skills com descrições tão parecidas que podem disparar uma no lugar da outra | aviso |
| C9 | Caminhos absolutos ou nomes de ferramentas específicos de um harness dentro do núcleo portável | aviso |
| C10 | Skills que nunca são usadas (só com adaptador) | info |

As regras completas e a origem de cada uma estão em `references/spec.md` e `references/checks.md`.

## Como usar

Rode a partir desta pasta. Todos os scripts usam só a biblioteca padrão do Python 3.9+.

```bash
# estrutura de uma skill ou de um diretório de skills
python3 scripts/lint_structure.py ~/.claude/skills

# custo de contexto (tokens estimados = caracteres / 4)
python3 scripts/estimate_tokens.py ~/.claude/skills

# descrições que se sobrepõem
python3 scripts/find_overlap.py ~/.claude/skills --threshold 0.35

# uso real no Claude Code (lê apenas contadores e contagens de sessões)
python3 scripts/adapters/claude_code_usage.py --sessions 50
```

Use `--json` em qualquer um para saída estruturada. `lint_structure.py` sai com código 1 quando há erro, o que permite usar em CI.

Pastas chamadas `fixtures` são ignoradas por padrão. Para linter os casos de teste, passe `--include-fixtures`.

## Testes

### Camada 1: unitários (sem custo, seguros para CI)

```bash
python3 -m unittest discover -s evals/unit -v
```

São 24 testes. Eles conferem que cada fixture produz exatamente o defeito esperado, que o parser de frontmatter lida com os casos difíceis, que o adaptador junta nomes sem vazar segredos e que a própria skill-doctor passa na sua validação.

As fixtures ficam em `evals/fixtures/` e em `evals/cases/<caso>/fixtures/`. Cada uma tem um defeito conhecido.

### Camada 2: acionamento (manual, barato)

`evals/triggers.json` tem 10 pedidos que devem acionar a skill e 10 quase acertos que não devem. Use com o `run_loop` do `skill-creator` para medir e ajustar a descrição. O procedimento está em `evals/README.md`.

### Camada 3: comportamento (gasta cota)

Cinco casos em `evals/cases/` rodam o agente de verdade, com e sem a skill, e comparam as respostas.

```bash
claude plugin eval . --runs 1 --max-cost-usd 2 --no-publish --trust-plugin --allow-tools Bash Edit Write
```

Cada execução abre um Claude Code separado usando a sua credencial, então consome a cota da assinatura (ou cobra, se usar chave de API).

**Estado atual:** ainda não há nota válida. As três primeiras tentativas esbarraram em duas coisas: ajustes de formato nos casos (já corrigidos) e o limite semanal da assinatura, que renova em 2 de dezembro. Os relatórios ficam em `evals/results/`, que não é versionado.

## Estrutura

```
skill-doctor/
├── SKILL.md              # instruções carregadas quando a skill é acionada
├── references/           # regras, checks, guia de descrição, formato do relatório
│   └── adapters/         # claude-code.md, generic.md
├── scripts/              # lint_structure, estimate_tokens, find_overlap
│   ├── _common.py        # parser de frontmatter e descoberta de skills
│   └── adapters/         # claude_code_usage.py
└── evals/
    ├── unit/             # camada 1
    ├── fixtures/         # skills com defeitos conhecidos
    ├── triggers.json     # camada 2
    └── cases/            # camada 3, cada caso com a sua fixture
```

## Adicionar outro harness

Crie `references/adapters/<harness>.md` e `scripts/adapters/<harness>_usage.py`. O segundo deve imprimir o mesmo JSON que `claude_code_usage.py`. O núcleo não muda.
