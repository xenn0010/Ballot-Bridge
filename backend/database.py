"""
SQLite Database for BallotBridge
Stores cached political data, user queries, and fax history
"""

import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, ForeignKey, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ballotbridge.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Candidate(Base):
    """Federal candidates from FEC data"""
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(String(20), unique=True, index=True)
    name = Column(String(255), index=True)
    party = Column(String(50))
    state = Column(String(2), index=True)
    district = Column(String(10))
    office = Column(String(1))  # P, S, H
    office_full = Column(String(50))
    incumbent = Column(Boolean, default=False)
    election_years = Column(JSON)
    principal_committee_id = Column(String(20))
    principal_committee_name = Column(String(255))

    # Financial totals (cached)
    total_receipts = Column(Float, default=0)
    total_disbursements = Column(Float, default=0)
    cash_on_hand = Column(Float, default=0)
    individual_contributions = Column(Float, default=0)
    pac_contributions = Column(Float, default=0)
    last_cycle = Column(Integer)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    contributions = relationship("Contribution", back_populates="candidate")


class Contribution(Base):
    """Individual contributions to candidates"""
    __tablename__ = "contributions"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(String(20), ForeignKey("candidates.candidate_id"), index=True)
    contributor_name = Column(String(255), index=True)
    amount = Column(Float)
    date = Column(String(20))
    employer = Column(String(255), index=True)
    occupation = Column(String(255))
    city = Column(String(100))
    state = Column(String(2))
    zip_code = Column(String(10))
    cycle = Column(Integer, index=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="contributions")


class Member(Base):
    """Members of Congress"""
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    bioguide_id = Column(String(20), unique=True, index=True)
    name = Column(String(255), index=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    party = Column(String(50))
    state = Column(String(2), index=True)
    district = Column(String(10))
    chamber = Column(String(10))  # house, senate
    in_office = Column(Boolean, default=True)
    phone = Column(String(20))
    fax = Column(String(20))
    twitter = Column(String(50))
    facebook = Column(String(100))
    url = Column(String(255))
    contact_form = Column(String(255))

    # Voting stats
    votes_with_party_pct = Column(Float)
    missed_votes_pct = Column(Float)

    # Link to FEC candidate ID
    fec_candidate_id = Column(String(20))

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    votes = relationship("Vote", back_populates="member")


class Vote(Base):
    """Voting records for members"""
    __tablename__ = "votes"

    id = Column(Integer, primary_key=True, index=True)
    bioguide_id = Column(String(20), ForeignKey("members.bioguide_id"), index=True)
    congress = Column(Integer)
    session = Column(Integer)
    roll_call = Column(Integer)
    chamber = Column(String(10))
    date = Column(String(20), index=True)
    question = Column(Text)
    description = Column(Text)
    result = Column(String(50))
    position = Column(String(20))  # Yes, No, Not Voting, Present
    bill_id = Column(String(50))
    bill_number = Column(String(20))
    bill_title = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)

    member = relationship("Member", back_populates="votes")


class Bill(Base):
    """Legislation tracked"""
    __tablename__ = "bills"

    id = Column(Integer, primary_key=True, index=True)
    bill_id = Column(String(50), unique=True, index=True)
    congress = Column(Integer, index=True)
    bill_type = Column(String(10))
    number = Column(Integer)
    title = Column(Text)
    short_title = Column(String(500))
    sponsor_id = Column(String(20), index=True)
    sponsor_name = Column(String(255))
    sponsor_party = Column(String(50))
    sponsor_state = Column(String(2))
    introduced_date = Column(String(20))
    latest_action = Column(Text)
    latest_action_date = Column(String(20))
    active = Column(Boolean, default=False)
    enacted = Column(Boolean, default=False)
    vetoed = Column(Boolean, default=False)
    primary_subject = Column(String(255), index=True)
    summary = Column(Text)
    cosponsors_count = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class LobbyingFiling(Base):
    """Lobbying disclosure filings"""
    __tablename__ = "lobbying_filings"

    id = Column(Integer, primary_key=True, index=True)
    filing_id = Column(String(100), unique=True, index=True)
    filing_type = Column(String(10))
    filing_year = Column(Integer, index=True)
    filing_period = Column(String(20))
    registrant_name = Column(String(255), index=True)
    registrant_id = Column(Integer)
    client_name = Column(String(255), index=True)
    client_id = Column(Integer)
    income = Column(Float)
    expenses = Column(Float)
    issues = Column(JSON)  # List of issue codes lobbied on
    lobbyists = Column(JSON)  # List of lobbyist names

    created_at = Column(DateTime, default=datetime.utcnow)


class FaxRecord(Base):
    """Fax sending history"""
    __tablename__ = "fax_records"

    id = Column(Integer, primary_key=True, index=True)
    fax_id = Column(String(100), unique=True, index=True)
    user_id = Column(String(100), index=True)  # Telegram user ID or other identifier
    recipient_bioguide_id = Column(String(20), index=True)
    recipient_name = Column(String(255))
    recipient_fax = Column(String(20))
    subject = Column(String(255))
    message = Column(Text)
    sender_name = Column(String(255))
    sender_email = Column(String(255))
    sender_address = Column(String(255))
    sender_city = Column(String(100))
    sender_state = Column(String(2))
    sender_zip = Column(String(10))
    status = Column(String(50), default="pending")  # pending, sent, delivered, failed
    pages = Column(Integer)
    cost = Column(Float)
    error_message = Column(Text)
    sent_at = Column(DateTime)
    completed_at = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ContactMessage(Base):
    """Contact messages sent to candidates/representatives"""
    __tablename__ = "contact_messages"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String(100), unique=True, index=True)
    user_id = Column(String(100), index=True)
    recipient_name = Column(String(255), index=True)
    recipient_email = Column(String(255))
    recipient_fax = Column(String(20))
    method = Column(String(20))  # email, fax
    subject = Column(String(500))
    message = Column(Text)
    sender_name = Column(String(255))
    sender_email = Column(String(255))
    sender_address = Column(String(500))
    status = Column(String(50), default="pending")  # pending, sent, delivered, failed, queued
    delivery_provider = Column(String(50))  # smtp, resend, fax_api, simulated
    external_id = Column(String(255))  # ID from email/fax provider
    error_message = Column(Text)
    sent_at = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class UserQuery(Base):
    """Track user queries for analytics"""
    __tablename__ = "user_queries"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), index=True)
    platform = Column(String(20))  # telegram, web, api
    query_type = Column(String(50))  # candidate_search, contributions, votes, etc.
    query_text = Column(Text)
    query_params = Column(JSON)
    response_summary = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)


class UserProfile(Base):
    """User profiles for personalized recommendations"""
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), unique=True, index=True)
    platform = Column(String(20))

    # Basic info
    name = Column(String(255))
    language = Column(String(10), default="en")  # en, es, zh, vi, tl, ko, etc.
    state = Column(String(2))
    zip_code = Column(String(10))
    congressional_district = Column(String(10))

    # Interests and priorities (JSON arrays)
    policy_interests = Column(JSON)  # healthcare, environment, economy, etc.
    top_issues = Column(JSON)  # ranked list of issues that matter most

    # Political profile (discovered through conversation)
    party_lean = Column(String(50))  # discovered, not asked directly
    voting_history = Column(JSON)  # elections they've voted in

    # Education progress
    onboarding_complete = Column(Boolean, default=False)
    education_topics_completed = Column(JSON)  # list of topics they've learned
    quiz_scores = Column(JSON)  # track learning progress

    # Engagement
    representatives_contacted = Column(JSON)  # bioguide IDs
    candidates_followed = Column(JSON)  # candidate IDs they track
    bills_tracked = Column(JSON)  # bills they want updates on

    # Conversation state
    conversation_history = Column(JSON)  # recent context for continuity
    pending_question = Column(String(100))  # current onboarding question
    last_interaction = Column(DateTime)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully")
