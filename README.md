# FinanceFlow

Aplicação web de controle financeiro pessoal. Centraliza carteiras, receitas, despesas e metas, e transforma esses dados em indicadores, gráficos e relatórios exportáveis.

Projeto de portfólio desenvolvido com **Django** e **PostgreSQL**.

<!-- Adicione aqui os prints: ![Dashboard](docs/dashboard.png) -->

## Funcionalidades

- **Autenticação:** cadastro, login por e-mail, logout e recuperação de senha.
- **Dashboard:** saldo total, receitas, despesas e economia do mês, comparação com o mês anterior, últimas transações, resumo das carteiras e 5 gráficos (Chart.js).
- **Transações:** receitas e despesas com busca e filtros por tipo, categoria, carteira e período, com paginação.
- **Categorias:** personalizáveis, com categorias padrão criadas no cadastro e proteção contra exclusão de categorias em uso.
- **Carteiras:** saldo calculado em tempo real (saldo inicial + receitas − despesas), com saldo inicial negativo permitido.
- **Metas:** progresso, valor restante, prazo, histórico de contribuições e conclusão automática.
- **Relatórios:** períodos e atalhos, gastos por categoria, movimentações por carteira, comparação mensal e análises (maior categoria, renda comprometida, taxa de economia). Exportação para **Excel** e **PDF**.

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.12, Django 6.1 |
| Banco de dados | PostgreSQL 18 |
| Frontend | HTML5, CSS3, JavaScript, Chart.js |
| Exportação | openpyxl (Excel), ReportLab (PDF) |

## Arquitetura

O projeto é dividido em apps Django com responsabilidades claras, dentro da pasta `apps/`:

```text
apps/
├── accounts/       usuário personalizado (login por e-mail) e autenticação
├── categories/     categorias de receita e despesa
├── wallets/        carteiras e cálculo de saldo
├── transactions/   receitas e despesas, filtros e totais
├── goals/          metas e contribuições
├── dashboard/      indicadores e gráficos (somente leitura)
└── reports/        relatórios, análises e exportações (somente leitura)
```

Regra de dependência: `accounts` ← `categories`, `wallets` ← `transactions`, `goals` ← `dashboard`, `reports`. Os apps `dashboard` e `reports` apenas **leem** dados e reaproveitam as consultas de `transactions/selectors.py`.

### Decisões de projeto

- **Saldos calculados, nunca gravados.** O saldo de uma carteira e o progresso de uma meta são agregações no banco, então editar ou excluir um registro nunca deixa um valor inconsistente.
- **Isolamento por usuário.** Toda consulta filtra pelo usuário logado, e o acesso a dados de outra conta retorna 404.
- **Integridade referencial.** Carteiras e categorias com transações não podem ser excluídas (`PROTECT`); podem ser desativadas.
- **Valores monetários em `Decimal`**, nunca `float`.
- **Consultas otimizadas.** Testes garantem que as telas principais não fazem mais consultas quando os dados crescem.

## Instalação

Pré-requisitos: Python 3.12+, PostgreSQL e Git.

```powershell
git clone https://github.com/claudioaz/financeflow.git
cd financeflow
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Crie o banco e o usuário no PostgreSQL (`psql`):

```sql
CREATE USER financeflow_user WITH PASSWORD 'sua-senha';
CREATE DATABASE financeflow_v2 OWNER financeflow_user ENCODING 'UTF8';
ALTER USER financeflow_user CREATEDB;  -- necessário para rodar os testes
```

Configure o ambiente:

```powershell
Copy-Item .env.example .env
```

Edite o `.env` com a senha do banco e uma `DJANGO_SECRET_KEY` nova (o comando para gerar está no próprio arquivo). Depois:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Acesse http://127.0.0.1:8000.

### Dados de demonstração (opcional)

```powershell
python manage.py seed_demo_data --password "sua-senha-de-demo"
```

Cria o usuário `demo@financeflow.local` com 6 meses de movimentações e 2 metas.

> Em desenvolvimento, os e-mails de recuperação de senha são impressos no terminal. Se o link aparecer quebrado em duas linhas, junte-as e remova o `=` do final da primeira.

## Testes

```powershell
python manage.py test
```

A suíte cobre cálculo de saldo, isolamento entre usuários, validações, integridade, metas, dashboard, relatórios, exportações, cabeçalhos de segurança e número de consultas.

## Segurança

- Credenciais em variáveis de ambiente (`.env` fora do Git).
- Senhas com hash, proteção CSRF, cookies `HttpOnly` e `SameSite`.
- Com `DJANGO_DEBUG=False`: HTTPS obrigatório, cookies seguros e HSTS.
- Neutralização de injeção de fórmulas nas exportações para Excel.
- Páginas de erro 403, 404 e 500 personalizadas.

## Melhorias futuras

- Limite de tentativas de login.
- Transações recorrentes e parceladas.
- Importação de extratos (CSV/OFX).
- Orçamento mensal por categoria.
- Análises com inteligência artificial.

## Licença

Distribuído sob a licença MIT. Veja o arquivo `LICENSE`.