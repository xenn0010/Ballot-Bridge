"""
BallotBridge FastAPI Backend
Complete API for political data and civic engagement
"""

import os
from datetime import datetime
from typing import Optional, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import init_db, get_db, Candidate, Member, FaxRecord, UserQuery
from api_clients import FECClient, ProPublicaClient, SenateLDAClient, LOBBYING_ISSUE_CODES
from fax_service import fax_representative, get_fax_status, estimate_cost, get_representative_fax

from dotenv import load_dotenv
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup"""
    init_db()
    yield


app = FastAPI(
    title="BallotBridge API",
    description="Political intelligence platform: campaign finance, voting records, lobbying data, and fax-to-Congress",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models
class CandidateSearchResult(BaseModel):
    candidate_id: str
    name: str
    party: Optional[str]
    state: Optional[str]
    district: Optional[str]
    office: Optional[str]
    office_full: Optional[str]
    election_years: List[int] = []
    incumbent: bool = False


class CandidateTotals(BaseModel):
    candidate_id: str
    name: str
    cycle: int
    party: Optional[str]
    receipts: float = 0
    disbursements: float = 0
    cash_on_hand: float = 0
    individual_contributions: float = 0
    pac_contributions: float = 0


class Contribution(BaseModel):
    contributor_name: str
    amount: float
    date: Optional[str]
    employer: Optional[str]
    occupation: Optional[str]
    city: Optional[str]
    state: Optional[str]


class MemberInfo(BaseModel):
    id: str
    name: str
    party: Optional[str]
    state: Optional[str]
    district: Optional[str]
    chamber: Optional[str]
    phone: Optional[str]
    fax: Optional[str]
    votes_with_party_pct: Optional[float]


class VoteRecord(BaseModel):
    congress: int
    roll_call: int
    chamber: str
    date: str
    question: str
    result: str
    position: str
    bill_id: Optional[str]
    bill_title: Optional[str]


class LobbyingFiling(BaseModel):
    filing_id: str
    filing_year: int
    registrant_name: Optional[str]
    client_name: Optional[str]
    income: Optional[float]
    issues: List[str] = []


class FaxRequest(BaseModel):
    bioguide_id: str
    subject: str
    message: str = Field(..., min_length=10, max_length=5000)
    sender_name: str
    sender_email: Optional[str] = None
    sender_address: Optional[str] = None
    sender_city: Optional[str] = None
    sender_state: Optional[str] = None
    sender_zip: Optional[str] = None
    sender_phone: Optional[str] = None
    user_id: Optional[str] = None


class FaxResponse(BaseModel):
    success: bool
    fax_id: Optional[str]
    status: str
    recipient_name: str
    recipient_fax: Optional[str]
    error: Optional[str]
    cost: Optional[float]


# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


# ============ CANDIDATE ENDPOINTS ============

@app.get("/api/candidates/search", response_model=dict)
async def search_candidates(
    q: str = Query(..., description="Search query"),
    limit: int = Query(20, ge=1, le=100),
    office: Optional[str] = Query(None, description="P, S, or H"),
    state: Optional[str] = Query(None, description="State code"),
    party: Optional[str] = Query(None, description="Party code"),
    cycle: Optional[int] = Query(None, description="Election cycle year"),
    db: Session = Depends(get_db)
):
    """Search for federal candidates"""
    try:
        client = FECClient()
        result = await client.search_candidates(
            query=q,
            limit=limit,
            office=office,
            state=state,
            party=party,
            cycle=cycle
        )

        # Log query
        db.add(UserQuery(
            user_id="api",
            platform="api",
            query_type="candidate_search",
            query_text=q,
            query_params={"office": office, "state": state, "party": party}
        ))
        db.commit()

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/candidates/{candidate_id}/totals", response_model=Optional[CandidateTotals])
async def get_candidate_totals(
    candidate_id: str,
    cycle: int = Query(2024, description="Election cycle year")
):
    """Get candidate financial totals"""
    try:
        client = FECClient()
        result = await client.get_candidate_totals(candidate_id, cycle)
        if not result:
            raise HTTPException(status_code=404, detail="No financial data found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/candidates/{candidate_id}/contributions", response_model=dict)
async def get_contributions(
    candidate_id: str,
    limit: int = Query(50, ge=1, le=200),
    cycle: int = Query(2024),
    employer: Optional[str] = None,
    min_amount: Optional[float] = None
):
    """Get individual contributions to a candidate"""
    try:
        client = FECClient()
        return await client.get_contributions(
            candidate_id=candidate_id,
            limit=limit,
            cycle=cycle,
            employer=employer,
            min_amount=min_amount
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/candidates/{candidate_id}/pac", response_model=dict)
async def get_pac_contributions(
    candidate_id: str,
    limit: int = Query(50, ge=1, le=200),
    cycle: int = Query(2024)
):
    """Get PAC contributions to a candidate"""
    try:
        client = FECClient()
        return await client.get_pac_contributions(
            candidate_id=candidate_id,
            limit=limit,
            cycle=cycle
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ MEMBER ENDPOINTS ============

@app.get("/api/members", response_model=List[dict])
async def get_members(
    congress: int = Query(118, description="Congress number"),
    chamber: str = Query("senate", description="house or senate")
):
    """Get list of Congress members"""
    try:
        client = ProPublicaClient()
        return await client.get_members(congress=congress, chamber=chamber)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/members/{member_id}", response_model=dict)
async def get_member(member_id: str):
    """Get member details"""
    try:
        client = ProPublicaClient()
        return await client.get_member(member_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/members/{member_id}/votes", response_model=List[dict])
async def get_member_votes(
    member_id: str,
    offset: int = Query(0, ge=0)
):
    """Get member's voting record"""
    try:
        client = ProPublicaClient()
        return await client.get_member_votes(member_id, offset)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/votes/recent", response_model=List[dict])
async def get_recent_votes(
    chamber: str = Query("house", description="house or senate"),
    offset: int = Query(0, ge=0)
):
    """Get recent votes in Congress"""
    try:
        client = ProPublicaClient()
        return await client.get_recent_votes(chamber, offset)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ LOBBYING ENDPOINTS ============

@app.get("/api/lobbying/search", response_model=dict)
async def search_lobbying(
    client_name: Optional[str] = None,
    registrant_name: Optional[str] = None,
    filing_year: Optional[int] = None,
    issue_code: Optional[str] = None,
    limit: int = Query(25, ge=1, le=100),
    page: int = Query(1, ge=1)
):
    """Search lobbying disclosure filings"""
    try:
        client = SenateLDAClient()
        return await client.search_filings(
            client_name=client_name,
            registrant_name=registrant_name,
            filing_year=filing_year,
            issue_code=issue_code,
            limit=limit,
            page=page
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/lobbying/issues", response_model=dict)
async def get_lobbying_issue_codes():
    """Get list of lobbying issue codes"""
    return LOBBYING_ISSUE_CODES


# ============ FAX ENDPOINTS ============

@app.get("/api/fax/lookup/{bioguide_id}")
async def lookup_representative_fax(bioguide_id: str):
    """Look up representative's fax number"""
    try:
        rep = await get_representative_fax(bioguide_id)
        return {
            "bioguide_id": rep.bioguide_id,
            "name": rep.name,
            "party": rep.party,
            "state": rep.state,
            "district": rep.district,
            "chamber": rep.chamber,
            "phone": rep.phone,
            "fax": rep.fax,
            "office": rep.office,
            "contact_form": rep.contact_form
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/fax/send", response_model=FaxResponse)
async def send_fax_to_representative(
    request: FaxRequest,
    db: Session = Depends(get_db)
):
    """Send a fax to a representative"""
    try:
        result = await fax_representative(
            bioguide_id=request.bioguide_id,
            subject=request.subject,
            message=request.message,
            sender_name=request.sender_name,
            sender_email=request.sender_email,
            sender_address=request.sender_address,
            sender_city=request.sender_city,
            sender_state=request.sender_state,
            sender_zip=request.sender_zip,
            sender_phone=request.sender_phone
        )

        # Record fax in database
        fax_record = FaxRecord(
            fax_id=result.get("fax_id"),
            user_id=request.user_id or "anonymous",
            recipient_bioguide_id=request.bioguide_id,
            recipient_name=result.get("recipient", {}).get("name"),
            recipient_fax=result.get("recipient", {}).get("fax"),
            subject=request.subject,
            message=request.message,
            sender_name=request.sender_name,
            sender_email=request.sender_email,
            sender_address=request.sender_address,
            sender_city=request.sender_city,
            sender_state=request.sender_state,
            sender_zip=request.sender_zip,
            status=result.get("status", "pending"),
            pages=result.get("pages"),
            cost=result.get("cost"),
            error_message=result.get("error"),
            sent_at=datetime.utcnow() if result.get("success") else None
        )
        db.add(fax_record)
        db.commit()

        return FaxResponse(
            success=result.get("success", False),
            fax_id=result.get("fax_id"),
            status=result.get("status", "unknown"),
            recipient_name=result.get("recipient", {}).get("name", ""),
            recipient_fax=result.get("recipient", {}).get("fax"),
            error=result.get("error"),
            cost=result.get("cost")
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fax/status/{fax_id}")
async def check_fax_status(fax_id: str, db: Session = Depends(get_db)):
    """Check fax delivery status"""
    try:
        status = await get_fax_status(fax_id)

        # Update database record
        fax_record = db.query(FaxRecord).filter(FaxRecord.fax_id == fax_id).first()
        if fax_record:
            fax_record.status = status.get("status", fax_record.status)
            if status.get("completed_at"):
                fax_record.completed_at = datetime.fromisoformat(status["completed_at"].replace("Z", "+00:00"))
            db.commit()

        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fax/estimate")
async def estimate_fax_cost(pages: int = Query(1, ge=1, le=50)):
    """Estimate fax cost"""
    return estimate_cost(pages)


@app.get("/api/fax/history")
async def get_fax_history(
    user_id: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Get fax sending history"""
    query = db.query(FaxRecord)
    if user_id:
        query = query.filter(FaxRecord.user_id == user_id)
    records = query.order_by(FaxRecord.created_at.desc()).limit(limit).all()

    return [{
        "id": r.id,
        "fax_id": r.fax_id,
        "recipient_name": r.recipient_name,
        "recipient_fax": r.recipient_fax,
        "subject": r.subject,
        "status": r.status,
        "cost": r.cost,
        "sent_at": r.sent_at.isoformat() if r.sent_at else None,
        "created_at": r.created_at.isoformat()
    } for r in records]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
