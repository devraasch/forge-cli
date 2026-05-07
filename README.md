# Forge

CLI em Python para **scaffolding** e **validação arquitetural** de projetos [FastAPI](https://fastapi.tiangolo.com/).

## Stack

Python 3.12+, `uv`, Typer, Rich, Questionary, Jinja2, Pydantic, PyYAML, pytest e ruff.

## Instalação (desenvolvimento)

Na raiz deste repositório:

```bash
uv sync --all-groups
```

## Comandos

```bash
uv run forge --help
# Modo direto (não interativo): nome e estilo são obrigatórios na linha de comando
uv run forge startproject billing_api --style practical
uv run forge startproject billing_api --style academic
# Opcional na linha de comando (substituem o padrão do preset no modo wizard):
uv run forge startproject billing_api --style practical --docker --postgres --settings
forge startproject
```

### Presets (wizard interativo)

Com `forge startproject` em TTY, após o **nome**, o Forge pergunta um **preset** e mostra um **resumo Rich** — **nenhum arquivo** é criado até você confirmar. Cancelar o preset ou negar na confirmação **não cria pasta**. Se Postgres, Redis ou RabbitMQ estiverem ativos sem Docker no plano efetivo, o Forge **ativa Docker automaticamente** (Compose é obrigatório para esses serviços).

| Preset           | Estilo     | pydantic-settings | Docker | Postgres | Redis | RabbitMQ |
|-----------------|------------|-------------------|--------|----------|-------|----------|
| API mínima      | practical  | sim               | não    | não      | não   | não      |
| SaaS básico     | practical  | sim               | sim    | sim      | não   | não      |
| API com filas   | practical  | sim               | sim    | sim      | sim   | sim      |
| Enterprise base | academic   | sim               | sim    | sim      | sim   | sim      |
| Customizado     | (perguntas no wizard) | —                 | —      | —        | —     | —        |

**Flags explícitas** (`--docker` / `--no-docker`, `--postgres` / `--no-postgres`, `--redis` / `--no-redis`, `--rabbitmq` / `--no-rabbitmq`, `--settings` / `--no-settings`, `--style`) **prevalecem** sobre o preset quando informadas.

Fora de TTY, use `forge startproject <nome> --style practical|academic`. O padrão é projeto mínimo (sem Docker/infra); ligue serviços com as flags acima, por exemplo:

```bash
uv run forge startproject api_jobs --style practical --docker --postgres --redis --rabbitmq --settings
```

Se **ainda não deveria existir pasta** do projeto mas ela já existe e não está vazia (ou já tem `forge.yaml`), o comando falha **logo após informar o nome** (validação antes do restante do wizard).

O `startproject` cria a pasta do projeto no diretório atual.

Para `startapp`, `tree`, `check` e `doctor`, rode o `forge` na **raiz do projeto gerado** (onde está `forge.yaml`). A CLI sobe diretórios até achar o manifest.

```bash
cd billing_api
uv run forge startapp inventory   # ou: forge startapp inventory (se estiver no PATH)
uv run forge add docker              # habilita Docker + compose base (serviço app)
uv run forge docker add postgres     # requer features.docker=true
uv run forge docker add redis
uv run forge docker add rabbitmq
docker compose up --build            # crie `.env` (ex.: a partir de `.env.example`)
uv run forge tree
uv run forge check
uv run forge doctor
```

O `forge add docker` lê `forge.yaml`, marca `features.docker: true`, cria `Dockerfile` (Python 3.12 slim + `uv`), `docker-compose.yml` (porta **8000** e `env_file: .env`) e `.dockerignore`. Se `features.docker` já estiver ativo, a CLI apenas avisa e não sobrescreve arquivos. Conflitos com arquivos existentes exigem confirmação em terminal interativo; em modo não interativo o comando falha com mensagem clara.

Os comandos `forge docker add …` só funcionam com Docker habilitado: eles carregam e regravam `docker-compose.yml` com **PyYAML** (sem mexer no texto à mão), acrescentam volumes nomeados, atualizam `.env.example` sem duplicar chaves e marcam `features.postgres`, `features.redis` ou `features.rabbitmq`. Valores divergentes no `.env.example` precisam de confirmação em modo interativo.

## Qualidade

```bash
uv run pytest
uv run ruff check forge tests
```

## O que não entra no MVP

Regras de negócio, CRUD completo, entidades de domínio reais, MCP, Alembic e observabilidade — apenas esqueletos e checagens de layout. Postgres, Redis e RabbitMQ entram **apenas** como serviços Docker Compose (sem migrations, sem wiring de aplicação).
