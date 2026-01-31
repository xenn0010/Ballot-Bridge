import { useState } from 'react'
import { motion } from 'framer-motion'
import Dashboard from './components/Dashboard'
import './App.css'

const fundingSources = [
    { name: "Global Logistics PAC", amount: "$850,000", type: "PAC" },
    { name: "Private Equity Forum", amount: "$1.2M", type: "Industrial" },
    { name: "Individual Donors", amount: "$420K", type: "Retail" },
    { name: "Energy Reform Group", amount: "$940,000", type: "Lobby" },
    { name: "Digital Tech Coalition", amount: "$600,000", type: "PAC" },
    { name: "Agri-Business Union", amount: "$300,000", type: "Industrial" },
    { name: "Healthcare Alliance", amount: "$1.5M", type: "Lobby" },
    { name: "Telecom United", amount: "$780,000", type: "PAC" },
    { name: "Defense Systems Inc", amount: "$2.1M", type: "Contractor" },
];

function App() {
    const [showDashboard, setShowDashboard] = useState(false);

    if (showDashboard) {
        return <Dashboard onBack={() => setShowDashboard(false)} />;
    }

    return (
        <>
            {/* Hero Section */}
            <div className="anything-container">
                {/* Hero Background */}
                <div className="hero-background" />

                {/* Navigation */}
                <div className="floating-nav-container">
                    <nav className="pill-nav glass-card">
                        <div className="nav-logo">
                            <span className="brand-serif">Ballot</span>
                            <span className="brand-sans">Bridge</span>
                        </div>
                        <div className="nav-items">
                            <span className="nav-link">Claims</span>
                            <span className="nav-link">Money Trail</span>
                            <span className="nav-link">Trade-offs</span>
                        </div>
                        <div className="motto-text-pill brand-sans">BE INFORMED</div>
                    </nav>
                </div>

                {/* Hero Content */}
                <main className="hero-stack">
                    <h1 className="hero-brand-mark">
                        <span className="brand-serif">Ballot</span><span className="brand-sans">Bridge</span>
                    </h1>
                    <p className="hero-subheadline">
                        The premium agentic platform to decode political shadow incentives from San Francisco to DC. Clarity before choice.
                    </p>
                    <div className="hero-buttons-wrapper">
                        <button className="cta-button primary-pill" onClick={() => setShowDashboard(true)}>Start Scan</button>
                        <button className="cta-button secondary-pill">Learn More</button>
                    </div>
                </main>
            </div>

            {/* Noise Section - White Background */}
            <section className="noise-section">
                <div className="noise-content">
                    <motion.div
                        className="noise-text"
                        initial={{ opacity: 0, x: -50 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        viewport={{ once: true, margin: "-100px" }}
                        transition={{ duration: 0.8, ease: "easeOut" }}
                    >
                        <div className="status-pill-small">SECTION 02 / NOISE ANALYSIS</div>
                        <h2 className="noise-headline">
                            <span className="brand-serif">Too much</span>{' '}
                            <span className="brand-sans">information</span>
                        </h2>
                        <p className="noise-subtext">
                            is making you not think clearly.
                        </p>
                    </motion.div>

                    <motion.div
                        className="noise-image-wrapper"
                        initial={{ opacity: 0, scale: 0.9, y: 30 }}
                        whileInView={{ opacity: 1, scale: 1, y: 0 }}
                        viewport={{ once: true, margin: "-100px" }}
                        transition={{ duration: 0.8, delay: 0.2, ease: "easeOut" }}
                    >
                        <div className="image-depth-plate">
                            <img src="/noise-overload.jpg" alt="Information overload illustration" className="noise-image" />
                        </div>
                    </motion.div>
                </div>
            </section>

            {/* Candidate Section - Black Background */}
            <section className="candidate-section">
                <div className="candidate-grid">
                    <motion.div
                        className="candidate-narrative"
                        initial={{ opacity: 0, x: -30 }}
                        whileInView={{ opacity: 1, x: 0 }}
                        transition={{ duration: 0.8 }}
                    >
                        <div className="status-pill-gold">SECTION 03 / FINANCIAL TRANSPARENCY</div>
                        <h2 className="candidate-title">
                            <span className="brand-serif">Know your</span>{' '}
                            <span className="brand-sans">candidate better</span>
                        </h2>
                        <p className="candidate-description">
                            We pull back the curtain on funding sources that often remain hidden in the noise of
                            traditional reporting.
                        </p>

                        <div className="candidate-image-container">
                            <img src="/candidates.jpg" alt="Candidate Analysis Frames" className="candidates-visual" />
                        </div>
                    </motion.div>

                    <div className="funding-side-panel">
                        <div className="stream-overlay"></div>
                        <div className="funding-stream">
                            <motion.div
                                className="stream-inner"
                                animate={{ y: ["0%", "-50%"] }}
                                transition={{
                                    duration: 20,
                                    repeat: Infinity,
                                    ease: "linear"
                                }}
                            >
                                {[...fundingSources, ...fundingSources].map((item, index) => (
                                    <div key={index} className="funding-card">
                                        <div className="card-header">
                                            <span className="source-type">{item.type}</span>
                                            <span className="source-amount">{item.amount}</span>
                                        </div>
                                        <div className="source-name">{item.name}</div>
                                        <div className="card-footer">TRANSACTION VERIFIED BY CLAWDBOT</div>
                                    </div>
                                ))}
                            </motion.div>
                        </div>
                    </div>
                </div>
            </section>
        </>
    )
}

export default App
