# Prediction Market Demand Dashboard

This frontend consumes the FastAPI backend and renders only API-provided data.

## Local startup

1. Start the API:
   uvicorn backend.app.main:app --reload --port 8000
2. Start the frontend:
   npm install
   npm run dev
3. Open [http://localhost:3000](http://localhost:3000)

## Synthetic mode

All pages load data from the backend. The backend enforces synthetic-mode validation.
