# SellPilot AI - Frontend (Member 6)

React + Vite + Chart.js. Pages: Dashboard, Customers, Orders, Sales analytics, AI insights, Model performance.

## Run
```bash
npm install
npm run dev        # http://localhost:5173
```
Requires Node.js 18+. With no `.env` file the app runs on sample data (`src/data/mock.json`, real aggregates from the Olist dataset) and shows a "Demo data" badge.

## Connect to the backend (Member 5)
```bash
cp .env.example .env       # Windows: copy .env.example .env
```
`.env` contains `VITE_API_URL=http://localhost:8000`. Restart `npm run dev` after changing it.
If the backend is unreachable the app falls back to demo data automatically.
The backend must allow CORS for `http://localhost:5173` (already done in `backend/main.py`).

## API used
| Method | Path |
|---|---|
| GET | `/api/dashboard/summary` |
| GET | `/api/sales/daily`, `/api/sales/forecast?days=14`, `/api/sales/top-states`, `/api/sales/top-categories` |
| GET, POST | `/api/customers?q=&limit=` ; DELETE `/api/customers/{id}` |
| GET | `/api/orders?q=&state=&limit=` |
| GET | `/api/segments`, `/api/insights`, `/api/evaluation`, `/api/models/status` |
| POST | `/api/predictions/purchase` |

Response shapes are shown by the sample data in `src/data/mock.json` and in the backend's `/docs` page.

## Structure
- `src/App.jsx` sidebar and routes
- `src/pages/` one file per page
- `src/components/` shared Page, Charts, DataTable
- `src/api/client.js` all backend calls and the demo-data fallback
- `src/styles.css` all styling (light and dark)
