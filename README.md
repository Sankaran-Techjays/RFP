# RFP Response Optimizer

An AI-powered system that helps businesses create winning proposals by analyzing RFP documents, simulating competitor behavior, and generating strategically optimized responses.

## Overview

When companies receive a Request for Proposal (RFP), they face a complex challenge: understanding evaluation criteria, estimating their competitive position, and crafting a proposal that maximizes their chances of winning. This system automates that entire workflow using AI.

### Key Features

- **Document Intelligence**: Upload PDF/DOCX RFPs and automatically extract scoring criteria, deadlines, and requirements
- **Fit Assessment**: Instant go/no-go indicator showing how well your company matches the RFP, with strengths, gaps, and recommendations
- **Company Profile Matching**: Analyze your company's strengths and gaps against each RFP criterion
- **Competitor Simulation**: AI-generated competitor profiles with predicted scores and threat levels
- **Strategic Optimization**: Three bid strategies (conservative/balanced/aggressive) with win probability calculations
- **Proposal Generation**: AI-written proposals customized to your chosen strategy
- **Multi-Format Export**: Export proposals as DOCX, PDF, or Markdown

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI, SQLAlchemy, Pydantic v2 |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| AI/LLM | Google Gemini API (`gemini-2.0-flash-lite`) |
| Database | SQLite (development), PostgreSQL (production) |
| Auth | JWT with bcrypt password hashing |

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- Google Gemini API key

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# Create database tables
python -c "from app.database import engine, Base; from app.models import *; Base.metadata.create_all(bind=engine)"

# Run server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The application will be available at `http://localhost:5173`

## Usage Workflow

### 1. Create Account & Company Profile

Register an account and set up your company profile with:
- Industry and specialization
- Key capabilities and certifications
- Service regions
- Years of experience

**Tip**: Use the "Load Demo Data" button to quickly populate a sample company profile.

### 2. Upload RFP Document

Upload a PDF or DOCX file containing the RFP. The system will:
- Parse document structure
- Extract issuer information and deadline
- Identify all scoring criteria with point allocations

### 3. Check Fit Assessment

At the top of the analysis page, the **Fit Assessment** card instantly shows:

| Fit Level | Score Range | Meaning |
|-----------|-------------|---------|
| **Good Fit** | 70-100% | Strong match, worth pursuing |
| **Partial Fit** | 50-69% | Some gaps, consider carefully |
| **Weak Fit** | 30-49% | Significant gaps, low win chance |
| **Poor Fit** | 0-29% | Industry mismatch, likely skip |

The card displays:
- Your score as percentage of maximum possible
- **Strengths** - Criteria where you score well (≥60%)
- **Gaps** - Criteria where you score poorly (≤40%)
- **Industry Match** indicator
- **Recommendation** - Actionable next steps

This helps you quickly decide whether to invest time in this RFP.

### 4. Review Extracted Criteria

The **Criteria** tab shows all identified evaluation criteria:
- Criterion name and description
- Maximum points available
- Your estimated score based on company profile
- Confidence level of the estimation
- Evidence from your company data

### 5. Analyze Competition

The **Competitors** tab shows 4 simulated competitor profiles:
- **Incumbent**: Current service provider
- **Aggressive Newcomer**: Low-cost competitor
- **Industry Giant**: Large established company
- **Specialist**: Niche domain expert

For each competitor, see:
- Predicted scores per criterion
- Overall threat level
- Estimated bid amount
- Exploitation strategies

### 6. Choose Strategy

The **Strategies** tab presents three options:

| Strategy | Description | When to Use |
|----------|-------------|-------------|
| **Conservative** | Lower risk, higher margins | When profit matters more than winning |
| **Balanced** | Recommended middle ground | Default choice for most situations |
| **Aggressive** | Maximize win probability | When winning this contract is critical |

Each shows:
- Projected total score
- Win probability percentage
- Which competitors you beat/lose to

### 7. Generate & Export Proposal

Click "Generate Proposal" with your chosen strategy. The AI creates:
- Executive Summary
- Company Background
- Technical Approach
- Financial Proposal
- Team & Resources
- References
- Why Choose Us

Edit sections as needed, then export as DOCX, PDF, or Markdown.

## Project Structure

```
RFP-POC/
├── backend/
│   ├── app/
│   │   ├── models/         # SQLAlchemy database models
│   │   ├── schemas/        # Pydantic validation schemas
│   │   ├── routers/        # FastAPI route handlers
│   │   ├── services/       # Business logic & AI services
│   │   └── main.py         # Application entry point
│   ├── tests/              # Pytest test suite
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/            # API client functions
│   │   ├── components/     # Reusable React components
│   │   ├── contexts/       # React Context providers
│   │   ├── pages/          # Route page components
│   │   └── types/          # TypeScript interfaces
│   └── package.json
└── docs/
    └── POC_OVERVIEW.md     # Detailed POC documentation
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Create new account
- `POST /api/v1/auth/login` - Login and receive JWT
- `GET /api/v1/auth/me` - Get current user

### Company
- `GET /api/v1/company` - Get company profile
- `POST /api/v1/company` - Create company profile
- `PUT /api/v1/company` - Update company profile
- `POST /api/v1/company/demo` - Load demo company data

### RFP Analysis
- `POST /api/v1/rfp/upload` - Upload RFP document
- `GET /api/v1/rfp` - List all RFP analyses
- `GET /api/v1/rfp/{id}` - Get single analysis
- `GET /api/v1/rfp/{id}/criteria` - Get extracted criteria
- `GET /api/v1/rfp/{id}/fit-assessment` - Get fit assessment (score, strengths, gaps)
- `GET /api/v1/rfp/{id}/competitors` - Get simulated competitors
- `GET /api/v1/rfp/{id}/strategies` - Get bid strategies
- `POST /api/v1/rfp/{id}/generate` - Generate proposal
- `GET /api/v1/rfp/{id}/export/{format}` - Export proposal (docx/pdf/md)

### Historical Proposals
- `GET /api/v1/proposals` - List historical proposals
- `POST /api/v1/proposals` - Create historical proposal
- `PUT /api/v1/proposals/{id}` - Update proposal
- `DELETE /api/v1/proposals/{id}` - Delete proposal

## Environment Variables

### Backend (.env)
```env
GEMINI_API_KEY=your_gemini_api_key
DATABASE_URL=sqlite:///./rfp.db  # or postgresql://...
SECRET_KEY=your_jwt_secret_key
```

### Frontend (.env)
```env
VITE_API_URL=http://localhost:8000
```

## Testing

```bash
cd backend
pytest tests/ -v
```

Tests cover:
- Authentication flows
- Document parsing
- Criteria extraction
- Company matching
- Competitor simulation
- Strategy generation
- Proposal generation
- Export functionality

## Known Limitations

- Currently supports English language RFPs only
- PDF extraction works best with text-based PDFs (not scanned images)
- Competitor simulation is AI-generated estimation, not real market data
- Win probability is a calculated estimate, not a guarantee

## Future Enhancements

- OCR support for scanned documents
- Real competitor database integration
- Historical win/loss analysis
- Collaborative editing for proposal teams
- Template library for common RFP types
- Email integration for RFP intake

## License

Proprietary - Techjays Internal Use

## Contributors

- Sankaran Rajendran
- Dharmaraj M (Chief AI Officer)
- Techjays Team
