"""
API Clients for external data sources
FEC, Congress.gov, ProPublica, Senate LDA
"""

import os
import httpx
from typing import Optional, List, Dict, Any

# API Keys
FEC_API_KEY = os.getenv("FEC_API_KEY")
CONGRESS_API_KEY = os.getenv("CONGRESS_API_KEY")
PROPUBLICA_API_KEY = os.getenv("PROPUBLICA_API_KEY")

# Base URLs
FEC_BASE_URL = "https://api.open.fec.gov/v1"
CONGRESS_BASE_URL = "https://api.congress.gov/v3"
PROPUBLICA_BASE_URL = "https://api.propublica.org/congress/v1"
SENATE_LDA_BASE_URL = "https://lda.senate.gov/api/v1"


class FECClient:
    """Federal Election Commission API client"""

    def __init__(self):
        if not FEC_API_KEY:
            raise ValueError("FEC_API_KEY environment variable required")
        self.api_key = FEC_API_KEY

    async def _request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict:
        params = params or {}
        params["api_key"] = self.api_key

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{FEC_BASE_URL}{endpoint}",
                params=params,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()

    async def search_candidates(
        self,
        query: str,
        limit: int = 20,
        office: Optional[str] = None,
        state: Optional[str] = None,
        party: Optional[str] = None,
        cycle: Optional[int] = None
    ) -> Dict:
        params = {
            "q": query,
            "per_page": limit,
            "sort": "-election_years"
        }
        if office:
            params["office"] = office
        if state:
            params["state"] = state
        if party:
            params["party"] = party
        if cycle:
            params["cycle"] = cycle

        data = await self._request("/candidates/search/", params)

        return {
            "results": [{
                "candidate_id": c["candidate_id"],
                "name": c["name"],
                "party": c["party"],
                "party_full": c.get("party_full"),
                "state": c["state"],
                "district": c.get("district"),
                "office": c["office"],
                "office_full": c.get("office_full"),
                "election_years": c.get("election_years", []),
                "incumbent": c.get("incumbent_challenge") == "I",
                "principal_committees": c.get("principal_committees", [])
            } for c in data.get("results", [])],
            "total": data.get("pagination", {}).get("count", 0)
        }

    async def get_candidate_totals(
        self,
        candidate_id: str,
        cycle: int = 2024
    ) -> Optional[Dict]:
        params = {
            "candidate_id": candidate_id,
            "cycle": cycle,
            "per_page": 1
        }
        data = await self._request("/candidates/totals/", params)

        if not data.get("results"):
            return None

        t = data["results"][0]
        return {
            "candidate_id": t["candidate_id"],
            "name": t["name"],
            "cycle": t["cycle"],
            "party": t["party"],
            "receipts": t.get("receipts", 0),
            "disbursements": t.get("disbursements", 0),
            "cash_on_hand": float(t.get("cash_on_hand_end_period") or 0),
            "debts_owed": float(t.get("debts_owed_by_committee") or 0),
            "individual_contributions": t.get("individual_contributions", 0),
            "pac_contributions": t.get("other_political_committee_contributions", 0),
            "coverage_start": t.get("coverage_start_date"),
            "coverage_end": t.get("coverage_end_date")
        }

    async def get_contributions(
        self,
        candidate_id: str,
        limit: int = 50,
        cycle: int = 2024,
        employer: Optional[str] = None,
        min_amount: Optional[float] = None
    ) -> Dict:
        params = {
            "candidate_id": candidate_id,
            "per_page": limit,
            "sort": "-contribution_receipt_amount",
            "two_year_transaction_period": cycle,
            "is_individual": True
        }
        if employer:
            params["contributor_employer"] = employer
        if min_amount:
            params["min_amount"] = min_amount

        data = await self._request("/schedules/schedule_a/", params)

        return {
            "results": [{
                "contributor_name": c["contributor_name"],
                "amount": c["contribution_receipt_amount"],
                "date": c["contribution_receipt_date"],
                "employer": c.get("contributor_employer"),
                "occupation": c.get("contributor_occupation"),
                "city": c.get("contributor_city"),
                "state": c.get("contributor_state"),
                "zip": c.get("contributor_zip")
            } for c in data.get("results", [])],
            "total_count": data.get("pagination", {}).get("count", 0)
        }

    async def get_pac_contributions(
        self,
        candidate_id: str,
        limit: int = 50,
        cycle: int = 2024
    ) -> Dict:
        params = {
            "candidate_id": candidate_id,
            "per_page": limit,
            "sort": "-contribution_receipt_amount",
            "two_year_transaction_period": cycle,
            "contributor_type": "committee"
        }
        data = await self._request("/schedules/schedule_a/", params)

        return {
            "results": [{
                "committee_name": c.get("committee", {}).get("name") or c["contributor_name"],
                "committee_id": c.get("committee_id"),
                "amount": c["contribution_receipt_amount"],
                "date": c["contribution_receipt_date"]
            } for c in data.get("results", [])],
            "total_count": data.get("pagination", {}).get("count", 0)
        }

    async def search_candidates_by_state(
        self,
        state: str,
        limit: int = 20,
        cycle: int = 2024
    ) -> Dict:
        """Search candidates by state only (for finding representatives)"""
        params = {
            "state": state,
            "per_page": limit,
            "sort": "-receipts",
            "cycle": cycle,
            "is_active_candidate": True
        }
        data = await self._request("/candidates/totals/", params)

        return {
            "results": [{
                "candidate_id": c["candidate_id"],
                "name": c["name"],
                "party": c["party"],
                "state": c.get("state"),
                "office": c.get("office"),
                "office_full": c.get("office_full"),
                "receipts": c.get("receipts", 0)
            } for c in data.get("results", [])],
            "total": data.get("pagination", {}).get("count", 0)
        }


class ProPublicaClient:
    """ProPublica Congress API client"""

    def __init__(self):
        if not PROPUBLICA_API_KEY:
            raise ValueError("PROPUBLICA_API_KEY environment variable required")
        self.api_key = PROPUBLICA_API_KEY

    async def _request(self, endpoint: str) -> Dict:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{PROPUBLICA_BASE_URL}{endpoint}",
                headers={"X-API-Key": self.api_key},
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()

    async def get_members(
        self,
        congress: int = 118,
        chamber: str = "senate"
    ) -> List[Dict]:
        data = await self._request(f"/{congress}/{chamber}/members.json")
        members = data.get("results", [{}])[0].get("members", [])

        return [{
            "id": m["id"],
            "name": f"{m['first_name']} {m['last_name']}",
            "party": m["party"],
            "state": m["state"],
            "district": m.get("district"),
            "in_office": m.get("in_office", True),
            "votes_with_party_pct": m.get("votes_with_party_pct"),
            "missed_votes_pct": m.get("missed_votes_pct"),
            "phone": m.get("phone"),
            "fax": m.get("fax"),
            "twitter": m.get("twitter_account"),
            "url": m.get("url")
        } for m in members]

    async def get_member(self, member_id: str) -> Dict:
        data = await self._request(f"/members/{member_id}.json")
        m = data.get("results", [{}])[0]
        current_role = m.get("roles", [{}])[0] if m.get("roles") else {}

        return {
            "id": m["id"],
            "name": f"{m['first_name']} {m['last_name']}",
            "party": m.get("current_party"),
            "state": current_role.get("state"),
            "district": current_role.get("district"),
            "chamber": current_role.get("chamber"),
            "in_office": m.get("in_office"),
            "phone": current_role.get("phone"),
            "fax": current_role.get("fax"),
            "twitter": m.get("twitter_account"),
            "facebook": m.get("facebook_account"),
            "url": m.get("url"),
            "contact_form": current_role.get("contact_form"),
            "votes_with_party_pct": current_role.get("votes_with_party_pct"),
            "missed_votes_pct": current_role.get("missed_votes_pct"),
            "bills_sponsored": current_role.get("bills_sponsored"),
            "bills_cosponsored": current_role.get("bills_cosponsored")
        }

    async def get_member_votes(
        self,
        member_id: str,
        offset: int = 0
    ) -> List[Dict]:
        data = await self._request(f"/members/{member_id}/votes.json?offset={offset}")
        votes = data.get("results", [{}])[0].get("votes", [])

        return [{
            "congress": v["congress"],
            "session": v["session"],
            "roll_call": v["roll_call"],
            "chamber": v["chamber"],
            "date": v["date"],
            "question": v["question"],
            "description": v.get("description"),
            "result": v["result"],
            "position": v["position"],
            "bill_id": v.get("bill", {}).get("bill_id"),
            "bill_number": v.get("bill", {}).get("number"),
            "bill_title": v.get("bill", {}).get("title")
        } for v in votes]

    async def get_recent_votes(
        self,
        chamber: str = "house",
        offset: int = 0
    ) -> List[Dict]:
        data = await self._request(f"/{chamber}/votes/recent.json?offset={offset}")
        votes = data.get("results", {}).get("votes", [])

        return [{
            "congress": v["congress"],
            "session": v["session"],
            "roll_call": v["roll_call"],
            "chamber": v["chamber"],
            "date": v["date"],
            "question": v["question"],
            "description": v.get("description"),
            "result": v["result"],
            "bill_id": v.get("bill", {}).get("bill_id"),
            "democratic": v.get("democratic"),
            "republican": v.get("republican"),
            "total": v.get("total")
        } for v in votes]


class SenateLDAClient:
    """Senate Lobbying Disclosure Act API client"""

    async def _request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{SENATE_LDA_BASE_URL}{endpoint}",
                params=params,
                headers={"Accept": "application/json"},
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()

    async def search_filings(
        self,
        client_name: Optional[str] = None,
        registrant_name: Optional[str] = None,
        filing_year: Optional[int] = None,
        issue_code: Optional[str] = None,
        limit: int = 25,
        page: int = 1
    ) -> Dict:
        params = {"page_size": limit, "page": page}

        if client_name:
            params["client_name"] = client_name
        if registrant_name:
            params["registrant_name"] = registrant_name
        if filing_year:
            params["filing_year"] = filing_year
        if issue_code:
            params["issue_code"] = issue_code

        data = await self._request("/filings/", params)

        return {
            "results": [{
                "filing_id": f["filing_uuid"],
                "filing_type": f["filing_type"],
                "filing_year": f["filing_year"],
                "filing_period": f["filing_period"],
                "registrant_name": f.get("registrant", {}).get("name"),
                "client_name": f.get("client", {}).get("name"),
                "income": f.get("income"),
                "expenses": f.get("expenses"),
                "issues": [a.get("general_issue_code_display") for a in f.get("lobbying_activities", [])],
                "lobbyists": [f"{l.get('lobbyist', {}).get('first_name', '')} {l.get('lobbyist', {}).get('last_name', '')}".strip()
                            for l in f.get("lobbyists", [])]
            } for f in data.get("results", [])],
            "count": data.get("count", 0),
            "next": data.get("next"),
            "previous": data.get("previous")
        }


# Issue codes for lobbying
LOBBYING_ISSUE_CODES = {
    "HCR": "Health Issues",
    "TAX": "Taxation/Internal Revenue Code",
    "DEF": "Defense",
    "ENV": "Environmental/Superfund",
    "FIN": "Financial Institutions/Investments/Securities",
    "ENG": "Energy/Nuclear",
    "TEC": "Telecommunications",
    "EDU": "Education",
    "IMM": "Immigration",
    "LBR": "Labor Issues/Antitrust/Workplace",
    "TRD": "Trade",
    "TRA": "Transportation",
    "BUD": "Budget/Appropriations",
    "AGR": "Agriculture",
    "HOM": "Homeland Security",
    "CPI": "Computer Industry",
    "COM": "Communications/Broadcasting/Radio/TV",
    "INS": "Insurance",
    "MED": "Media",
    "RES": "Real Estate/Land Use/Conservation"
}
