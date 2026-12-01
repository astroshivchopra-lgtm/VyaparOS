# VyaparOS — Team NUMPY
Voice-first business management prototype for Bharat. FastAPI, SQLite and a responsive vanilla JavaScript frontend. No API keys required.

## Docker
Run `docker compose up --build` from this folder, then open http://localhost:3000. Data persists in a named volume. No .env required.

## Windows local development
Run `python -m venv .venv`, then `.venv\Scripts\python.exe -m pip install -r requirements.txt`, then `.venv\Scripts\python.exe -m uvicorn app:app --port 3000`. Open http://localhost:3000.

## Demo
Use Chrome, grant microphone permission, choose Hindi or English, speak “Ramesh ko 2 kilo chawal aur 1 litre tel diya, 350 rupaye udhaar likh do”. Review transcript, interpret, confirm. Rice and oil stock decrease, invoice and customer ledger update. Text fallback is available. Browser speech recognition may use online services and is not guaranteed offline. Parser supports limited Hindi/Hinglish and English patterns; not an LLM. Spoken output is English. All sample data is fictional. No authentication; use only demo data. Do not expose real customer data publicly.

## Architecture
Browser speech recognition → editable transcript → deterministic intent parser → validated preview → atomic SQLite transaction → dashboard and speech synthesis. Manual operations use the same backend. Supplier networks, storefront, forecasting, advanced multilingual AI, authentication and cloud integrations are future work. No external payment execution.

## Testing
Run `python -m unittest test_app` (requires installed dependencies). Docker and real microphone must be verified on the target machine.

## V2 interface
Includes a persistent light/dark preference, seven-day sales chart (actual recorded sales), searchable inventory, invoice and customer tables, CSV exports for inventory and customer balances, and a listening-state animation (not measured audio amplitude). Print invoices using the browser's Save as PDF option. No new dependencies or database migration.

## V3 changes
Redesigned workspace, live sales dashboard and action centre, session-only voice history, billing estimate, invoice sharing via WhatsApp, and Hindi navigation labels (not full interface translation). Invoice sharing opens an external service only on request. No new dependencies. Demo data remains the original fictional seed; no automatic transaction generation.
