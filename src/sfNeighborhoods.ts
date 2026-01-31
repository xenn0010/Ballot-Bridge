// SF Neighborhoods GeoJSON with Demographics & 2026 Candidates

export interface IssuePosition {
    issue: string;
    stance: 'strong_support' | 'support' | 'neutral' | 'oppose' | 'strong_oppose';
    details: string;
}

export interface Candidate {
    name: string;
    party: 'D' | 'R' | 'I' | 'G';
    incumbent?: boolean;
    fecId?: string;
    website?: string;
    keyIssues?: string[];
    positions?: IssuePosition[];
    whyVote?: string[];
    whyNot?: string[];
}

export interface PromiseRecord {
    politician: string;
    term: string;
    promises: {
        issue: string;
        promised: string;
        delivered: 'Yes' | 'Partial' | 'No' | 'In Progress';
        details: string;
    }[];
}

export interface SFNeighborhood {
    id: number;
    name: string;
    congressionalDistrict: 11 | 12;
    supervisorDistrict: number;
    demographics: {
        population: number;
        medianAge: number;
        medianIncome: number;
        diversityIndex: number;
    };
    voting2024: {
        turnout: number;
        partyLean: string;
        topProp: string;
        registeredVoters: number;
    };
    activity: 'High' | 'Medium' | 'Low';
    coordinates: [number, number];
    keyIssues: string[];
}

// Translations for the dashboard
export const translations: Record<string, Record<string, string>> = {
    en: {
        neighborhoods: 'Neighborhoods',
        activeZones: 'Active Zones',
        avgTurnout: '2024 Avg Turnout',
        houseCandidates: 'House Candidates',
        electionDate: 'Election Date',
        neighborhoodActivity: 'NEIGHBORHOOD ACTIVITY',
        demographics: 'Demographics',
        population: 'Population',
        medianAge: 'Median Age',
        medianIncome: 'Median Income',
        voting2024: '2024 Voting',
        turnout: 'Turnout',
        partyLean: 'Party Lean',
        topProp: 'Top Prop',
        candidates2026: '2026 House Candidates',
        stateSenate: 'State Senate',
        promisesDelivered: 'Promises vs Delivered',
        searchNeighborhoods: 'Search neighborhoods...',
        district: 'District',
        keyIssues: 'Key Issues',
        selectLanguage: 'Select Language',
        back: 'Back',
        high: 'High',
        medium: 'Medium',
        low: 'Low',
        yes: 'Yes',
        no: 'No',
        partial: 'Partial',
        inProgress: 'In Progress'
    },
    zh: {
        neighborhoods: '社区',
        activeZones: '活跃区域',
        avgTurnout: '2024年平均投票率',
        houseCandidates: '众议院候选人',
        electionDate: '选举日期',
        neighborhoodActivity: '社区活动',
        demographics: '人口统计',
        population: '人口',
        medianAge: '中位年龄',
        medianIncome: '中位收入',
        voting2024: '2024年投票',
        turnout: '投票率',
        partyLean: '政党倾向',
        topProp: '热门提案',
        candidates2026: '2026年众议院候选人',
        stateSenate: '州参议院',
        promisesDelivered: '承诺与兑现',
        searchNeighborhoods: '搜索社区...',
        district: '选区',
        keyIssues: '关键议题',
        selectLanguage: '选择语言',
        back: '返回',
        high: '高',
        medium: '中',
        low: '低',
        yes: '是',
        no: '否',
        partial: '部分',
        inProgress: '进行中'
    },
    es: {
        neighborhoods: 'Vecindarios',
        activeZones: 'Zonas Activas',
        avgTurnout: 'Participacion 2024',
        houseCandidates: 'Candidatos',
        electionDate: 'Fecha Electoral',
        neighborhoodActivity: 'ACTIVIDAD DEL VECINDARIO',
        demographics: 'Demograficas',
        population: 'Poblacion',
        medianAge: 'Edad Media',
        medianIncome: 'Ingreso Medio',
        voting2024: 'Votacion 2024',
        turnout: 'Participacion',
        partyLean: 'Inclinacion',
        topProp: 'Prop Principal',
        candidates2026: 'Candidatos 2026',
        stateSenate: 'Senado Estatal',
        promisesDelivered: 'Promesas vs Cumplido',
        searchNeighborhoods: 'Buscar vecindarios...',
        district: 'Distrito',
        keyIssues: 'Temas Clave',
        selectLanguage: 'Seleccionar Idioma',
        back: 'Volver',
        high: 'Alto',
        medium: 'Medio',
        low: 'Bajo',
        yes: 'Si',
        no: 'No',
        partial: 'Parcial',
        inProgress: 'En Progreso'
    },
    ko: {
        neighborhoods: '지역',
        activeZones: '활성 지역',
        avgTurnout: '2024 평균 투표율',
        houseCandidates: '하원 후보',
        electionDate: '선거일',
        neighborhoodActivity: '지역 활동',
        demographics: '인구 통계',
        population: '인구',
        medianAge: '중간 연령',
        medianIncome: '중간 소득',
        voting2024: '2024년 투표',
        turnout: '투표율',
        partyLean: '정당 성향',
        topProp: '주요 법안',
        candidates2026: '2026년 하원 후보',
        stateSenate: '주 상원',
        promisesDelivered: '공약 이행',
        searchNeighborhoods: '지역 검색...',
        district: '선거구',
        keyIssues: '주요 이슈',
        selectLanguage: '언어 선택',
        back: '뒤로',
        high: '높음',
        medium: '보통',
        low: '낮음',
        yes: '예',
        no: '아니오',
        partial: '부분',
        inProgress: '진행중',
        whatMatters: '중요한 사안',
        selectIssues: '관심 사안 선택',
        yourMatch: '추천 후보',
        matchScore: '일치율',
        whyVote: '지지 이유',
        whyNot: '우려 사항',
        funding: '자금',
        totalRaised: '총 모금액',
        totalSpent: '총 지출',
        cashOnHand: '보유 현금',
        topDonors: '주요 기부자',
        pacMoney: 'PAC 자금',
        fundingTies: '자금 연결',
        likelyOutcome: '예상 결과',
        winProbability: '당선 확률',
        loadingData: '데이터 로딩 중...',
        noData: '데이터 없음'
    }
};

// Extended translations for new features
export const extendedTranslations: Record<string, Record<string, string>> = {
    en: {
        whatMatters: 'What Matters to You',
        selectIssues: 'Select the issues you care about',
        yourMatch: 'Your Best Match',
        matchScore: 'Match Score',
        whyVote: 'Why Vote For',
        whyNot: 'Concerns',
        funding: 'Funding',
        totalRaised: 'Total Raised',
        totalSpent: 'Total Spent',
        cashOnHand: 'Cash on Hand',
        topDonors: 'Top Donors',
        pacMoney: 'PAC Money',
        fundingTies: 'Funding Ties',
        likelyOutcome: 'Likely Outcome',
        winProbability: 'Win Probability',
        loadingData: 'Loading data...',
        noData: 'No data available',
        strongSupport: 'Strongly Supports',
        support: 'Supports',
        neutral: 'Neutral',
        oppose: 'Opposes',
        strongOppose: 'Strongly Opposes',
        fromSmallDonors: 'from small donors',
        fromPACs: 'from PACs',
        incumbentAdvantage: 'Incumbent Advantage',
        fundingAdvantage: 'Funding Advantage',
        grassrootsStrength: 'Grassroots Strength',
        industryTies: 'Industry Ties',
        topIndustries: 'Top Industries',
        geographicSupport: 'Geographic Support'
    },
    zh: {
        whatMatters: '您关心的议题',
        selectIssues: '选择您关心的议题',
        yourMatch: '最佳匹配',
        matchScore: '匹配度',
        whyVote: '支持理由',
        whyNot: '顾虑',
        funding: '资金',
        totalRaised: '总筹款',
        totalSpent: '总支出',
        cashOnHand: '现有资金',
        topDonors: '主要捐赠者',
        pacMoney: 'PAC资金',
        fundingTies: '资金关系',
        likelyOutcome: '预期结果',
        winProbability: '胜选概率',
        loadingData: '加载数据中...',
        noData: '无可用数据',
        strongSupport: '强烈支持',
        support: '支持',
        neutral: '中立',
        oppose: '反对',
        strongOppose: '强烈反对',
        fromSmallDonors: '来自小额捐赠者',
        fromPACs: '来自PAC',
        incumbentAdvantage: '现任优势',
        fundingAdvantage: '资金优势',
        grassrootsStrength: '草根实力',
        industryTies: '行业关系',
        topIndustries: '主要行业',
        geographicSupport: '地域支持'
    },
    es: {
        whatMatters: 'Lo que te importa',
        selectIssues: 'Selecciona los temas que te importan',
        yourMatch: 'Tu mejor opcion',
        matchScore: 'Puntuacion',
        whyVote: 'Por que votar',
        whyNot: 'Preocupaciones',
        funding: 'Financiacion',
        totalRaised: 'Total recaudado',
        totalSpent: 'Total gastado',
        cashOnHand: 'Efectivo disponible',
        topDonors: 'Principales donantes',
        pacMoney: 'Dinero PAC',
        fundingTies: 'Vinculos financieros',
        likelyOutcome: 'Resultado probable',
        winProbability: 'Probabilidad de ganar',
        loadingData: 'Cargando datos...',
        noData: 'Sin datos disponibles',
        strongSupport: 'Apoya fuertemente',
        support: 'Apoya',
        neutral: 'Neutral',
        oppose: 'Se opone',
        strongOppose: 'Se opone fuertemente',
        fromSmallDonors: 'de pequenos donantes',
        fromPACs: 'de PACs',
        incumbentAdvantage: 'Ventaja del titular',
        fundingAdvantage: 'Ventaja de financiacion',
        grassrootsStrength: 'Fuerza popular',
        industryTies: 'Vinculos industriales',
        topIndustries: 'Principales industrias',
        geographicSupport: 'Apoyo geografico'
    },
    ko: {
        whatMatters: '중요한 사안',
        selectIssues: '관심 사안 선택',
        yourMatch: '추천 후보',
        matchScore: '일치율',
        whyVote: '지지 이유',
        whyNot: '우려 사항',
        funding: '자금',
        totalRaised: '총 모금액',
        totalSpent: '총 지출',
        cashOnHand: '보유 현금',
        topDonors: '주요 기부자',
        pacMoney: 'PAC 자금',
        fundingTies: '자금 연결',
        likelyOutcome: '예상 결과',
        winProbability: '당선 확률',
        loadingData: '데이터 로딩 중...',
        noData: '데이터 없음',
        strongSupport: '강력 지지',
        support: '지지',
        neutral: '중립',
        oppose: '반대',
        strongOppose: '강력 반대',
        fromSmallDonors: '소액 기부자',
        fromPACs: 'PAC으로부터',
        incumbentAdvantage: '현직 우위',
        fundingAdvantage: '자금 우위',
        grassrootsStrength: '풀뿌리 지지',
        industryTies: '산업 관계',
        topIndustries: '주요 산업',
        geographicSupport: '지역 지지'
    }
};

// All available issues for matching
export const availableIssues = [
    'Healthcare',
    'Housing',
    'Climate',
    'Criminal Justice',
    'Economy',
    'Education',
    'Immigration',
    'LGBTQ Rights',
    'Gun Control',
    'Abortion Rights',
    'Transit',
    'Homelessness',
    'Public Safety',
    'Small Business',
    'Technology',
    'Workers Rights'
];

// 2026 Candidates by Congressional District - Real SF candidates
export const candidates2026: Record<number, { house: Candidate[]; stateSenate: Candidate[] }> = {
    11: {
        house: [
            {
                name: 'Nancy Pelosi',
                party: 'D',
                incumbent: true,
                fecId: 'H6CA05245',
                keyIssues: ['Healthcare', 'Climate', 'Economy'],
                positions: [
                    { issue: 'Healthcare', stance: 'strong_support', details: 'Passed ACA, supports public option' },
                    { issue: 'Climate', stance: 'strong_support', details: 'Led passage of Inflation Reduction Act' },
                    { issue: 'Economy', stance: 'support', details: 'Pro-business moderate approach' },
                    { issue: 'Housing', stance: 'support', details: 'Supports federal housing investment' },
                    { issue: 'Abortion Rights', stance: 'strong_support', details: 'Lifelong advocate for reproductive rights' },
                    { issue: 'Gun Control', stance: 'strong_support', details: 'Led assault weapons ban efforts' },
                    { issue: 'Immigration', stance: 'support', details: 'Supports pathway to citizenship' },
                    { issue: 'LGBTQ Rights', stance: 'strong_support', details: 'Passed Equality Act in House' }
                ],
                whyVote: [
                    'Most powerful legislator in Democratic Party',
                    'Proven track record of passing major legislation',
                    'Strong relationships with national leaders',
                    'Effective fundraiser for Democratic candidates'
                ],
                whyNot: [
                    'Age and succession concerns (84 years old)',
                    'Significant wealth may disconnect from constituents',
                    'Corporate PAC funding raises conflict questions',
                    'Some progressives want more aggressive policy positions'
                ]
            },
            {
                name: 'Shahid Buttar',
                party: 'D',
                keyIssues: ['Housing', 'Medicare for All', 'Criminal Justice'],
                positions: [
                    { issue: 'Healthcare', stance: 'strong_support', details: 'Medicare for All, eliminate private insurance' },
                    { issue: 'Housing', stance: 'strong_support', details: 'Rent control, public housing expansion' },
                    { issue: 'Criminal Justice', stance: 'strong_support', details: 'Abolish ICE, defund police' },
                    { issue: 'Climate', stance: 'strong_support', details: 'Green New Deal supporter' },
                    { issue: 'Economy', stance: 'support', details: 'Progressive taxation, wealth redistribution' },
                    { issue: 'Workers Rights', stance: 'strong_support', details: 'Pro-union, $25 minimum wage' }
                ],
                whyVote: [
                    'Progressive policies on housing and healthcare',
                    'Grassroots campaign, no corporate PAC money',
                    'Focus on local SF issues',
                    'Represents generational change'
                ],
                whyNot: [
                    'No legislative experience',
                    'Lost to Pelosi multiple times',
                    'Some positions considered too radical',
                    'Limited fundraising capacity'
                ]
            },
        ],
        stateSenate: [
            {
                name: 'Scott Wiener',
                party: 'D',
                incumbent: true,
                keyIssues: ['Housing', 'Transit', 'LGBTQ Rights'],
                positions: [
                    { issue: 'Housing', stance: 'strong_support', details: 'Author of SB 35, SB 50 for housing production' },
                    { issue: 'Transit', stance: 'strong_support', details: 'BART expansion, transit funding advocate' },
                    { issue: 'LGBTQ Rights', stance: 'strong_support', details: 'Leading LGBTQ legislator in California' },
                    { issue: 'Climate', stance: 'support', details: 'Clean energy and EV legislation' },
                    { issue: 'Criminal Justice', stance: 'support', details: 'Reform-minded but moderate approach' }
                ],
                whyVote: [
                    'Most productive legislator in CA Senate',
                    'Strong housing and transit record',
                    'Effective at building coalitions',
                    'National leader on LGBTQ issues'
                ],
                whyNot: [
                    'Some housing bills opposed by tenant advocates',
                    'Seen as too developer-friendly by some',
                    'YIMBY approach controversial in some neighborhoods'
                ]
            },
        ],
    },
    12: {
        house: [
            {
                name: 'Lateefah Simon',
                party: 'D',
                incumbent: true,
                fecId: 'H4CA12083',
                keyIssues: ['Criminal Justice', 'Civil Rights', 'Education'],
                positions: [
                    { issue: 'Criminal Justice', stance: 'strong_support', details: 'Restorative justice advocate, bail reform' },
                    { issue: 'Education', stance: 'strong_support', details: 'Community college funding, student debt relief' },
                    { issue: 'Healthcare', stance: 'support', details: 'Public option supporter' },
                    { issue: 'Housing', stance: 'support', details: 'Affordable housing investment' },
                    { issue: 'Transit', stance: 'strong_support', details: 'Former BART Board President' },
                    { issue: 'Workers Rights', stance: 'strong_support', details: 'Pro-union, living wage advocate' }
                ],
                whyVote: [
                    'Authentic criminal justice reform background',
                    'Direct experience with poverty and incarceration',
                    'Strong community organizing roots',
                    'MacArthur Genius Grant recipient'
                ],
                whyNot: [
                    'New to Congress, still building influence',
                    'Some positions may be too progressive for moderates',
                    'Limited foreign policy experience'
                ]
            },
            {
                name: 'Jennifer Tran',
                party: 'D',
                keyIssues: ['Climate', 'Healthcare', 'Housing'],
                positions: [
                    { issue: 'Climate', stance: 'strong_support', details: 'Green New Deal, environmental justice focus' },
                    { issue: 'Healthcare', stance: 'strong_support', details: 'Medicare for All supporter' },
                    { issue: 'Housing', stance: 'strong_support', details: 'Tenant protections, rent stabilization' },
                    { issue: 'Immigration', stance: 'strong_support', details: 'Pathway to citizenship, protect DACA' },
                    { issue: 'Education', stance: 'support', details: 'Free community college, student debt relief' }
                ],
                whyVote: [
                    'Young progressive voice',
                    'Focus on climate and environmental justice',
                    'Represents growing AAPI community',
                    'Fresh perspective on district issues'
                ],
                whyNot: [
                    'No elected experience',
                    'Less name recognition',
                    'Challenging an incumbent'
                ]
            },
        ],
        stateSenate: [
            {
                name: 'Catherine Stefani',
                party: 'D',
                incumbent: false,
                keyIssues: ['Public Safety', 'Small Business', 'Housing'],
                positions: [
                    { issue: 'Public Safety', stance: 'strong_support', details: 'Pro-police, tough on crime approach' },
                    { issue: 'Small Business', stance: 'strong_support', details: 'Reduce regulations, support local businesses' },
                    { issue: 'Housing', stance: 'support', details: 'Market-based solutions, streamline approvals' },
                    { issue: 'Homelessness', stance: 'support', details: 'Shelter-first, enforce camping bans' },
                    { issue: 'Education', stance: 'support', details: 'School choice, charter school supporter' }
                ],
                whyVote: [
                    'Moderate voice in progressive city',
                    'Strong on public safety concerns',
                    'Business-friendly approach',
                    'Current SF Supervisor experience'
                ],
                whyNot: [
                    'Too moderate for progressive voters',
                    'Police union support controversial',
                    'Some housing positions favor developers'
                ]
            },
        ],
    },
};

// Promise vs Delivered records for previous terms
export const promiseRecords: PromiseRecord[] = [
    {
        politician: 'Nancy Pelosi',
        term: '2023-2025',
        promises: [
            {
                issue: 'Infrastructure',
                promised: 'Pass bipartisan infrastructure bill',
                delivered: 'Yes',
                details: 'Infrastructure Investment and Jobs Act passed November 2021'
            },
            {
                issue: 'Climate',
                promised: 'Major climate legislation',
                delivered: 'Yes',
                details: 'Inflation Reduction Act included largest climate investment in US history'
            },
            {
                issue: 'Healthcare',
                promised: 'Lower prescription drug prices',
                delivered: 'Partial',
                details: 'Medicare can negotiate some drug prices, but scope limited'
            },
            {
                issue: 'Minimum Wage',
                promised: '$15 federal minimum wage',
                delivered: 'No',
                details: 'Did not pass due to Senate opposition'
            }
        ]
    },
    {
        politician: 'Scott Wiener',
        term: '2022-2026',
        promises: [
            {
                issue: 'Housing',
                promised: 'Increase housing production',
                delivered: 'Partial',
                details: 'SB 35 streamlined approvals, but production still below targets'
            },
            {
                issue: 'Transit',
                promised: 'Expand BART hours',
                delivered: 'In Progress',
                details: 'Funding secured, implementation ongoing'
            },
            {
                issue: 'LGBTQ Rights',
                promised: 'Protect transgender youth',
                delivered: 'Yes',
                details: 'SB 107 made California a sanctuary state for trans youth'
            }
        ]
    },
    {
        politician: 'Lateefah Simon',
        term: '2024-2026',
        promises: [
            {
                issue: 'Criminal Justice',
                promised: 'Reform cash bail system',
                delivered: 'In Progress',
                details: 'Legislation introduced, committee hearings ongoing'
            },
            {
                issue: 'Transit',
                promised: 'BART safety improvements',
                delivered: 'Yes',
                details: 'As BART Board President, implemented ambassador program'
            },
            {
                issue: 'Education',
                promised: 'Increase community college funding',
                delivered: 'In Progress',
                details: 'Co-sponsoring funding legislation'
            }
        ]
    }
];

// SF Neighborhoods with real data
export const sfNeighborhoods: SFNeighborhood[] = [
    {
        id: 1,
        name: 'SOMA',
        congressionalDistrict: 11,
        supervisorDistrict: 6,
        demographics: { population: 28500, medianAge: 36, medianIncome: 98000, diversityIndex: 0.72 },
        voting2024: { turnout: 68, partyLean: 'D+41', topProp: 'Prop A (Yes 72%)', registeredVoters: 19380 },
        activity: 'High',
        coordinates: [-122.4056, 37.7785],
        keyIssues: ['Homelessness', 'Public Safety', 'Tech Industry']
    },
    {
        id: 2,
        name: 'Mission District',
        congressionalDistrict: 11,
        supervisorDistrict: 9,
        demographics: { population: 45200, medianAge: 34, medianIncome: 72000, diversityIndex: 0.81 },
        voting2024: { turnout: 71, partyLean: 'D+52', topProp: 'Prop B (No 61%)', registeredVoters: 32092 },
        activity: 'High',
        coordinates: [-122.4148, 37.7599],
        keyIssues: ['Gentrification', 'Housing Costs', 'Latino Community']
    },
    {
        id: 3,
        name: 'Financial District',
        congressionalDistrict: 11,
        supervisorDistrict: 3,
        demographics: { population: 12800, medianAge: 38, medianIncome: 145000, diversityIndex: 0.58 },
        voting2024: { turnout: 55, partyLean: 'D+28', topProp: 'Prop C (Yes 64%)', registeredVoters: 7040 },
        activity: 'Medium',
        coordinates: [-122.4015, 37.7941],
        keyIssues: ['Downtown Recovery', 'Office Vacancy', 'Transit']
    },
    {
        id: 4,
        name: 'Tenderloin',
        congressionalDistrict: 11,
        supervisorDistrict: 6,
        demographics: { population: 31400, medianAge: 42, medianIncome: 35000, diversityIndex: 0.77 },
        voting2024: { turnout: 48, partyLean: 'D+58', topProp: 'Prop F (Yes 78%)', registeredVoters: 15072 },
        activity: 'High',
        coordinates: [-122.4147, 37.7847],
        keyIssues: ['Drug Crisis', 'Homelessness', 'Mental Health']
    },
    {
        id: 5,
        name: 'Castro',
        congressionalDistrict: 11,
        supervisorDistrict: 8,
        demographics: { population: 18600, medianAge: 41, medianIncome: 112000, diversityIndex: 0.52 },
        voting2024: { turnout: 82, partyLean: 'D+68', topProp: 'Prop D (Yes 81%)', registeredVoters: 15252 },
        activity: 'High',
        coordinates: [-122.4350, 37.7609],
        keyIssues: ['LGBTQ Rights', 'Housing', 'Small Business']
    },
    {
        id: 6,
        name: 'Noe Valley',
        congressionalDistrict: 11,
        supervisorDistrict: 8,
        demographics: { population: 22100, medianAge: 39, medianIncome: 185000, diversityIndex: 0.45 },
        voting2024: { turnout: 79, partyLean: 'D+45', topProp: 'Prop E (No 52%)', registeredVoters: 17459 },
        activity: 'Medium',
        coordinates: [-122.4312, 37.7502],
        keyIssues: ['Schools', 'Family Services', 'Traffic']
    },
    {
        id: 7,
        name: 'Pacific Heights',
        congressionalDistrict: 11,
        supervisorDistrict: 2,
        demographics: { population: 28900, medianAge: 44, medianIncome: 215000, diversityIndex: 0.38 },
        voting2024: { turnout: 76, partyLean: 'D+22', topProp: 'Prop A (Yes 68%)', registeredVoters: 21964 },
        activity: 'Low',
        coordinates: [-122.4357, 37.7923],
        keyIssues: ['Property Taxes', 'Historic Preservation', 'Schools']
    },
    {
        id: 8,
        name: 'Marina',
        congressionalDistrict: 11,
        supervisorDistrict: 2,
        demographics: { population: 24300, medianAge: 35, medianIncome: 165000, diversityIndex: 0.41 },
        voting2024: { turnout: 72, partyLean: 'D+18', topProp: 'Prop C (Yes 71%)', registeredVoters: 17496 },
        activity: 'Medium',
        coordinates: [-122.4378, 37.8030],
        keyIssues: ['Public Safety', 'Earthquake Preparedness', 'Parking']
    },
    {
        id: 9,
        name: 'Chinatown',
        congressionalDistrict: 11,
        supervisorDistrict: 3,
        demographics: { population: 15200, medianAge: 52, medianIncome: 28000, diversityIndex: 0.31 },
        voting2024: { turnout: 62, partyLean: 'D+48', topProp: 'Prop G (Yes 74%)', registeredVoters: 9424 },
        activity: 'Medium',
        coordinates: [-122.4073, 37.7941],
        keyIssues: ['Elderly Services', 'Language Access', 'Anti-Asian Hate']
    },
    {
        id: 10,
        name: 'North Beach',
        congressionalDistrict: 11,
        supervisorDistrict: 3,
        demographics: { population: 12400, medianAge: 46, medianIncome: 95000, diversityIndex: 0.55 },
        voting2024: { turnout: 69, partyLean: 'D+35', topProp: 'Prop A (Yes 66%)', registeredVoters: 8556 },
        activity: 'Low',
        coordinates: [-122.4089, 37.8061],
        keyIssues: ['Tourism', 'Nightlife', 'Historic District']
    },
    {
        id: 11,
        name: 'Haight-Ashbury',
        congressionalDistrict: 11,
        supervisorDistrict: 5,
        demographics: { population: 16800, medianAge: 37, medianIncome: 88000, diversityIndex: 0.62 },
        voting2024: { turnout: 74, partyLean: 'D+55', topProp: 'Prop H (Yes 69%)', registeredVoters: 12432 },
        activity: 'Medium',
        coordinates: [-122.4469, 37.7692],
        keyIssues: ['Homelessness', 'Historic Preservation', 'Parks']
    },
    {
        id: 12,
        name: 'Sunset',
        congressionalDistrict: 12,
        supervisorDistrict: 4,
        demographics: { population: 85400, medianAge: 43, medianIncome: 105000, diversityIndex: 0.68 },
        voting2024: { turnout: 67, partyLean: 'D+31', topProp: 'Prop A (Yes 59%)', registeredVoters: 57218 },
        activity: 'Medium',
        coordinates: [-122.4862, 37.7535],
        keyIssues: ['MUNI Service', 'Small Business', 'Schools']
    },
    {
        id: 13,
        name: 'Richmond',
        congressionalDistrict: 12,
        supervisorDistrict: 1,
        demographics: { population: 62100, medianAge: 45, medianIncome: 92000, diversityIndex: 0.71 },
        voting2024: { turnout: 65, partyLean: 'D+28', topProp: 'Prop B (No 54%)', registeredVoters: 40365 },
        activity: 'Low',
        coordinates: [-122.4772, 37.7799],
        keyIssues: ['Golden Gate Park', 'Asian Community', 'Fog Belt']
    },
    {
        id: 14,
        name: 'Dogpatch',
        congressionalDistrict: 11,
        supervisorDistrict: 10,
        demographics: { population: 8200, medianAge: 33, medianIncome: 125000, diversityIndex: 0.59 },
        voting2024: { turnout: 71, partyLean: 'D+42', topProp: 'Prop C (Yes 68%)', registeredVoters: 5822 },
        activity: 'High',
        coordinates: [-122.3881, 37.7582],
        keyIssues: ['Development', 'Waterfront', 'Transit']
    },
    {
        id: 15,
        name: 'Presidio',
        congressionalDistrict: 11,
        supervisorDistrict: 2,
        demographics: { population: 3800, medianAge: 38, medianIncome: 135000, diversityIndex: 0.48 },
        voting2024: { turnout: 81, partyLean: 'D+25', topProp: 'Prop A (Yes 72%)', registeredVoters: 3078 },
        activity: 'Low',
        coordinates: [-122.4662, 37.7989],
        keyIssues: ['National Park', 'Environment', 'Recreation']
    },
    {
        id: 16,
        name: 'Bayview-Hunters Point',
        congressionalDistrict: 12,
        supervisorDistrict: 10,
        demographics: { population: 36500, medianAge: 35, medianIncome: 52000, diversityIndex: 0.84 },
        voting2024: { turnout: 52, partyLean: 'D+61', topProp: 'Prop F (Yes 71%)', registeredVoters: 18980 },
        activity: 'High',
        coordinates: [-122.3828, 37.7297],
        keyIssues: ['Environmental Justice', 'Economic Development', 'Public Safety']
    },
    {
        id: 17,
        name: 'Excelsior',
        congressionalDistrict: 12,
        supervisorDistrict: 11,
        demographics: { population: 41200, medianAge: 40, medianIncome: 78000, diversityIndex: 0.79 },
        voting2024: { turnout: 58, partyLean: 'D+38', topProp: 'Prop A (Yes 62%)', registeredVoters: 23896 },
        activity: 'Medium',
        coordinates: [-122.4249, 37.7258],
        keyIssues: ['Working Families', 'MUNI', 'Affordable Housing']
    },
    {
        id: 18,
        name: 'Visitacion Valley',
        congressionalDistrict: 12,
        supervisorDistrict: 10,
        demographics: { population: 18900, medianAge: 38, medianIncome: 65000, diversityIndex: 0.82 },
        voting2024: { turnout: 54, partyLean: 'D+45', topProp: 'Prop G (Yes 67%)', registeredVoters: 10206 },
        activity: 'Medium',
        coordinates: [-122.4128, 37.7131],
        keyIssues: ['Youth Programs', 'Community Safety', 'Transit Access']
    }
];

// Activity color mapping - No purple/pink, consistent with design
export const getActivityColor = (activity: string): string => {
    switch (activity) {
        case 'High': return '#ef4444';    // Red
        case 'Medium': return '#f59e0b';  // Amber/Gold
        case 'Low': return '#22c55e';     // Green
        default: return '#6b7280';        // Gray
    }
};

// Party color - No purple, use teal for Independent
export const getPartyColor = (party: 'D' | 'R' | 'I' | 'G'): string => {
    switch (party) {
        case 'D': return '#3b82f6';  // Blue
        case 'R': return '#ef4444';  // Red
        case 'I': return '#14b8a6';  // Teal (instead of purple)
        case 'G': return '#22c55e';  // Green
    }
};

// Delivery status color
export const getDeliveryColor = (status: string): string => {
    switch (status) {
        case 'Yes': return '#22c55e';       // Green
        case 'Partial': return '#f59e0b';   // Amber
        case 'No': return '#ef4444';        // Red
        case 'In Progress': return '#3b82f6'; // Blue
        default: return '#6b7280';          // Gray
    }
};

// Language options
export const languageOptions = [
    { code: 'en', name: 'English', nativeName: 'English' },
    { code: 'zh', name: 'Chinese', nativeName: '中文' },
    { code: 'es', name: 'Spanish', nativeName: 'Espanol' },
    { code: 'ko', name: 'Korean', nativeName: '한국어' }
];
