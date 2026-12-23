# Vision Nexus 3D

Loja e ateliê independente de impressão 3D de **Rafael Nascimento**, com atendimento e entregas **exclusivamente em Brasília – DF**.

- **Frontend:** Angular CLI 22 (TypeScript compilado para JavaScript, standalone components, Signals, HttpClient, Router)
- **Backend:** Python Flask 3.1 + SQLite + Flask-CORS
- **Regra geográfica real (client + server):** aceita apenas CEPs oficiais do Distrito Federal (`70000-000` a `72799-999` e `73000-000` a `73699-999`) e Regiões Administrativas de Brasília.

## Estrutura do Projeto

- `backend/` — API REST Flask (`app.py`), schema e seed SQLite (`database.py`), `requirements.txt`
- `frontend/` — Aplicação Angular CLI (`src/app/pages/*`, `services/*`, `proxy.conf.json`, `public/images/*`)

## Como Executar (Windows PowerShell)

### 1. Backend Python Flask (porta 5000)

```powershell
cd backend
.\.venv\Scripts\python.exe app.py
```

### 2. Frontend Angular CLI (porta 4200, com proxy `/api` → `:5000`)

Em outro terminal:

```powershell
cd frontend
npm start
```

Acesse: **http://localhost:4200**

### Ou inicie tudo com 1 comando

```powershell
.\start.ps1
```

## Rotas e Recursos

| Rota Frontend | Descrição |
| --- | --- |
| `/` | Vitrine, hero do ateliê, catálogo filtrável por categoria/material/busca, seletor de cor e modal técnico |
| `/sob-medida` | Simulador e solicitação de impressão 3D sob medida com estimativa instantânea via Flask |
| `/checkout` | Checkout com validação real de CEP Brasília–DF, seleção de RA, desconto Pix (5%) e código `VN-2026-XXXX` |
| `/rastrear` | Consulta de pedidos (`VN-2026-DEMO` disponível como exemplo) e orçamentos (`COT-2026-XXXX`) |
| `/sobre` | Perfil de Rafael Nascimento, processo produtivo e tabela completa de taxas por RA do DF |
| `/admin` | Painel restrito do fabricante (PIN padrão local: `nexus2026`, configurável via `VISION_NEXUS_ADMIN_PIN`) |

## Endpoints da API Flask

- `GET /api/health`
- `GET /api/regions`
- `GET /api/products` (`?category=&material=&q=&sort=`)
- `GET /api/products/<id_ou_slug>`
- `POST /api/cep/validate`
- `POST /api/orders`
- `GET /api/orders/<order_code>`
- `POST /api/custom-quotes/estimate`
- `POST /api/custom-quotes`
- `GET /api/custom-quotes/<quote_code>`
- `GET /api/admin/overview` (header `X-Admin-Pin`)
- `PATCH /api/admin/orders/<order_code>/status` (header `X-Admin-Pin`)
- `PATCH /api/admin/quotes/<quote_code>/status` (header `X-Admin-Pin`)
