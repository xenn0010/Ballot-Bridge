# Ballot Bridge

A civic engagement platform that decodes political funding, lobbying influence, and voting records. Built to bring transparency to American politics from San Francisco to DC.

## What It Does

- **Campaign Finance Tracking** - See who funds any politician with data from the FEC
- **Lobbying Disclosure** - Search lobbying filings by company or industry via Senate LDA
- **Voting Records** - Track how members of Congress vote on legislation
- **Fax-to-Congress** - Send faxes directly to your representatives
- **AI-Powered Research** - Natural language queries about political data
- **Multilingual Support** - Available in 10 languages including Spanish, Chinese, Vietnamese, and Korean

## Architecture

```
Frontend (React/TypeScript/Vite)
    |
    v
Backend (FastAPI/Python)
    |
    +-- FEC API (campaign finance)
    +-- ProPublica API (voting records)
    +-- Senate LDA (lobbying data)
    +-- Fax Service
    +-- Telegram Bot
    +-- OpenClaw AI Agent
```

## Quick Start

### Frontend

```bash
npm install
npm run dev
```

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### Environment Variables

Create a `.env` file:

```
FEC_API_KEY=your_fec_api_key
PROPUBLICA_API_KEY=your_propublica_key
TELEGRAM_BOT_TOKEN=your_telegram_token
OPENAI_API_KEY=your_openai_key
FAX_API_KEY=your_fax_service_key
```

## API Endpoints

### Candidates
- `GET /api/candidates/search?q=name` - Search candidates
- `GET /api/candidates/{id}/totals` - Campaign finance totals
- `GET /api/candidates/{id}/contributions` - Individual donors
- `GET /api/candidates/{id}/pac` - PAC contributions

### Congress Members
- `GET /api/members` - List members
- `GET /api/members/{id}` - Member details
- `GET /api/members/{id}/votes` - Voting record

### Lobbying
- `GET /api/lobbying/search` - Search filings by client or issue

### Fax
- `POST /api/fax/send` - Send fax to representative
- `GET /api/fax/status/{id}` - Check delivery status

## Telegram Bot

The bot provides civic education and political research in multiple languages:

```
/start - Begin onboarding
/profile - View your saved preferences
/interests - Update policy interests
/learn - Quick civics lessons
```

Or ask natural language questions like:
- "Who funds Bernie Sanders?"
- "Show me Amazon's lobbying"
- "How does a bill become law?"

## Data Sources

- **FEC** - Federal Election Commission campaign finance data
- **ProPublica Congress API** - Voting records and bill tracking
- **Senate LDA** - Lobbying Disclosure Act filings

## License

MIT
