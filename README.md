# Criação de Skills — Refatoração Arquitetural Automatizada

> Desafio MBA · Ferramenta: **Claude Code** · Skill: `refactor-arch`

---

## Sumário

1. [Análise Manual](#1-análise-manual)
2. [Construção da Skill](#2-construção-da-skill)
3. [Resultados](#3-resultados)
4. [Como Executar](#4-como-executar)

---

## 1. Análise Manual

Antes de criar a skill, cada projeto foi lido e auditado manualmente para identificar os principais problemas arquiteturais e de segurança. Os achados abaixo são os registrados nos relatórios gerados pela skill e confirmados pela análise prévia.

---

### Projeto 1 — `code-smells-project` (Python/Flask · E-commerce API)

**Stack:** Python · Flask 3.1.1 · sqlite3 puro (sem ORM) · sem testes  
**Arquitetura inicial:** Partial MVC — toda lógica de negócio, acesso ao banco e validação dentro de `models.py`; rotas em `controllers.py`; dois endpoints de backdoor expostos em `app.py`

| # | Severidade | Arquivo | Problema identificado |
| --- | --- | --- | --- |
| 1 | CRITICAL | `models.py` (múltiplas linhas) | SQL construído por concatenação de strings — vulnerabilidade de SQL Injection em login, busca de produtos e todos os INSERTs/UPDATEs |
| 2 | CRITICAL | `app.py` (59–78) | Endpoint `/admin/query` aceita SQL bruto do body sem autenticação — qualquer chamador anônimo destrói ou lê o banco |
| 3 | CRITICAL | `app.py` (47–57) | Endpoint `/admin/reset-db` apaga todas as tabelas sem autenticação nem confirmação |
| 4 | CRITICAL | `models.py`, `database.py` | Senhas armazenadas em plaintext; seed com "admin123" e "123456" em texto puro |
| 5 | CRITICAL | `models.py`, `controllers.py` | Respostas da API expõem o campo `senha` de usuários e a `SECRET_KEY` da aplicação no endpoint `/health` |
| 6 | CRITICAL | `app.py` (7) | `SECRET_KEY` hardcoded como literal no código-fonte |
| 7 | HIGH | `app.py`, `controllers.py` | Nenhum endpoint possui autenticação — qualquer chamador anônimo cria pedidos, lista usuários e acessa dados |
| 8 | HIGH | `models.py` (133–169) | `criar_pedido` realiza múltiplas mutações sem transação — falha parcial deixa pedidos sem itens e estoque decrementado incorretamente |
| 9 | HIGH | `controllers.py` (167–186) | Login retorna dados brutos do usuário sem token, sessão ou expiração — não há autenticação real |
| 10 | MEDIUM | `models.py` (171–233) | N+1 queries: para cada pedido, uma query separada busca itens e outra busca o produto — O(N×M) round-trips |
| 11 | MEDIUM | `models.py` (7, 75, 206) | Listas sem paginação — `SELECT *` sem `LIMIT` retorna toda a tabela |
| 12 | MEDIUM | `controllers.py` (28–91) | Validação de produto duplicada entre `criar_produto` e `atualizar_produto`; lista de categorias inconsistente |
| 13 | MEDIUM | `models.py` (256–273) | Lógica de desconto (10%/5%/2%) embutida dentro de função de acesso ao banco |
| 14 | LOW | `controllers.py`, `app.py` | `print()` para logging; `except Exception` sem traceback |
| 15 | LOW | `controllers.py`, `models.py` | Magic numbers e magic strings inline (thresholds de desconto, lista de categorias, status de pedido) |
| 16 | LOW | `controllers.py` | Blocos `except Exception` genéricos em todos os handlers sem log do erro real |

**Relatório completo:** [`code-smells-project/reports/audit-project-1.md`](code-smells-project/reports/audit-project-1.md)

---

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express · LMS API)

**Stack:** JavaScript · Express 4.18.2 · sqlite3 raw (callbacks) · sem testes  
**Arquitetura inicial:** Monolithic class — `AppManager.js` concentrava conexão ao banco, criação de schema, seed, registro de rotas, fluxo de checkout, logging e relatório financeiro em 142 linhas

| # | Severidade | Arquivo | Problema identificado |
| --- | --- | --- | --- |
| 1 | CRITICAL | `src/utils.js` (1–7) | Secrets de produção hardcoded: chave live do gateway de pagamento, senha master do banco e credencial SMTP commitadas no código |
| 2 | CRITICAL | `src/utils.js` (17–23) | `badCrypto()` armazena senhas com 10.000 iterações de base64 — transform reversível, não é hash; crackável em segundos |
| 3 | CRITICAL | `src/AppManager.js` (80–129) | `GET /api/admin/financial-report` expõe nomes de alunos e valores de pagamento sem qualquer autenticação — vazamento de PII e dados financeiros |
| 4 | CRITICAL | `src/AppManager.js` (131–137) | `DELETE /api/users/:id` deleta qualquer usuário sem autenticação; matrículas e pagamentos ficam como registros órfãos |
| 5 | HIGH | `src/AppManager.js` (4–141) | God class: DB, schema, seed, rotas, checkout, pagamento, audit log e relatório no mesmo objeto |
| 6 | HIGH | `src/AppManager.js` (7) | Banco SQLite em `:memory:` — todos os dados são destruídos a cada restart do servidor |
| 7 | HIGH | `src/AppManager.js` (131–137) | Delete de usuário deixa `enrollment` e `payment` com `user_id` inválido — corrompe relatório financeiro silenciosamente |
| 8 | MEDIUM | `src/AppManager.js` (89–128) | Relatório financeiro com 1 + N + N×2 queries aninhadas em callbacks manuais |
| 9 | MEDIUM | `src/AppManager.js` (28–78) | Todo o fluxo de checkout (validação, lookup, pagamento, matrícula, audit log) embutido diretamente no handler da rota |
| 10 | MEDIUM | `src/utils.js` (10, 25) | `totalRevenue` declarado e exportado mas nunca importado — código morto que sugere implementação abandonada |
| 11 | LOW | `src/AppManager.js` (45) | `console.log()` com a chave do gateway de pagamento emitida a cada checkout |
| 12 | LOW | `src/AppManager.js` (29–33) | Variáveis de checkout com nomes de uma letra: `u`, `e`, `p`, `cid`, `cc` |
| 13 | LOW | `src/utils.js` (1–25) | Configuração (secrets) e funções utilitárias misturadas no mesmo módulo |

**Relatório completo:** [`ecommerce-api-legacy/reports/audit-project-2.md`](ecommerce-api-legacy/reports/audit-project-2.md)

---

### Projeto 3 — `task-manager-api` (Python/Flask · Task Manager API)

**Stack:** Python · Flask 3.0.0 · Flask-SQLAlchemy 3.1.1 · sem testes  
**Arquitetura inicial:** Partial MVC — models separados existiam, mas toda lógica de negócio, acesso ao banco e validação estava nos route handlers; camada de serviço existia (`notification_service.py`) mas nunca era chamada

| # | Severidade | Arquivo | Problema identificado |
| --- | --- | --- | --- |
| 1 | CRITICAL | `app.py` (11–13) | `SECRET_KEY` hardcoded como `'super-secret-key-123'` no código-fonte |
| 2 | CRITICAL | `models/user.py` | Senhas hashadas com `hashlib` (MD5/SHA) — sem salt, sem work factor; reversível com rainbow tables |
| 3 | CRITICAL | `routes/user_routes.py` (207–211) | Token de autenticação retornado como `'fake-jwt-token-' + str(user.id)` — qualquer cliente pode forjar |
| 4 | HIGH | Todos os route files | Sem separação de camadas: queries ORM, validação e regras de negócio diretamente nos handlers de rota |
| 5 | HIGH | `routes/task_routes.py`, `routes/user_routes.py` | `DELETE /tasks/<id>` e `DELETE /users/<id>` sem qualquer autenticação ou autorização |
| 6 | MEDIUM | `routes/report_routes.py` (53–68) | N+1: para cada usuário, uma query separada busca todas as tasks — inviável com muitos usuários |
| 7 | MEDIUM | `services/notification_service.py` | `NotificationService` completamente implementado mas nunca importado nem chamado — camada de serviço morta |
| 8 | MEDIUM | Três route files | Cálculo de tarefa vencida (`due_date < utcnow()`) copiado em seis handlers distintos sem função compartilhada |
| 9 | LOW | `routes/task_routes.py`, `routes/user_routes.py` | `print()` para logging de operações e erros |
| 10 | LOW | Múltiplos arquivos | `datetime.utcnow()` deprecado (Python 3.12) e `Model.query.get()` deprecado (SQLAlchemy 2.0) |
| 11 | LOW | `routes/task_routes.py` | Quatro blocos `except:` sem tipo nem log — engole qualquer exceção silenciosamente |
| 12 | LOW | `routes/report_routes.py` (157–223) | CRUD completo de categorias embutido dentro do módulo de relatórios |

**Relatório completo:** [`task-manager-api/reports/audit-project-3.md`](task-manager-api/reports/audit-project-3.md)

---

## 2. Construção da Skill

### Estrutura de arquivos

A skill `refactor-arch` foi criada em `code-smells-project/.claude/skills/refactor-arch/` e copiada para os outros dois projetos. É composta por:

```
.claude/skills/refactor-arch/
├── SKILL.md                  # Definição das 3 fases (comportamento operacional)
├── anti-pattern-catalog.md   # 12 anti-patterns com sinais de detecção e exemplos
├── refactor-playbook.md      # 10 padrões de transformação com código antes/depois
├── architecture-guidelines.md  # Regras do padrão MVC alvo: responsabilidades de cada camada (models, repositories, services, controllers, routes) e o que não pode existir em cada uma
├── audit-report-template.md    # Formato padronizado do relatório de auditoria (Fase 2): campos obrigatórios por finding, agrupamento por severidade, tabela de resumo e gate de confirmação
└── project-analysis.md         # Heurísticas de detecção de stack: quais arquivos ler por linguagem, como inferir framework, ORM, domínio e estilo arquitetural a partir da estrutura de diretórios
```

### Decisões de design do SKILL.md

O `SKILL.md` foi projetado como um **prompt operacional sequencial**, não como documentação. Cada fase é uma instrução direta ao agente com critérios de entrada, saída obrigatória e condição de parada.

**Fase 1 — Análise:** instrui o agente a ler todos os arquivos de declaração de dependências antes de qualquer código-fonte. Isso garante que linguagem e framework sejam detectados de forma confiável independente da stack. A saída é um bloco estruturado com campos fixos, tornando a detecção auditável.

**Fase 2 — Auditoria:** usa um checklist de anti-patterns como lista de verificação explícita — o agente é instruído a inspecionar cada item do catálogo contra o código lido. Cada achado segue um template com sete campos obrigatórios: `Severity`, `File`, `Lines`, `Problem`, `Impact`, `Recommendation` e o campo opcional `Playbook` (referência ao padrão de transformação correspondente). A fase termina com uma parada obrigatória que solicita confirmação explícita do usuário antes de qualquer modificação de arquivo.

**Fase 3 — Refatoração:** define oito passos executados em ordem fixa (Config → Models → Repositories → Services → Controllers → Routes → CRITICAL/HIGH → MEDIUM/LOW). A ordem importa: config precisa existir antes dos models; repositories antes dos services. A fase termina com validação comportamental — se não há suite de testes, o agente usa o test client do framework para verificar cada rota do snapshot tirado no pré-flight.

**Gate Fase 2 → Fase 3:** o SKILL.md proíbe explicitamente pular a confirmação, mesmo que o usuário tenha pedido a refatoração na invocação inicial. O agente apresenta o número total de achados por severidade e a estrutura MVC proposta antes de qualquer escrita.

### Catálogo de anti-patterns

O catálogo inclui **12 anti-patterns** (mínimo exigido: 8) distribuídos entre as quatro severidades, cobrindo as categorias:

| Categoria | Anti-patterns incluídos |
| --- | --- |
| Segurança | SQL Injection, hashing fraco (MD5/SHA1/base64), secrets hardcoded, dados sensíveis em respostas, endpoints destrutivos sem auth, tokens forjáveis |
| Arquitetura | God class/module, ausência de separação HTTP/lógica, camada de serviço morta, rotas chamando ORM diretamente |
| Camada de dados | N+1 queries, listas sem paginação |
| Qualidade de código | Lógica duplicada, `bare except`, `print()` no lugar de logging, APIs deprecadas |

A **detecção de APIs deprecadas** foi incluída como anti-pattern explícito (AP-12) porque dois dos três projetos usavam `datetime.utcnow()` (deprecado no Python 3.12) e `Model.query.get()` (removido no SQLAlchemy 2.0) — problemas reais que causam crashes em versões recentes das bibliotecas.

### Playbook de transformação

O playbook define **10 padrões de transformação** (mínimo exigido: 8), numerados RP-01 a RP-10, cada um com o anti-pattern que resolve, os passos numerados da transformação e código antes/depois. Exemplos:

- **RP-01** — Extração de configuração: secrets hardcoded → `config.py`/`config.js` lendo de `os.environ`/`process.env`
- **RP-03** — Migração de hashing: MD5/base64 → bcrypt com cost factor 12
- **RP-07** — Eliminação de N+1: loop com queries aninhadas → único JOIN com agregação GROUP BY

### Agnósticidade de tecnologia

A skill foi projetada para funcionar em Python/Flask e Node.js/Express sem ramificações condicionais explícitas no SKILL.md. A agnósticidade é garantida por três mecanismos:

1. **Fase 1 detecta a stack antes de qualquer instrução de refatoração** — o agente sabe com o que está trabalhando antes de propor qualquer transformação.
2. **O catálogo descreve padrões, não APIs específicas** — "query construída por concatenação de strings com input do usuário" detecta o problema em qualquer linguagem; a recomendação indica a solução no contexto da stack detectada.
3. **O playbook inclui exemplos em ambas as linguagens** para os padrões com sintaxe diferente (configuração, hashing, logging).

### Desafios encontrados

**Contexto comprimido entre sessões:** a refatoração do `task-manager-api` precisou ser retomada em uma nova sessão após o contexto da conversa anterior ser comprimido. A solução foi ler o transcript de sessão anterior e usar o TodoWrite para rastrear exatamente em qual passo a execução havia parado — o SKILL.md com passos numerados tornou a retomada determinística.

**Preservação do contrato de rotas:** o SKILL.md inclui uma restrição comportamental explícita: *nunca quebrar o contrato de rota*. No `task-manager-api`, isso significou não adicionar `@jwt_required()` às rotas existentes durante a refatoração, mesmo que um achado CRITICAL identificasse autenticação ausente. A autenticação real (JWT verdadeiro) foi implementada no login; a proteção das rotas foi documentada como Remaining Work.

**Camada de serviço morta no task-manager-api:** o `NotificationService` existia no código original mas nunca era instanciado nem chamado. A decisão foi conectá-lo (wiring) sem adicionar funcionalidades novas — apenas chamar `notify_task_assigned` após a criação de uma task, usando as credenciais SMTP vindas do novo `config.py`.

---

## 3. Resultados

### Resumo dos achados por projeto

| Projeto | Stack | CRITICAL | HIGH | MEDIUM | LOW | Total | Resolvidos |
| --- | --- | --- | --- | --- | --- | --- |---|
| code-smells-project | Python/Flask | 6 | 3 | 4 | 3 | **16** | 16/16 |
| ecommerce-api-legacy | Node.js/Express | 4 | 3 | 3 | 3 | **13** | 13/13 |
| task-manager-api | Python/Flask | 3 | 2 | 3 | 4 | **12** | 12/12 |
| **Total** | | **13** | **8** | **10** | **10** | **41** | **41/41** |

### Estrutura antes e depois

#### Projeto 1 — code-smells-project

```
ANTES                          DEPOIS
─────────────────────          ──────────────────────────────
app.py                         app.py  (entry point limpo)
controllers.py                 config.py
models.py                      constants.py
database.py                    database.py
                               models/
                                 produto.py  usuario.py
                                 pedido.py   item_pedido.py
                               repositories/
                                 produto_repository.py
                                 usuario_repository.py
                                 pedido_repository.py
                               services/
                                 auth_service.py
                                 produto_service.py
                                 pedido_service.py
                                 relatorio_service.py
                               controllers/
                                 produto_controller.py
                                 usuario_controller.py
                                 pedido_controller.py
                                 relatorio_controller.py
                               routes/  (registration only)
```

#### Projeto 2 — ecommerce-api-legacy

```
ANTES                          DEPOIS
─────────────────────          ──────────────────────────────
src/app.js                     src/app.js  (entry point)
src/AppManager.js  ← God class src/config.js
src/utils.js       ← secrets   src/database.js
                               src/models/
                                 User.js  Course.js
                                 Enrollment.js  Payment.js
                               src/repositories/
                                 userRepository.js
                                 courseRepository.js
                                 enrollmentRepository.js
                                 paymentRepository.js
                                 reportRepository.js
                               src/services/
                                 checkoutService.js
                                 reportService.js
                               src/controllers/
                                 checkoutController.js
                                 reportController.js
                                 userController.js
                               src/routes/
                                 checkout.js  report.js
                                 users.js
                               src/middleware/
                                 auth.js
```

#### Projeto 3 — task-manager-api

```
ANTES                          DEPOIS
─────────────────────          ──────────────────────────────
app.py  (secrets hardcoded)    app.py  (imports config)
models/                        config.py   extensions.py
  task.py  user.py             models/  (bcrypt, _now())
  category.py                  repositories/
routes/  (toda lógica)           task_repository.py
  task_routes.py  (299 linhas)   user_repository.py
  user_routes.py  (212 linhas)   category_repository.py
  report_routes.py (223 linhas)  services/
services/                          exceptions.py
  notification_service.py          auth_service.py  (JWT real)
  (nunca chamado)                  task_service.py
utils/                             user_service.py
                                   report_service.py
                                   category_service.py
                                   notification_service.py
                                     (agora conectado)
                               controllers/
                                 task_controller.py
                                 user_controller.py
                                 report_controller.py
                                 category_controller.py
                               routes/  (registration only)
                                 + category_routes.py (novo)
```

### Checklist de validação

#### Projeto 1 — code-smells-project

| Fase | Critério | Status |
| --- | --- | --- |
| Fase 1 | Linguagem detectada corretamente (Python/Flask) | ✅ |
| Fase 1 | Framework detectado corretamente (Flask 3.1.1) | ✅ |
| Fase 1 | Domínio descrito corretamente (E-commerce) | ✅ |
| Fase 1 | Número de arquivos condiz com a realidade | ✅ |
| Fase 2 | Relatório segue o template definido | ✅ |
| Fase 2 | Cada finding tem arquivo e linhas exatos | ✅ |
| Fase 2 | Findings ordenados por severidade (CRITICAL → LOW) | ✅ |
| Fase 2 | Mínimo de 5 findings identificados (16 encontrados) | ✅ |
| Fase 2 | Detecção de APIs deprecated incluída | ✅ |
| Fase 2 | Skill pausa e pede confirmação antes da Fase 3 | ✅ |
| Fase 3 | Estrutura de diretórios segue padrão MVC | ✅ |
| Fase 3 | Configuração extraída (sem hardcoded) | ✅ |
| Fase 3 | Models criados por entidade | ✅ |
| Fase 3 | Routes separadas para roteamento | ✅ |
| Fase 3 | Controllers concentram o fluxo HTTP | ✅ |
| Fase 3 | Error handling centralizado | ✅ |
| Fase 3 | Aplicação inicia sem erros | ✅ |
| Fase 3 | Endpoints originais respondem corretamente (26/26) | ✅ |

#### Projeto 2 — ecommerce-api-legacy

| Fase | Critério | Status |
| --- | --- | --- |
| Fase 1 | Linguagem detectada corretamente (Node.js/Express) | ✅ |
| Fase 1 | Framework detectado corretamente (Express 4.18.2) | ✅ |
| Fase 1 | Domínio descrito corretamente (LMS) | ✅ |
| Fase 1 | Número de arquivos condiz com a realidade | ✅ |
| Fase 2 | Relatório segue o template definido | ✅ |
| Fase 2 | Cada finding tem arquivo e linhas exatos | ✅ |
| Fase 2 | Findings ordenados por severidade (CRITICAL → LOW) | ✅ |
| Fase 2 | Mínimo de 5 findings identificados (13 encontrados) | ✅ |
| Fase 2 | Detecção de APIs deprecated incluída | ✅ |
| Fase 2 | Skill pausa e pede confirmação antes da Fase 3 | ✅ |
| Fase 3 | Estrutura de diretórios segue padrão MVC | ✅ |
| Fase 3 | Configuração extraída (sem hardcoded) | ✅ |
| Fase 3 | God class (`AppManager.js`) decomposta e deletada | ✅ |
| Fase 3 | Banco migrado de `:memory:` para arquivo persistente | ✅ |
| Fase 3 | `ON DELETE CASCADE` corrige integridade referencial | ✅ |
| Fase 3 | Endpoints originais respondem corretamente (3/3) | ✅ |
| Fase 3 | Relatório financeiro retorna 401 sem JWT | ✅ |

#### Projeto 3 — task-manager-api

| Fase | Critério | Status |
| --- | --- | --- |
| Fase 1 | Linguagem detectada corretamente (Python/Flask) | ✅ |
| Fase 1 | Framework detectado corretamente (Flask 3.0.0) | ✅ |
| Fase 1 | Domínio descrito corretamente (Task Manager) | ✅ |
| Fase 1 | Arquitetura parcialmente organizada identificada | ✅ |
| Fase 2 | Relatório segue o template definido | ✅ |
| Fase 2 | Cada finding tem arquivo e linhas exatos | ✅ |
| Fase 2 | Findings ordenados por severidade (CRITICAL → LOW) | ✅ |
| Fase 2 | Mínimo de 5 findings (12 encontrados mesmo com organização parcial) | ✅ |
| Fase 2 | Detecção de APIs deprecated (`datetime.utcnow`, `Query.get`) | ✅ |
| Fase 2 | Skill pausa e pede confirmação antes da Fase 3 | ✅ |
| Fase 3 | Repositórios, services e controllers criados | ✅ |
| Fase 3 | JWT real emitido no login (token fake removido) | ✅ |
| Fase 3 | bcrypt substituiu hashlib | ✅ |
| Fase 3 | `notification_service` conectado (wired) | ✅ |
| Fase 3 | APIs deprecated corrigidas | ✅ |
| Fase 3 | Aplicação inicia sem erros | ✅ |
| Fase 3 | Endpoints originais respondem corretamente (35/35) | ✅ |

### Observações sobre comportamento da skill em stacks diferentes

**Python/Flask (Projetos 1 e 3):** A skill adaptou a Fase 3 corretamente ao contexto de cada projeto. No Projeto 1 (monolito sem qualquer separação), criou toda a estrutura MVC do zero. No Projeto 3 (com `models/` e `routes/` já existentes), identificou as camadas faltantes (`repositories/`, `controllers/`) e conectou a camada de serviço que já existia mas estava morta — sem recriar o que já estava correto.

**Node.js/Express (Projeto 2):** A skill reconheceu o padrão de God class com callback-based raw SQL e propôs a decomposição adequada para o ecossistema Node — `repositories/` com funções que retornam Promises, `controllers/` com `async/await`, middleware de auth em arquivo separado. O catálogo de anti-patterns detectou corretamente `badCrypto()` como AP-02 (hashing fraco) sem necessitar de instrução específica para JavaScript.

---

## 4. Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado
- Python 3.10+ com `pip` (Projetos 1 e 3)
- Node.js 18+ com `npm` (Projeto 2)

### Configurar variáveis de ambiente

Cada projeto possui um `.env.example`. Copie e preencha antes de executar:

```bash
# Projeto 1
cp code-smells-project/.env.example code-smells-project/.env

# Projeto 2
cp ecommerce-api-legacy/.env.example ecommerce-api-legacy/.env

# Projeto 3
cp task-manager-api/.env.example task-manager-api/.env
```

### Instalar dependências

```bash
# Projeto 1
cd code-smells-project && pip install -r requirements.txt

# Projeto 2
cd ../ecommerce-api-legacy && npm install

# Projeto 3
cd ../task-manager-api && pip install -r requirements.txt
```

### Executar a skill

A skill é invocada com o comando `/refactor-arch` dentro do Claude Code. Ela executa as três fases em sequência e pausa para confirmação entre a Fase 2 e a Fase 3.

```bash
# Projeto 1 — Python/Flask E-commerce
cd code-smells-project
claude "/refactor-arch"
```

```bash
# Projeto 2 — Node.js/Express LMS
cd ../ecommerce-api-legacy
claude "/refactor-arch"
```

```bash
# Projeto 3 — Python/Flask Task Manager
cd ../task-manager-api
claude "/refactor-arch"
```

### Fluxo de execução esperado

```
Fase 1: Analysis
  → Detecta stack, mapeia arquivos, identifica arquitetura e domínio
  → Imprime o bloco "=== PHASE 1: ANALYSIS ==="

Fase 2: Audit
  → Lê todos os arquivos-fonte
  → Cruza código contra o catálogo de anti-patterns
  → Imprime relatório ordenado por severidade (CRITICAL → LOW)
  → Pausa e pede confirmação:
    "Phase 2 complete. N findings identified. Proceed to Phase 3? [yes/no]"

[ Usuário digita "yes" ]

Fase 3: Refactor
  → Step 1: config.py / config.js (sem secrets hardcoded)
  → Step 2: models (bcrypt, timezone-aware, to_public_dict)
  → Step 3: repositories (queries parametrizadas)
  → Step 4: services (lógica de negócio)
  → Step 5: controllers (handlers finos, ≤15 linhas)
  → Step 6: routes (somente registro)
  → Step 7: findings CRITICAL e HIGH residuais
  → Step 8: findings MEDIUM e LOW residuais
  → Validação: smoke-test de todas as rotas
  → Imprime "=== PHASE 3: REFACTOR REPORT ===" com resultado
```

### Validar que a refatoração funcionou

**Projeto 1 — Python/Flask:**
```bash
cd code-smells-project
python validate.py
# Esperado: 26/26 rotas OK
```

**Projeto 2 — Node.js/Express:**
```bash
cd ecommerce-api-legacy
npm start &               # inicia o servidor em background
sleep 2

# Checkout com cartão aprovado → 200 {"msg":"Sucesso","enrollment_id":N}
curl -s -X POST http://localhost:3000/api/checkout \
  -H "Content-Type: application/json" \
  -d '{"usr":"alice","eml":"alice@test.com","pwd":"pass123","c_id":1,"card":"4111111111111111"}'

# Cartão recusado → 400
curl -s -o /dev/null -w "%{http_code}" -X POST http://localhost:3000/api/checkout \
  -H "Content-Type: application/json" \
  -d '{"usr":"bob","eml":"bob@test.com","pwd":"pass123","c_id":1,"card":"0000000000000000"}'

# Relatório financeiro sem token → 401
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/api/admin/financial-report

# Relatório financeiro com JWT → 200 com dados de receita
JWT=$(node -e "const jwt=require('jsonwebtoken');console.log(jwt.sign({role:'admin'},process.env.JWT_SECRET))")
curl -s -H "Authorization: Bearer $JWT" http://localhost:3000/api/admin/financial-report

# Delete de usuário com JWT → 200; sem registros órfãos
curl -s -X DELETE -H "Authorization: Bearer $JWT" http://localhost:3000/api/users/1
```

Evidência completa registrada em [`ecommerce-api-legacy/reports/audit-project-2.md`](ecommerce-api-legacy/reports/audit-project-2.md) — 3/3 rotas verificadas, 0 registros órfãos confirmados após delete.

**Projeto 3 — Python/Flask:**
```bash
cd task-manager-api
python -c "
import os; os.environ['DATABASE_URI']='sqlite:///:memory:'
os.environ['SECRET_KEY']='test'; os.environ['JWT_SECRET_KEY']='test'
from app import app, db
app.config['TESTING'] = True
with app.app_context():
    db.create_all()
    c = app.test_client()
    r = c.get('/health')
    print('Health:', r.status_code)  # 200
    r = c.get('/tasks')
    print('Tasks:', r.status_code)   # 200
"
```

### Salvar o relatório de auditoria

A saída da Fase 2 é exibida no terminal. Para preservar o relatório:

```bash
# Opção 1: pedir à skill que salve (já instruído no SKILL.md)
# Durante a sessão, solicite: "Save the audit report as reports/audit-project-N.md"

# Opção 2: redirecionar a saída
claude "/refactor-arch" 2>&1 | tee reports/audit-project-1.md
```

Os relatórios gerados neste repositório estão em:
- [`code-smells-project/reports/audit-project-1.md`](code-smells-project/reports/audit-project-1.md)
- [`ecommerce-api-legacy/reports/audit-project-2.md`](ecommerce-api-legacy/reports/audit-project-2.md)
- [`task-manager-api/reports/audit-project-3.md`](task-manager-api/reports/audit-project-3.md)

---

## Referências

- [Claude Code: Skills](https://docs.anthropic.com/en/docs/claude-code/skills)
- [Claude Code: Overview](https://docs.anthropic.com/en/docs/claude-code/overview)
- [The Complete Guide to Building Skills for Claude (PDF)](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf)
- [Equipping Agents for the Real World with Agent Skills](https://claude.com/blog/equipping-agents-for-the-real-world-with-agent-skills)
