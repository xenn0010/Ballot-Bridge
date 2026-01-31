import { useState, useMemo, useEffect, useCallback, useRef } from 'react';
import Map, { Marker, NavigationControl } from 'react-map-gl/maplibre';
import 'maplibre-gl/dist/maplibre-gl.css';
import { motion, AnimatePresence } from 'framer-motion';
import {
    sfNeighborhoods,
    candidates2026,
    promiseRecords,
    translations,
    extendedTranslations,
    languageOptions,
    availableIssues,
    getActivityColor,
    getPartyColor,
    getDeliveryColor
} from '../sfNeighborhoods';
import type { SFNeighborhood, Candidate } from '../sfNeighborhoods';
import { fecApi, type CandidateFinance, type FundingTies, type OutcomePrediction } from '../services/fecApi';
import { openclawClient, type OpenClawCommand } from '../services/openclawClient';

interface DashboardProps {
    onBack: () => void;
}

type TabType = 'info' | 'candidates' | 'funding' | 'match' | 'promises';

interface CandidateMatch {
    candidate: Candidate;
    matchScore: number;
    matchedIssues: string[];
}

export default function Dashboard({ onBack }: DashboardProps) {
    const [selectedNeighborhood, setSelectedNeighborhood] = useState<SFNeighborhood | null>(null);
    const [language, setLanguage] = useState('en');
    const [showLanguageMenu, setShowLanguageMenu] = useState(false);
    const [activeTab, setActiveTab] = useState<TabType>('info');
    const [selectedPolitician, setSelectedPolitician] = useState<string | null>(null);
    const [searchQuery, setSearchQuery] = useState('');
    const [showMatchPanel, setShowMatchPanel] = useState(false);
    const [selectedIssues, setSelectedIssues] = useState<string[]>([]);
    const [candidateMatches, setCandidateMatches] = useState<CandidateMatch[]>([]);
    const [selectedCandidateForFunding, setSelectedCandidateForFunding] = useState<Candidate | null>(null);
    const [fundingData, setFundingData] = useState<CandidateFinance | null>(null);
    const [fundingTies, setFundingTies] = useState<FundingTies | null>(null);
    const [outcomePrediction, setOutcomePrediction] = useState<OutcomePrediction | null>(null);
    const [loadingFunding, setLoadingFunding] = useState(false);
    const [highlightedNeighborhoods, setHighlightedNeighborhoods] = useState<{name: string; color: string}[]>([]);
    const [showChat, setShowChat] = useState(false);
    const [chatMessages, setChatMessages] = useState<{role: 'user' | 'assistant'; content: string}[]>([]);
    const [chatInput, setChatInput] = useState('');
    const [chatLoading, setChatLoading] = useState(false);
    const [showContactModal, setShowContactModal] = useState(false);
    const [contactCandidate, setContactCandidate] = useState<string | null>(null);
    const [contactForm, setContactForm] = useState({ subject: '', message: '', name: '', email: '', address: '' });
    const [contactSending, setContactSending] = useState(false);
    const mapRef = useRef<any>(null);

    // Connect to OpenClaw backend
    useEffect(() => {
        openclawClient.connect().catch(() => {
            console.log('OpenClaw not available, using standalone mode');
        });

        // Register command handlers
        const handleCommand = (command: OpenClawCommand) => {
            switch (command.type) {
                case 'HIGHLIGHT_NEIGHBORHOODS':
                    setHighlightedNeighborhoods(
                        command.neighborhoods.map((n: string) => ({ name: n, color: command.color || 'gold' }))
                    );
                    break;

                case 'SELECT_NEIGHBORHOOD':
                    const neighborhood = sfNeighborhoods.find(
                        n => n.name.toLowerCase() === command.neighborhood.toLowerCase()
                    );
                    if (neighborhood) {
                        setSelectedNeighborhood(neighborhood);
                        setActiveTab(command.tab || 'info');
                        mapRef.current?.flyTo({
                            center: neighborhood.coordinates,
                            zoom: 14,
                            duration: 1000
                        });
                    }
                    break;

                case 'SHOW_CANDIDATE_FUNDING':
                    const allCands = Object.values(candidates2026).flatMap(d => [...d.house, ...d.stateSenate]);
                    const cand = allCands.find(c => c.name.toLowerCase() === command.candidate.toLowerCase());
                    if (cand) {
                        setSelectedCandidateForFunding(cand);
                        setActiveTab('funding');
                    }
                    break;

                case 'SET_LANGUAGE':
                    setLanguage(command.language);
                    break;

                case 'SHOW_ISSUE_MATCH':
                    setSelectedIssues(command.issues || []);
                    setShowMatchPanel(true);
                    break;

                case 'COMPARE_CANDIDATES':
                    // TODO: Implement comparison view
                    console.log('Compare:', command.candidates);
                    break;

                case 'CONTACT_SENT':
                    if (command.success) {
                        setShowContactModal(false);
                        setContactForm({ subject: '', message: '', name: '', email: '', address: '' });
                    }
                    break;
            }
        };

        openclawClient.on('*', handleCommand);

        return () => {
            openclawClient.off('*', handleCommand);
        };
    }, []);

    // Sync state to OpenClaw
    useEffect(() => {
        openclawClient.updateState({
            selectedNeighborhood: selectedNeighborhood?.name || null,
            activeTab,
            language,
            highlightedNeighborhoods: highlightedNeighborhoods.map(h => h.name)
        });
    }, [selectedNeighborhood, activeTab, language, highlightedNeighborhoods]);

    // Chat with OpenClaw
    const sendChatMessage = async () => {
        if (!chatInput.trim() || chatLoading) return;

        const userMessage = chatInput.trim();
        setChatInput('');
        setChatMessages(prev => [...prev, { role: 'user', content: userMessage }]);
        setChatLoading(true);

        try {
            const response = await openclawClient.chat(userMessage);
            setChatMessages(prev => [...prev, { role: 'assistant', content: response }]);
        } catch (err) {
            setChatMessages(prev => [...prev, { role: 'assistant', content: 'Sorry, I encountered an error. Please try again.' }]);
        } finally {
            setChatLoading(false);
        }
    };

    // Contact candidate
    const handleContactSubmit = async () => {
        if (!contactCandidate || !contactForm.subject || !contactForm.message || !contactForm.name) return;

        setContactSending(true);
        try {
            const result = await openclawClient.contactCandidate(
                contactCandidate,
                contactForm.subject,
                contactForm.message,
                'email',
                contactForm.name,
                contactForm.email,
                contactForm.address
            );
            if (result.success) {
                setShowContactModal(false);
                setContactForm({ subject: '', message: '', name: '', email: '', address: '' });
                setChatMessages(prev => [...prev, {
                    role: 'assistant',
                    content: `Your message to ${contactCandidate} has been sent successfully.`
                }]);
            }
        } catch (err) {
            console.error('Contact error:', err);
        } finally {
            setContactSending(false);
        }
    };

    const getHighlightColor = (neighborhoodName: string): string | null => {
        const highlight = highlightedNeighborhoods.find(
            h => h.name.toLowerCase() === neighborhoodName.toLowerCase()
        );
        if (!highlight) return null;
        const colors: Record<string, string> = {
            gold: '#D4AF37',
            blue: '#3b82f6',
            green: '#22c55e',
            red: '#ef4444',
            purple: '#8b5cf6'
        };
        return colors[highlight.color] || colors.gold;
    };

    const t = useCallback((key: string) => {
        return translations[language]?.[key] ||
            extendedTranslations[language]?.[key] ||
            translations['en'][key] ||
            extendedTranslations['en']?.[key] ||
            key;
    }, [language]);

    const filteredNeighborhoods = useMemo(() => {
        if (!searchQuery) return sfNeighborhoods;
        return sfNeighborhoods.filter(n =>
            n.name.toLowerCase().includes(searchQuery.toLowerCase())
        );
    }, [searchQuery]);

    const neighborhoodMarkers = useMemo(() => filteredNeighborhoods.map(neighborhood => {
        const highlightColor = getHighlightColor(neighborhood.name);
        return (
            <Marker
                key={neighborhood.id}
                longitude={neighborhood.coordinates[0]}
                latitude={neighborhood.coordinates[1]}
                anchor="center"
                onClick={e => {
                    e.originalEvent.stopPropagation();
                    setSelectedNeighborhood(neighborhood);
                    setActiveTab('info');
                }}
            >
                <div
                    className={`neighborhood-marker ${highlightColor ? 'highlighted' : ''}`}
                    style={{
                        '--activity-color': highlightColor || getActivityColor(neighborhood.activity)
                    } as React.CSSProperties}
                >
                    <div className="marker-ring" style={highlightColor ? {
                        borderColor: highlightColor,
                        boxShadow: `0 0 20px ${highlightColor}, 0 0 40px ${highlightColor}`,
                        transform: 'scale(1.5)'
                    } : {}} />
                    <div className="marker-label" style={highlightColor ? {
                        background: highlightColor,
                        color: '#000'
                    } : {}}>{neighborhood.name}</div>
                </div>
            </Marker>
        );
    }), [filteredNeighborhoods, highlightedNeighborhoods]);

    const districtCandidates = selectedNeighborhood
        ? candidates2026[selectedNeighborhood.congressionalDistrict]
        : null;

    const allCandidates = useMemo(() => {
        if (!districtCandidates) return [];
        return [...districtCandidates.house, ...districtCandidates.stateSenate];
    }, [districtCandidates]);

    const relevantPromises = useMemo(() => {
        if (!districtCandidates) return [];
        const candidateNames = [
            ...districtCandidates.house.map(c => c.name),
            ...districtCandidates.stateSenate.map(c => c.name)
        ];
        return promiseRecords.filter(p => candidateNames.includes(p.politician));
    }, [districtCandidates]);

    const avgTurnout = useMemo(() => {
        const total = sfNeighborhoods.reduce((sum, n) => sum + n.voting2024.turnout, 0);
        return Math.round(total / sfNeighborhoods.length);
    }, []);

    const totalCandidates = useMemo(() => {
        return Object.values(candidates2026).reduce((sum, district) =>
            sum + district.house.length + district.stateSenate.length, 0);
    }, []);

    // Calculate candidate matches based on selected issues
    useEffect(() => {
        if (selectedIssues.length === 0 || !districtCandidates) {
            setCandidateMatches([]);
            return;
        }

        const matches: CandidateMatch[] = allCandidates.map(candidate => {
            const matchedIssues: string[] = [];
            let score = 0;

            for (const issue of selectedIssues) {
                const position = candidate.positions?.find(p =>
                    p.issue.toLowerCase() === issue.toLowerCase()
                );
                if (position) {
                    if (position.stance === 'strong_support') {
                        score += 2;
                        matchedIssues.push(issue);
                    } else if (position.stance === 'support') {
                        score += 1;
                        matchedIssues.push(issue);
                    }
                }
                if (candidate.keyIssues?.some(ki => ki.toLowerCase() === issue.toLowerCase())) {
                    score += 0.5;
                    if (!matchedIssues.includes(issue)) matchedIssues.push(issue);
                }
            }

            const maxScore = selectedIssues.length * 2;
            const matchScore = maxScore > 0 ? Math.round((score / maxScore) * 100) : 0;

            return { candidate, matchScore, matchedIssues };
        });

        matches.sort((a, b) => b.matchScore - a.matchScore);
        setCandidateMatches(matches);
    }, [selectedIssues, districtCandidates, allCandidates]);

    // Auto-select first candidate with FEC ID when switching to funding tab
    useEffect(() => {
        if (activeTab === 'funding' && !selectedCandidateForFunding && allCandidates.length > 0) {
            const candidateWithFec = allCandidates.find(c => c.fecId);
            if (candidateWithFec) {
                setSelectedCandidateForFunding(candidateWithFec);
            }
        }
    }, [activeTab, allCandidates, selectedCandidateForFunding]);

    // Fetch funding data when candidate is selected
    useEffect(() => {
        if (!selectedCandidateForFunding?.fecId) {
            setFundingData(null);
            setFundingTies(null);
            setOutcomePrediction(null);
            return;
        }

        const fetchFunding = async () => {
            setLoadingFunding(true);
            try {
                const [finance, ties] = await Promise.all([
                    fecApi.getCandidateFinance(selectedCandidateForFunding.fecId!, 2024),
                    fecApi.getFundingTies(selectedCandidateForFunding.fecId!, 2024)
                ]);

                setFundingData(finance);
                setFundingTies(ties);

                if (finance) {
                    const prediction = fecApi.predictOutcome(
                        finance,
                        null,
                        selectedCandidateForFunding.incumbent || false
                    );
                    setOutcomePrediction(prediction);
                }
            } catch (error) {
                console.error('Error fetching funding:', error);
            } finally {
                setLoadingFunding(false);
            }
        };

        fetchFunding();
    }, [selectedCandidateForFunding]);

    const toggleIssue = (issue: string) => {
        setSelectedIssues(prev =>
            prev.includes(issue)
                ? prev.filter(i => i !== issue)
                : [...prev, issue]
        );
    };

    const formatMoney = (amount: number) => {
        if (amount >= 1000000) return `$${(amount / 1000000).toFixed(1)}M`;
        if (amount >= 1000) return `$${(amount / 1000).toFixed(0)}K`;
        return `$${amount.toFixed(0)}`;
    };

    return (
        <div className="dashboard-container">
            {/* Map Layer */}
            <div className="map-wrapper">
                <Map
                    initialViewState={{
                        longitude: -122.4194,
                        latitude: 37.7749,
                        zoom: 12.5
                    }}
                    style={{ width: '100%', height: '100%' }}
                    mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json"
                >
                    {neighborhoodMarkers}
                    <NavigationControl position="bottom-right" />
                </Map>
            </div>

            {/* Overlay UI */}
            <div className="dashboard-overlay">
                {/* Top Bar */}
                <header className="dash-header glass-card">
                    <div className="dash-logo" onClick={onBack}>
                        <span className="brand-serif">Ballot</span>
                        <span className="brand-sans">Bridge</span>
                        <span className="dash-badge">SF 2026</span>
                    </div>
                    <div className="dash-header-right">
                        <button
                            className="match-btn glass-card"
                            onClick={() => setShowMatchPanel(!showMatchPanel)}
                        >
                            {t('whatMatters')}
                        </button>
                        <div className="dash-search">
                            <input
                                type="text"
                                placeholder={t('searchNeighborhoods')}
                                className="glass-input"
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                            />
                        </div>
                        {/* Language Selector */}
                        <div className="language-selector">
                            <button
                                className="language-btn glass-card"
                                onClick={() => setShowLanguageMenu(!showLanguageMenu)}
                            >
                                {languageOptions.find(l => l.code === language)?.nativeName || 'EN'}
                            </button>
                            <AnimatePresence>
                                {showLanguageMenu && (
                                    <motion.div
                                        className="language-menu glass-card"
                                        initial={{ opacity: 0, y: -10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        exit={{ opacity: 0, y: -10 }}
                                    >
                                        {languageOptions.map(lang => (
                                            <button
                                                key={lang.code}
                                                className={`language-option ${language === lang.code ? 'active' : ''}`}
                                                onClick={() => {
                                                    setLanguage(lang.code);
                                                    setShowLanguageMenu(false);
                                                }}
                                            >
                                                <span className="lang-native">{lang.nativeName}</span>
                                                <span className="lang-english">{lang.name}</span>
                                            </button>
                                        ))}
                                    </motion.div>
                                )}
                            </AnimatePresence>
                        </div>
                    </div>
                </header>

                {/* What Matters Panel */}
                <AnimatePresence>
                    {showMatchPanel && (
                        <motion.div
                            className="match-panel glass-card"
                            initial={{ opacity: 0, y: -20 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -20 }}
                        >
                            <div className="match-header">
                                <h3>{t('whatMatters')}</h3>
                                <button className="close-btn" onClick={() => setShowMatchPanel(false)}>x</button>
                            </div>
                            <p className="match-subtitle">{t('selectIssues')}</p>
                            <div className="issues-selector">
                                {availableIssues.map(issue => (
                                    <button
                                        key={issue}
                                        className={`issue-btn ${selectedIssues.includes(issue) ? 'selected' : ''}`}
                                        onClick={() => toggleIssue(issue)}
                                    >
                                        {issue}
                                    </button>
                                ))}
                            </div>

                            {candidateMatches.length > 0 && (
                                <div className="match-results">
                                    <h4>{t('yourMatch')}</h4>
                                    {candidateMatches.slice(0, 3).map((match, i) => (
                                        <div
                                            key={match.candidate.name}
                                            className={`match-card ${i === 0 ? 'best-match' : ''}`}
                                            onClick={() => {
                                                setSelectedCandidateForFunding(match.candidate);
                                                setActiveTab('funding');
                                            }}
                                        >
                                            <div className="match-top">
                                                <span className="match-name">{match.candidate.name}</span>
                                                <span className="match-score" style={{
                                                    background: match.matchScore > 70 ? '#22c55e' :
                                                        match.matchScore > 40 ? '#f59e0b' : '#6b7280'
                                                }}>
                                                    {match.matchScore}%
                                                </span>
                                            </div>
                                            <div className="match-issues">
                                                {match.matchedIssues.slice(0, 3).map(issue => (
                                                    <span key={issue} className="matched-issue">{issue}</span>
                                                ))}
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* Left Sidebar - Quick Stats */}
                <aside className="dash-sidebar-left">
                    <div className="metrics-grid">
                        <motion.div className="metric-card glass-card" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                            <div className="metric-label">{t('neighborhoods')}</div>
                            <div className="metric-value gold">{sfNeighborhoods.length}</div>
                            <div className="metric-trend">{t('activeZones')}</div>
                        </motion.div>
                        <motion.div className="metric-card glass-card" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }}>
                            <div className="metric-label">{t('avgTurnout')}</div>
                            <div className="metric-value gold">{avgTurnout}%</div>
                            <div className="metric-trend">+4% vs 2020</div>
                        </motion.div>
                        <motion.div className="metric-card glass-card" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.2 }}>
                            <div className="metric-label">{t('houseCandidates')}</div>
                            <div className="metric-value gold">{totalCandidates}</div>
                            <div className="metric-trend">District 11 & 12</div>
                        </motion.div>
                        <motion.div className="metric-card glass-card" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
                            <div className="metric-label">{t('electionDate')}</div>
                            <div className="metric-value gold">Nov 3</div>
                            <div className="metric-trend">2026</div>
                        </motion.div>
                    </div>

                    <div className="active-feed glass-card">
                        <h3 className="feed-title">{t('neighborhoodActivity')}</h3>
                        <div className="feed-scroller">
                            {sfNeighborhoods.slice(0, 8).map(n => (
                                <div key={n.id} className="feed-item" onClick={() => {
                                    setSelectedNeighborhood(n);
                                    setActiveTab('info');
                                }}>
                                    <span className="feed-dot" style={{ background: getActivityColor(n.activity) }} />
                                    <span className="feed-msg">{n.name}</span>
                                    <span className="feed-activity">{t(n.activity.toLowerCase())}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                </aside>

                {/* Right Detail Panel - Selected Neighborhood */}
                <AnimatePresence>
                    {selectedNeighborhood && (
                        <motion.div
                            className="dash-detail-panel glass-card"
                            initial={{ opacity: 0, x: 300 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: 300 }}
                        >
                            <button className="close-panel" onClick={() => {
                                setSelectedNeighborhood(null);
                                setSelectedCandidateForFunding(null);
                            }}>x</button>

                            <div className="detail-header">
                                <div className="detail-type">{t('district')} {selectedNeighborhood.congressionalDistrict}</div>
                                <h2 className="detail-city">{selectedNeighborhood.name}</h2>
                            </div>

                            {/* Tab Navigation */}
                            <div className="detail-tabs">
                                <button
                                    className={`tab-btn ${activeTab === 'info' ? 'active' : ''}`}
                                    onClick={() => setActiveTab('info')}
                                >
                                    {t('demographics')}
                                </button>
                                <button
                                    className={`tab-btn ${activeTab === 'candidates' ? 'active' : ''}`}
                                    onClick={() => setActiveTab('candidates')}
                                >
                                    {t('candidates2026')}
                                </button>
                                <button
                                    className={`tab-btn ${activeTab === 'funding' ? 'active' : ''}`}
                                    onClick={() => setActiveTab('funding')}
                                >
                                    {t('funding')}
                                </button>
                                <button
                                    className={`tab-btn ${activeTab === 'promises' ? 'active' : ''}`}
                                    onClick={() => setActiveTab('promises')}
                                >
                                    {t('promisesDelivered')}
                                </button>
                            </div>

                            {/* Tab Content */}
                            <div className="tab-content">
                                {activeTab === 'info' && (
                                    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                                        <div className="detail-section">
                                            <h4 className="section-title">{t('demographics')}</h4>
                                            <div className="detail-row">
                                                <span className="row-label">{t('population')}</span>
                                                <span className="row-val">{selectedNeighborhood.demographics.population.toLocaleString()}</span>
                                            </div>
                                            <div className="detail-row">
                                                <span className="row-label">{t('medianAge')}</span>
                                                <span className="row-val">{selectedNeighborhood.demographics.medianAge}</span>
                                            </div>
                                            <div className="detail-row">
                                                <span className="row-label">{t('medianIncome')}</span>
                                                <span className="row-val gold">${selectedNeighborhood.demographics.medianIncome.toLocaleString()}</span>
                                            </div>
                                        </div>

                                        <div className="detail-section">
                                            <h4 className="section-title">{t('voting2024')}</h4>
                                            <div className="detail-row">
                                                <span className="row-label">{t('turnout')}</span>
                                                <span className="row-val">{selectedNeighborhood.voting2024.turnout}%</span>
                                            </div>
                                            <div className="detail-row">
                                                <span className="row-label">{t('partyLean')}</span>
                                                <span className="row-val" style={{ color: '#3b82f6' }}>{selectedNeighborhood.voting2024.partyLean}</span>
                                            </div>
                                            <div className="detail-row">
                                                <span className="row-label">{t('topProp')}</span>
                                                <span className="row-val">{selectedNeighborhood.voting2024.topProp}</span>
                                            </div>
                                        </div>

                                        <div className="detail-section">
                                            <h4 className="section-title">{t('keyIssues')}</h4>
                                            <div className="issues-list">
                                                {selectedNeighborhood.keyIssues.map((issue, i) => (
                                                    <span key={i} className="issue-tag">{issue}</span>
                                                ))}
                                            </div>
                                        </div>
                                    </motion.div>
                                )}

                                {activeTab === 'candidates' && districtCandidates && (
                                    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                                        <div className="detail-section">
                                            <h4 className="section-title">{t('candidates2026')}</h4>
                                            <div className="candidates-grid">
                                                {districtCandidates.house.map((c, i) => (
                                                    <div
                                                        key={i}
                                                        className={`candidate-chip clickable ${selectedCandidateForFunding?.name === c.name ? 'selected' : ''}`}
                                                        style={{ borderColor: getPartyColor(c.party) }}
                                                        onClick={() => {
                                                            setSelectedCandidateForFunding(c);
                                                            setActiveTab('funding');
                                                        }}
                                                    >
                                                        <span className="candidate-party" style={{ background: getPartyColor(c.party) }}>
                                                            {c.party}
                                                        </span>
                                                        <div className="candidate-info">
                                                            <span className="candidate-name">{c.name}</span>
                                                            {c.keyIssues && (
                                                                <span className="candidate-issues">
                                                                    {c.keyIssues.slice(0, 2).join(', ')}
                                                                </span>
                                                            )}
                                                        </div>
                                                        {c.incumbent && <span className="incumbent-badge">INC</span>}
                                                        <button
                                                            className="contact-btn"
                                                            onClick={(e) => {
                                                                e.stopPropagation();
                                                                setContactCandidate(c.name);
                                                                setShowContactModal(true);
                                                            }}
                                                        >
                                                            Contact
                                                        </button>
                                                    </div>
                                                ))}
                                            </div>
                                        </div>

                                        <div className="detail-section">
                                            <h4 className="section-title">{t('stateSenate')}</h4>
                                            <div className="candidates-grid">
                                                {districtCandidates.stateSenate.map((c, i) => (
                                                    <div
                                                        key={i}
                                                        className={`candidate-chip clickable ${selectedCandidateForFunding?.name === c.name ? 'selected' : ''}`}
                                                        style={{ borderColor: getPartyColor(c.party) }}
                                                        onClick={() => {
                                                            setSelectedCandidateForFunding(c);
                                                            setActiveTab('funding');
                                                        }}
                                                    >
                                                        <span className="candidate-party" style={{ background: getPartyColor(c.party) }}>
                                                            {c.party}
                                                        </span>
                                                        <div className="candidate-info">
                                                            <span className="candidate-name">{c.name}</span>
                                                            {c.keyIssues && (
                                                                <span className="candidate-issues">
                                                                    {c.keyIssues.slice(0, 2).join(', ')}
                                                                </span>
                                                            )}
                                                        </div>
                                                        {c.incumbent && <span className="incumbent-badge">INC</span>}
                                                        <button
                                                            className="contact-btn"
                                                            onClick={(e) => {
                                                                e.stopPropagation();
                                                                setContactCandidate(c.name);
                                                                setShowContactModal(true);
                                                            }}
                                                        >
                                                            Contact
                                                        </button>
                                                    </div>
                                                ))}
                                            </div>
                                        </div>

                                        {/* Why Vote / Why Not Section */}
                                        {selectedCandidateForFunding && (
                                            <div className="detail-section why-section">
                                                <h4 className="section-title">{selectedCandidateForFunding.name}</h4>

                                                {selectedCandidateForFunding.whyVote && (
                                                    <div className="why-block">
                                                        <h5 className="why-title positive">{t('whyVote')}</h5>
                                                        <ul className="why-list">
                                                            {selectedCandidateForFunding.whyVote.map((reason, i) => (
                                                                <li key={i}>{reason}</li>
                                                            ))}
                                                        </ul>
                                                    </div>
                                                )}

                                                {selectedCandidateForFunding.whyNot && (
                                                    <div className="why-block">
                                                        <h5 className="why-title negative">{t('whyNot')}</h5>
                                                        <ul className="why-list">
                                                            {selectedCandidateForFunding.whyNot.map((reason, i) => (
                                                                <li key={i}>{reason}</li>
                                                            ))}
                                                        </ul>
                                                    </div>
                                                )}
                                            </div>
                                        )}
                                    </motion.div>
                                )}

                                {activeTab === 'funding' && (
                                    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="funding-tab">
                                        {/* Candidate Selector */}
                                        <div className="funding-selector">
                                            {allCandidates.filter(c => c.fecId).map(c => (
                                                <button
                                                    key={c.name}
                                                    className={`funding-candidate-btn ${selectedCandidateForFunding?.name === c.name ? 'selected' : ''}`}
                                                    onClick={() => setSelectedCandidateForFunding(c)}
                                                >
                                                    {c.name}
                                                </button>
                                            ))}
                                        </div>

                                        {allCandidates.filter(c => c.fecId).length === 0 && (
                                            <div className="no-data">
                                                No candidates with FEC data available in this district.
                                                <br /><br />
                                                FEC IDs are only available for federal candidates (House/Senate).
                                            </div>
                                        )}

                                        {loadingFunding && (
                                            <div className="loading-state">
                                                <div className="loading-spinner" />
                                                <span>{t('loadingData')}</span>
                                            </div>
                                        )}

                                        {!loadingFunding && fundingData && (
                                            <>
                                                {/* Finance Overview */}
                                                <div className="funding-overview">
                                                    <div className="funding-stat">
                                                        <span className="funding-label">{t('totalRaised')}</span>
                                                        <span className="funding-value gold">{formatMoney(fundingData.totalRaised)}</span>
                                                    </div>
                                                    <div className="funding-stat">
                                                        <span className="funding-label">{t('totalSpent')}</span>
                                                        <span className="funding-value">{formatMoney(fundingData.totalSpent)}</span>
                                                    </div>
                                                    <div className="funding-stat">
                                                        <span className="funding-label">{t('cashOnHand')}</span>
                                                        <span className="funding-value">{formatMoney(fundingData.cashOnHand)}</span>
                                                    </div>
                                                </div>

                                                {/* Funding Sources */}
                                                <div className="detail-section">
                                                    <h4 className="section-title">{t('fundingTies')}</h4>
                                                    <div className="funding-breakdown">
                                                        <div className="breakdown-item">
                                                            <span className="breakdown-label">Individual</span>
                                                            <div className="breakdown-bar">
                                                                <div
                                                                    className="breakdown-fill individual"
                                                                    style={{
                                                                        width: `${(fundingData.individualContributions / fundingData.totalRaised) * 100}%`
                                                                    }}
                                                                />
                                                            </div>
                                                            <span className="breakdown-value">{formatMoney(fundingData.individualContributions)}</span>
                                                        </div>
                                                        <div className="breakdown-item">
                                                            <span className="breakdown-label">PACs</span>
                                                            <div className="breakdown-bar">
                                                                <div
                                                                    className="breakdown-fill pac"
                                                                    style={{
                                                                        width: `${(fundingData.pacContributions / fundingData.totalRaised) * 100}%`
                                                                    }}
                                                                />
                                                            </div>
                                                            <span className="breakdown-value">{formatMoney(fundingData.pacContributions)}</span>
                                                        </div>
                                                    </div>

                                                    <div className="funding-detail">
                                                        <span className="detail-note">
                                                            {fundingData.smallDonorPercentage.toFixed(0)}% {t('fromSmallDonors')}
                                                        </span>
                                                    </div>
                                                </div>

                                                {/* Industry Ties */}
                                                {fundingTies && fundingTies.topIndustries.length > 0 && (
                                                    <div className="detail-section">
                                                        <h4 className="section-title">{t('topIndustries')}</h4>
                                                        <div className="industry-list">
                                                            {fundingTies.topIndustries.map((ind, i) => (
                                                                <div key={i} className="industry-item">
                                                                    <span className="industry-name">{ind.name}</span>
                                                                    <span className="industry-amount">{formatMoney(ind.amount)}</span>
                                                                </div>
                                                            ))}
                                                        </div>
                                                    </div>
                                                )}

                                                {/* Outcome Prediction */}
                                                {outcomePrediction && (
                                                    <div className="detail-section prediction-section">
                                                        <h4 className="section-title">{t('likelyOutcome')}</h4>
                                                        <div className="prediction-meter">
                                                            <div className="meter-label">{t('winProbability')}</div>
                                                            <div className="meter-bar">
                                                                <div
                                                                    className="meter-fill"
                                                                    style={{
                                                                        width: `${outcomePrediction.winProbability}%`,
                                                                        background: outcomePrediction.winProbability > 60 ? '#22c55e' :
                                                                            outcomePrediction.winProbability > 40 ? '#f59e0b' : '#ef4444'
                                                                    }}
                                                                />
                                                            </div>
                                                            <span className="meter-value">{outcomePrediction.winProbability}%</span>
                                                        </div>

                                                        <div className="prediction-factors">
                                                            {outcomePrediction.factors.map((factor, i) => (
                                                                <div key={i} className={`factor-item ${factor.impact}`}>
                                                                    <span className="factor-indicator">
                                                                        {factor.impact === 'positive' ? '+' : factor.impact === 'negative' ? '-' : '~'}
                                                                    </span>
                                                                    <div className="factor-content">
                                                                        <span className="factor-name">{factor.factor}</span>
                                                                        <span className="factor-desc">{factor.description}</span>
                                                                    </div>
                                                                </div>
                                                            ))}
                                                        </div>
                                                    </div>
                                                )}
                                            </>
                                        )}

                                        {!loadingFunding && !fundingData && selectedCandidateForFunding && (
                                            <div className="no-data">{t('noData')}</div>
                                        )}

                                        {!selectedCandidateForFunding && (
                                            <div className="no-data">Select a candidate to view funding data</div>
                                        )}
                                    </motion.div>
                                )}

                                {activeTab === 'promises' && (
                                    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="promises-tab">
                                        {relevantPromises.length > 0 ? (
                                            <>
                                                <div className="politician-selector">
                                                    {relevantPromises.map(p => (
                                                        <button
                                                            key={p.politician}
                                                            className={`politician-btn ${selectedPolitician === p.politician ? 'active' : ''}`}
                                                            onClick={() => setSelectedPolitician(
                                                                selectedPolitician === p.politician ? null : p.politician
                                                            )}
                                                        >
                                                            {p.politician}
                                                        </button>
                                                    ))}
                                                </div>

                                                {relevantPromises
                                                    .filter(p => !selectedPolitician || p.politician === selectedPolitician)
                                                    .map(record => (
                                                        <div key={record.politician} className="promise-record">
                                                            <div className="promise-header">
                                                                <span className="promise-name">{record.politician}</span>
                                                                <span className="promise-term">{record.term}</span>
                                                            </div>
                                                            <div className="promises-list">
                                                                {record.promises.map((p, i) => (
                                                                    <div key={i} className="promise-item">
                                                                        <div className="promise-issue">
                                                                            <span className="issue-label">{p.issue}</span>
                                                                            <span
                                                                                className="delivery-status"
                                                                                style={{ background: getDeliveryColor(p.delivered) }}
                                                                            >
                                                                                {t(p.delivered === 'In Progress' ? 'inProgress' : p.delivered.toLowerCase())}
                                                                            </span>
                                                                        </div>
                                                                        <div className="promise-text">{p.promised}</div>
                                                                        <div className="promise-details">{p.details}</div>
                                                                    </div>
                                                                ))}
                                                            </div>
                                                        </div>
                                                    ))}
                                            </>
                                        ) : (
                                            <div className="no-data">
                                                No promise records available for this district's candidates.
                                            </div>
                                        )}
                                    </motion.div>
                                )}
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* OpenClaw Chat Panel */}
                <AnimatePresence>
                    {showChat && (
                        <motion.div
                            className="chat-panel glass-card"
                            initial={{ opacity: 0, x: 300 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: 300 }}
                        >
                            <div className="chat-header">
                                <h3>OpenClaw AI</h3>
                                <button className="close-btn" onClick={() => setShowChat(false)}>x</button>
                            </div>
                            <div className="chat-messages">
                                {chatMessages.length === 0 && (
                                    <div className="chat-welcome">
                                        <p>Hi! I'm OpenClaw, your civic engagement AI.</p>
                                        <p>Ask me about candidates, funding, or say "Contact Nancy Pelosi about housing"</p>
                                    </div>
                                )}
                                {chatMessages.map((msg, i) => (
                                    <div key={i} className={`chat-message ${msg.role}`}>
                                        {msg.content}
                                    </div>
                                ))}
                                {chatLoading && (
                                    <div className="chat-message assistant loading">
                                        <div className="loading-dots">
                                            <span></span><span></span><span></span>
                                        </div>
                                    </div>
                                )}
                            </div>
                            <div className="chat-input-area">
                                <input
                                    type="text"
                                    className="chat-input"
                                    placeholder="Ask about candidates, funding, or request to contact..."
                                    value={chatInput}
                                    onChange={e => setChatInput(e.target.value)}
                                    onKeyDown={e => e.key === 'Enter' && sendChatMessage()}
                                />
                                <button className="chat-send" onClick={sendChatMessage} disabled={chatLoading}>
                                    Send
                                </button>
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>

                {/* Chat Toggle Button */}
                <button
                    className={`chat-toggle ${showChat ? 'active' : ''}`}
                    onClick={() => setShowChat(!showChat)}
                >
                    <span className="chat-icon">AI</span>
                </button>

                {/* Contact Candidate Modal */}
                <AnimatePresence>
                    {showContactModal && contactCandidate && (
                        <motion.div
                            className="contact-modal-overlay"
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                            onClick={() => setShowContactModal(false)}
                        >
                            <motion.div
                                className="contact-modal glass-card"
                                initial={{ scale: 0.9, opacity: 0 }}
                                animate={{ scale: 1, opacity: 1 }}
                                exit={{ scale: 0.9, opacity: 0 }}
                                onClick={e => e.stopPropagation()}
                            >
                                <h3>Contact {contactCandidate}</h3>
                                <div className="contact-form">
                                    <input
                                        type="text"
                                        placeholder="Your Name"
                                        value={contactForm.name}
                                        onChange={e => setContactForm(f => ({ ...f, name: e.target.value }))}
                                    />
                                    <input
                                        type="email"
                                        placeholder="Your Email (for reply)"
                                        value={contactForm.email}
                                        onChange={e => setContactForm(f => ({ ...f, email: e.target.value }))}
                                    />
                                    <input
                                        type="text"
                                        placeholder="Your Address (to show you're a constituent)"
                                        value={contactForm.address}
                                        onChange={e => setContactForm(f => ({ ...f, address: e.target.value }))}
                                    />
                                    <input
                                        type="text"
                                        placeholder="Subject"
                                        value={contactForm.subject}
                                        onChange={e => setContactForm(f => ({ ...f, subject: e.target.value }))}
                                    />
                                    <textarea
                                        placeholder="Your message..."
                                        rows={6}
                                        value={contactForm.message}
                                        onChange={e => setContactForm(f => ({ ...f, message: e.target.value }))}
                                    />
                                    <div className="contact-actions">
                                        <button
                                            className="cancel-btn"
                                            onClick={() => setShowContactModal(false)}
                                        >
                                            Cancel
                                        </button>
                                        <button
                                            className="send-btn"
                                            onClick={handleContactSubmit}
                                            disabled={contactSending || !contactForm.name || !contactForm.subject || !contactForm.message}
                                        >
                                            {contactSending ? 'Sending...' : 'Send Message'}
                                        </button>
                                    </div>
                                </div>
                            </motion.div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>
        </div>
    );
}
