import { useEffect, useState } from "react";
import { CheckCircle2, AlertTriangle, XCircle, Clock, Zap, ExternalLink } from "lucide-react";
import { getConfig } from "../api/client";
import { buildTraceUrl } from "../utils/langsmith";

const CONFIG = {
    APPROVED: {
        icon: CheckCircle2,
        iconColor: "text-emerald-400",
        bg: "bg-emerald-500/5",
        border: "border-emerald-500/20",
        labelClass: "badge-approved",
    },
    FLAGGED: {
        icon: AlertTriangle,
        iconColor: "text-amber-400",
        bg: "bg-amber-500/5",
        border: "border-amber-500/20",
        labelClass: "badge-flagged",
    },
    REJECTED: {
        icon: XCircle,
        iconColor: "text-red-400",
        bg: "bg-red-500/5",
        border: "border-red-500/20",
        labelClass: "badge-rejected",
    },
};

// Cache the config across mounts.
let _config = null;

export default function DecisionCard({ decision }) {
    const [cfg, setCfg] = useState(_config);

    useEffect(() => {
        if (_config) return;
        getConfig().then((r) => {
            _config = r.data;
            setCfg(r.data);
        }).catch(() => { });
    }, []);

    if (!decision) return null;

    const styles = CONFIG[decision.decision] || CONFIG.FLAGGED;
    const Icon = styles.icon;

    const traceUrl = buildTraceUrl(cfg, decision.langsmith_run_id);

    return (
        <div className={`rounded-xl border p-4 space-y-3 ${styles.bg} ${styles.border}`}>
            <div className="flex items-center gap-3">
                <Icon className={`w-6 h-6 ${styles.iconColor}`} />
                <span className={styles.labelClass}>{decision.decision}</span>
            </div>
            <p className="text-xs text-gray-300 leading-relaxed">{decision.reason}</p>
            <div className="flex items-center flex-wrap gap-4 pt-1 border-t border-white/5">
                <div className="flex items-center gap-1.5 text-xs text-gray-500">
                    <Zap className="w-3 h-3" />
                    Confidence: {decision.confidence_score != null
                        ? `${(decision.confidence_score * 100).toFixed(0)}%`
                        : "—"}
                </div>
                <div className="flex items-center gap-1.5 text-xs text-gray-500">
                    <Clock className="w-3 h-3" />
                    {decision.processing_ms != null
                        ? `${(decision.processing_ms / 1000).toFixed(1)}s`
                        : "—"}
                </div>
                {traceUrl && (
                    <a
                        href={traceUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        title="Opens the project run list — your latest run is at the top"
                        className="flex items-center gap-1.5 text-xs text-brand-500 hover:text-brand-400 ml-auto"
                    >
                        <ExternalLink className="w-3 h-3" />
                        View runs in LangSmith
                    </a>
                )}
            </div>
        </div>
    );
}
