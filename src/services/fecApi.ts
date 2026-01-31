// FEC API Service for real-time campaign finance data

const FEC_API_KEY = 'oveATY2oLaz5AmzDE1x0zOJcIv1fYtJWgLL1DA9u';
const FEC_BASE_URL = 'https://api.open.fec.gov/v1';

export interface CandidateFinance {
    candidateId: string;
    name: string;
    party: string;
    totalRaised: number;
    totalSpent: number;
    cashOnHand: number;
    individualContributions: number;
    pacContributions: number;
    smallDonorPercentage: number;
    averageDonation: number;
    cycle: number;
}

export interface DonorInfo {
    name: string;
    amount: number;
    employer: string;
    occupation: string;
    city: string;
    state: string;
    date: string;
}

export interface PACContribution {
    committeeName: string;
    committeeId: string;
    amount: number;
    date: string;
    industry?: string;
}

export interface FundingTies {
    topIndustries: { name: string; amount: number; percentage: number }[];
    topEmployers: { name: string; amount: number; count: number }[];
    pacBreakdown: { type: string; amount: number; percentage: number }[];
    geographicBreakdown: { state: string; amount: number; percentage: number }[];
}

export interface OutcomePrediction {
    winProbability: number;
    fundingAdvantage: number;
    incumbentAdvantage: boolean;
    grassrootsStrength: number;
    factors: { factor: string; impact: 'positive' | 'negative' | 'neutral'; description: string }[];
}

class FECApiService {
    private async request<T>(endpoint: string, params: Record<string, string | number | boolean> = {}): Promise<T> {
        const url = new URL(`${FEC_BASE_URL}${endpoint}`);
        url.searchParams.set('api_key', FEC_API_KEY);

        for (const [key, value] of Object.entries(params)) {
            if (value !== undefined && value !== null) {
                url.searchParams.set(key, String(value));
            }
        }

        const response = await fetch(url.toString());
        if (!response.ok) {
            throw new Error(`FEC API error: ${response.status}`);
        }
        return response.json();
    }

    async getCandidateFinance(candidateId: string, cycle: number = 2024): Promise<CandidateFinance | null> {
        try {
            const data = await this.request<{ results: any[] }>('/candidates/totals/', {
                candidate_id: candidateId,
                cycle,
                per_page: 1
            });

            if (data.results.length === 0) return null;

            const t = data.results[0];
            const individualTotal = t.individual_contributions || 0;
            const itemized = t.individual_itemized_contributions || 0;
            const unitemized = t.individual_unitemized_contributions || 0;

            return {
                candidateId: t.candidate_id,
                name: t.name,
                party: t.party,
                totalRaised: t.receipts || 0,
                totalSpent: t.disbursements || 0,
                cashOnHand: parseFloat(t.cash_on_hand_end_period) || 0,
                individualContributions: individualTotal,
                pacContributions: t.other_political_committee_contributions || 0,
                smallDonorPercentage: individualTotal > 0 ? (unitemized / individualTotal) * 100 : 0,
                averageDonation: itemized > 0 ? individualTotal / (itemized / 200) : 0,
                cycle
            };
        } catch (error) {
            console.error('Error fetching candidate finance:', error);
            return null;
        }
    }

    async getTopDonors(candidateId: string, limit: number = 20, cycle: number = 2024): Promise<DonorInfo[]> {
        try {
            const data = await this.request<{ results: any[] }>('/schedules/schedule_a/', {
                candidate_id: candidateId,
                per_page: limit,
                sort: '-contribution_receipt_amount',
                two_year_transaction_period: cycle,
                is_individual: true
            });

            return data.results.map(c => ({
                name: c.contributor_name || 'Unknown',
                amount: c.contribution_receipt_amount || 0,
                employer: c.contributor_employer || '',
                occupation: c.contributor_occupation || '',
                city: c.contributor_city || '',
                state: c.contributor_state || '',
                date: c.contribution_receipt_date || ''
            }));
        } catch (error) {
            console.error('Error fetching donors:', error);
            return [];
        }
    }

    async getPACContributions(candidateId: string, limit: number = 20, cycle: number = 2024): Promise<PACContribution[]> {
        try {
            const data = await this.request<{ results: any[] }>('/schedules/schedule_a/', {
                candidate_id: candidateId,
                per_page: limit,
                sort: '-contribution_receipt_amount',
                two_year_transaction_period: cycle,
                contributor_type: 'committee'
            });

            return data.results.map(c => ({
                committeeName: c.committee?.name || c.contributor_name || 'Unknown',
                committeeId: c.committee_id || '',
                amount: c.contribution_receipt_amount || 0,
                date: c.contribution_receipt_date || '',
                industry: c.committee?.committee_type_full
            }));
        } catch (error) {
            console.error('Error fetching PAC contributions:', error);
            return [];
        }
    }

    async getFundingTies(candidateId: string, cycle: number = 2024): Promise<FundingTies> {
        try {
            const donors = await this.getTopDonors(candidateId, 100, cycle);
            const pacs = await this.getPACContributions(candidateId, 50, cycle);

            // Aggregate by employer
            const employerMap = new Map<string, { amount: number; count: number }>();
            for (const d of donors) {
                if (d.employer) {
                    const existing = employerMap.get(d.employer) || { amount: 0, count: 0 };
                    employerMap.set(d.employer, {
                        amount: existing.amount + d.amount,
                        count: existing.count + 1
                    });
                }
            }

            // Aggregate by state
            const stateMap = new Map<string, number>();
            for (const d of donors) {
                if (d.state) {
                    stateMap.set(d.state, (stateMap.get(d.state) || 0) + d.amount);
                }
            }

            // Industry categorization based on employer patterns
            const industries = this.categorizeByIndustry(donors);

            const totalDonorAmount = donors.reduce((sum, d) => sum + d.amount, 0);
            const totalPacAmount = pacs.reduce((sum, p) => sum + p.amount, 0);
            const totalStateAmount = Array.from(stateMap.values()).reduce((a, b) => a + b, 0);

            return {
                topIndustries: industries.slice(0, 5).map(i => ({
                    name: i.name,
                    amount: i.amount,
                    percentage: totalDonorAmount > 0 ? (i.amount / totalDonorAmount) * 100 : 0
                })),
                topEmployers: Array.from(employerMap.entries())
                    .sort((a, b) => b[1].amount - a[1].amount)
                    .slice(0, 5)
                    .map(([name, data]) => ({ name, amount: data.amount, count: data.count })),
                pacBreakdown: this.categorizePACs(pacs, totalPacAmount),
                geographicBreakdown: Array.from(stateMap.entries())
                    .sort((a, b) => b[1] - a[1])
                    .slice(0, 5)
                    .map(([state, amount]) => ({
                        state,
                        amount,
                        percentage: totalStateAmount > 0 ? (amount / totalStateAmount) * 100 : 0
                    }))
            };
        } catch (error) {
            console.error('Error analyzing funding ties:', error);
            return {
                topIndustries: [],
                topEmployers: [],
                pacBreakdown: [],
                geographicBreakdown: []
            };
        }
    }

    private categorizeByIndustry(donors: DonorInfo[]): { name: string; amount: number }[] {
        const industryPatterns: Record<string, string[]> = {
            'Technology': ['google', 'meta', 'apple', 'microsoft', 'amazon', 'salesforce', 'stripe', 'airbnb', 'uber', 'lyft', 'twitter', 'software', 'tech'],
            'Finance': ['bank', 'capital', 'investment', 'hedge', 'securities', 'goldman', 'morgan', 'wells fargo', 'jpmorgan', 'venture'],
            'Healthcare': ['hospital', 'medical', 'pharma', 'health', 'doctor', 'nurse', 'physician', 'clinic'],
            'Legal': ['law', 'attorney', 'legal', 'llp', 'counsel'],
            'Real Estate': ['real estate', 'property', 'developer', 'realty', 'housing'],
            'Education': ['university', 'college', 'school', 'professor', 'teacher', 'academic'],
            'Entertainment': ['entertainment', 'media', 'film', 'studio', 'music', 'actor', 'producer'],
            'Retired': ['retired', 'not employed'],
            'Government': ['government', 'federal', 'state', 'city', 'county', 'public']
        };

        const industryTotals = new Map<string, number>();

        for (const donor of donors) {
            const employerLower = (donor.employer || '').toLowerCase();
            const occupationLower = (donor.occupation || '').toLowerCase();
            const combined = `${employerLower} ${occupationLower}`;

            let matched = false;
            for (const [industry, patterns] of Object.entries(industryPatterns)) {
                if (patterns.some(p => combined.includes(p))) {
                    industryTotals.set(industry, (industryTotals.get(industry) || 0) + donor.amount);
                    matched = true;
                    break;
                }
            }
            if (!matched && donor.amount > 0) {
                industryTotals.set('Other', (industryTotals.get('Other') || 0) + donor.amount);
            }
        }

        return Array.from(industryTotals.entries())
            .sort((a, b) => b[1] - a[1])
            .map(([name, amount]) => ({ name, amount }));
    }

    private categorizePACs(pacs: PACContribution[], total: number): { type: string; amount: number; percentage: number }[] {
        const categories = new Map<string, number>();

        for (const pac of pacs) {
            const name = (pac.committeeName || '').toLowerCase();
            let category = 'Other PACs';

            if (name.includes('labor') || name.includes('union') || name.includes('workers')) {
                category = 'Labor Unions';
            } else if (name.includes('business') || name.includes('chamber') || name.includes('commerce')) {
                category = 'Business Groups';
            } else if (name.includes('democratic') || name.includes('dccc') || name.includes('dscc')) {
                category = 'Democratic Party';
            } else if (name.includes('republican') || name.includes('nrcc') || name.includes('nrsc')) {
                category = 'Republican Party';
            } else if (name.includes('leadership') || name.includes('pac')) {
                category = 'Leadership PACs';
            }

            categories.set(category, (categories.get(category) || 0) + pac.amount);
        }

        return Array.from(categories.entries())
            .sort((a, b) => b[1] - a[1])
            .map(([type, amount]) => ({
                type,
                amount,
                percentage: total > 0 ? (amount / total) * 100 : 0
            }));
    }

    predictOutcome(
        candidateFinance: CandidateFinance,
        opponentFinance: CandidateFinance | null,
        isIncumbent: boolean
    ): OutcomePrediction {
        const factors: OutcomePrediction['factors'] = [];
        let baseWinProbability = isIncumbent ? 65 : 35;

        // Funding advantage
        const fundingAdvantage = opponentFinance
            ? ((candidateFinance.totalRaised - opponentFinance.totalRaised) / Math.max(opponentFinance.totalRaised, 1)) * 100
            : 100;

        if (fundingAdvantage > 50) {
            baseWinProbability += 15;
            factors.push({
                factor: 'Funding Lead',
                impact: 'positive',
                description: `Raised ${fundingAdvantage.toFixed(0)}% more than opponent`
            });
        } else if (fundingAdvantage < -50) {
            baseWinProbability -= 15;
            factors.push({
                factor: 'Funding Deficit',
                impact: 'negative',
                description: `Opponent has significant funding advantage`
            });
        }

        // Grassroots strength (small donor percentage)
        const grassrootsStrength = candidateFinance.smallDonorPercentage;
        if (grassrootsStrength > 50) {
            baseWinProbability += 5;
            factors.push({
                factor: 'Strong Grassroots',
                impact: 'positive',
                description: `${grassrootsStrength.toFixed(0)}% from small donors indicates broad support`
            });
        }

        // Cash on hand
        if (candidateFinance.cashOnHand > 1000000) {
            factors.push({
                factor: 'Cash Reserves',
                impact: 'positive',
                description: `$${(candidateFinance.cashOnHand / 1000000).toFixed(1)}M available for final push`
            });
            baseWinProbability += 3;
        }

        // Incumbency
        if (isIncumbent) {
            factors.push({
                factor: 'Incumbent Advantage',
                impact: 'positive',
                description: 'Incumbents win 90%+ of House races historically'
            });
        } else {
            factors.push({
                factor: 'Challenger Disadvantage',
                impact: 'negative',
                description: 'Challengers face uphill battle against incumbents'
            });
        }

        // PAC vs Individual balance
        const pacRatio = candidateFinance.pacContributions / Math.max(candidateFinance.totalRaised, 1);
        if (pacRatio > 0.4) {
            factors.push({
                factor: 'High PAC Dependence',
                impact: 'neutral',
                description: `${(pacRatio * 100).toFixed(0)}% of funding from PACs may indicate establishment support`
            });
        }

        return {
            winProbability: Math.min(Math.max(baseWinProbability, 5), 95),
            fundingAdvantage,
            incumbentAdvantage: isIncumbent,
            grassrootsStrength,
            factors
        };
    }
}

export const fecApi = new FECApiService();
