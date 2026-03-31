# RFP Response Optimizer

## Tech Stack
- Backend: FastAPI + SQLAlchemy + Pydantic v2
- Frontend: React 18 + TypeScript + Vite + Tailwind + React Query
- Database: SQLite (dev) / PostgreSQL (prod)
- LLM: Google Gemini API

## Commands
- Backend: `cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8001`
- Frontend: `cd frontend && npm run dev` (runs on port 3000)
- Create tables: `cd backend && python -c "from app.database import engine, Base; from app.models import *; Base.metadata.create_all(bind=engine)"`
- Recreate tables: `cd backend && python -c "from app.database import engine, Base; from app.models import *; Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)"`

## Gotchas
- SQLite doesn't support PostgreSQL ARRAY/JSONB - use custom types in `app/models/types.py` (GUID, JSONType, ArrayType)
- Vite uses `verbatimModuleSyntax: true` - must use `import type` for type-only imports
- Gemini model `gemini-2.0-flash-lite` is deprecated - use `gemini-2.0-flash`
- Pydantic v2: use `model_config = {"env_file": ".env"}` not `class Config`
- SQLAlchemy `metadata` is reserved - use `company_metadata` for custom metadata columns
- CORS: Frontend runs on port 3000 - backend uses `allow_origins=["*"]`
- RFP processing runs in background task in `routers/rfp.py:process_rfp_background()` - includes parsing, criteria extraction, company matching, competitor simulation
- Frontend sends `strategy`, backend schema accepts both `strategy` and `strategy_type` for compatibility
- PDF export uses `reportlab` (not `weasyprint`) - weasyprint requires GTK on Windows
- Blob downloads: use native `fetch()` not axios - axios with JSON content-type header breaks blob responseType
- File exports: use `Response` (not `FileResponse`) with simple `Content-Disposition: attachment; filename="file.ext"` - FileResponse uses RFC 5987 encoding that breaks Chrome; CORS needs `expose_headers=["Content-Disposition"]`
- ArrayType/JSONType mutation: SQLAlchemy doesn't detect in-place list/dict mutations - always create a new copy with `list(...)` or `copy.deepcopy(...)` before modifying and calling `setattr()`
- Windows Bash: use `//F` not `/F` for taskkill flags in Git Bash (forward slashes get mangled)
- SQLite schema changes: `Base.metadata.create_all()` only creates missing tables, not columns. Adding a column to a model requires `ALTER TABLE` on existing DB, plus `UPDATE ... SET col = default WHERE col IS NULL` to backfill NULLs — otherwise Pydantic validation fails on `None` values for non-optional fields
- RFP detail API: status field is `status` (not `analysis_status`) in the response JSON
- Re-evaluation (`reevaluate_rfp_background`) deletes competitors filtered by `is_manual == False` before regenerating — manual competitors (is_manual=True) are preserved

## Testing
- Test RFP: `test_rfp.docx` in project root
- Demo company: Click "Load Demo Data" on Company Profile page
- Full flow: Register → Company Profile → Upload RFP → View Criteria/Competitors/Strategies → Generate Proposal → Export
- Gap questions flow: Questions tab → Generate → Answer → Extract items → Confirm to profile → Analyze sufficiency → Re-evaluate RFP
- Gap question services: `backend/app/services/gap_question_service.py` - generation, extraction, profile saving, sufficiency analysis
- Backend tests: each test file overrides `app.dependency_overrides[get_db]` at module level — tests pass in isolation (`pytest tests/test_X.py`) but fail when run together (`pytest tests/`). This is a known architectural issue

## Project Structure
- Backend models: `backend/app/models/` - SQLAlchemy models with cross-DB type support
- Backend schemas: `backend/app/schemas/` - Pydantic schemas (must match model fields)
- Backend services: `backend/app/services/` - Business logic (LLM, parsing, scoring)
- Frontend types: `frontend/src/types/index.ts` - TypeScript interfaces
- Frontend API: `frontend/src/api/` - API client functions
- CompanyProfile supports `?tab=` deep linking (basic, personnel, projects, case-studies) via `useSearchParams`
