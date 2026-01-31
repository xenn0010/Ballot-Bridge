import { motion } from 'framer-motion'
import { FileText, MessageCircle, AlertTriangle, DollarSign, TrendingUp, Radio } from 'lucide-react'

// Mock Data for "Noise"
const NOISE_ITEMS = [
    { type: 'news', text: "BREAKING: Senator Smith denies allegations...", icon: Radio, color: "text-red-400" },
    { type: 'social', text: "@PoliticBot: Why isn't anyone talking about the...", icon: MessageCircle, color: "text-blue-400" },
    { type: 'finance', text: "TechCorp stock jumps 5% after bill passed", icon: TrendingUp, color: "text-green-400" },
    { type: 'alert', text: "Lobbying Spend Alert: $2.5M injected", icon: AlertTriangle, color: "text-yellow-400" },
    { type: 'opinion', text: "Opinion: This is the end of democracy as we...", icon: FileText, color: "text-white/60" },
    { type: 'social', text: "Just vote for the one who promised to...", icon: MessageCircle, color: "text-blue-400" },
    { type: 'news', text: "New regulation proposed for AI safety...", icon: Radio, color: "text-red-400" },
    { type: 'finance', text: "PharmaGroup donation link found", icon: DollarSign, color: "text-green-400" },
]

export default function NoiseStream() {
    return (
        <div className="relative w-full py-20 overflow-hidden bg-black/50 backdrop-blur-sm border-t border-white/10">
            <div className="absolute inset-0 bg-gradient-to-b from-transparent via-red-900/10 to-transparent pointer-events-none" />

            <div className="container mx-auto px-4 relative z-10 text-center mb-10">
                <h2 className="text-3xl md:text-5xl font-serif italic mb-4">Too much noise. Not enough signal.</h2>
                <p className="text-white/60 max-w-xl mx-auto">
                    The modern information landscape is designed to overwhelm, not inform.
                    Shadow incentives bury the truth under a mountain of emotionally charged content.
                </p>
            </div>

            {/* Chaos Stream */}
            <div className="relative h-[400px] w-full overflow-hidden mask-linear-fade">
                {/* Multiple rows moving at different speeds */}
                {[0, 1, 2].map((row) => (
                    <motion.div
                        key={row}
                        className="flex gap-4 absolute left-0"
                        style={{ top: `${row * 33}%` }}
                        animate={{ x: row % 2 === 0 ? ["0%", "-50%"] : ["-50%", "0%"] }}
                        transition={{
                            repeat: Infinity,
                            ease: "linear",
                            duration: 20 + row * 5
                        }}
                    >
                        {[...NOISE_ITEMS, ...NOISE_ITEMS, ...NOISE_ITEMS].map((item, i) => (
                            <div key={i} className="flex items-center gap-3 bg-white/5 border border-white/10 px-6 py-4 rounded-full min-w-[300px] backdrop-blur-md hover:bg-white/10 transition-colors cursor-pointer">
                                <item.icon className={`w-4 h-4 ${item.color}`} />
                                <span className="text-sm font-medium text-white/80 whitespace-nowrap overflow-hidden text-ellipsis max-w-[250px]">{item.text}</span>
                            </div>
                        ))}
                    </motion.div>
                ))}
            </div>

            <div className="absolute bottom-0 left-0 w-full h-32 bg-gradient-to-t from-black to-transparent z-20" />
        </div>
    )
}
