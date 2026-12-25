# AstroAgent frontend

React + TypeScript + Vite client for the local AstroAgent API.

From this folder, install and build with:

```powershell
npm ci
npm run build
npm run dev
```

The default API base is `http://127.0.0.1:8000`. To override it, create `.env.local` from `.env.example` and set `VITE_API_BASE_URL`.
