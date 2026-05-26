import { useEffect, useState } from "react";
import { getRuns, getStats, getConfig } from "../api/client";
import { buildTraceUrl } from "../utils/langsmith";
import { RefreshCw, ChevronDown, ChevronUp, CheckCircle2, XCircle, ExternalLink } from "lucide-react";

// Module-level cache so multiple components share the same config fetch
let _config = null;

function DecisionBadge({ decision }) {
    if (decision === "APPROVED") return <span className="badge-approved">✓ Approved</span>;
    if (decision === "FLAGGED") return <span className="badge-flagged">⚠ Flagged</span>;
    if (decision === "REJECTED") return <span className="badge-rejected">✕ Rejected</span>;
    return <span className="badge-processing">● Processing</span>;
}

function StatCard({ label, value, sub }) {
    return (
        <div className="bg-gray-800/50 rounded-xl p-4 border border-gray-800">
            <p className="text-xs text-gray-500 mb-1">{label}</p>
            <p className="text-xl font-bold text-gray-100">{value ?? "—"}</p>
            {sub && <p className="text-xs text-gray-600 mt-0.5">{sub}</p>}
        </div>
    );
}

function RunRow({ run, cfg }) {
    const [open, setOpen] = useState(false);
    const fields = run.extracted_fields || {};
    const checks = run.validation_checks || [];

    const traceUrl = buildTraceUrl(cfg, run.langsmith_run_id);

    return (
        <>
            <tr
                className="border-t border-gray-800 hover:bg-gray-800/40 cursor-pointer transition-colors"
                onClick={() => setOpen((o) => !o)}
            >
                <td className="py-3 px-4 text-xs text-gray-500 font-mono">
                    {run.run_id?.slice(0, 8)}…
                </td>
                <td className="py-3 px-4 text-xs text-gray-400 max-w-[140px] truncate">
                    {run.invoice_filename || "—"}
                </td>
                <td className="py-3 px-4">
                    <DecisionBadge decision={run.decision} />
                </td>
                <td className="py-3 px-4 text-xs text-gray-400">
                    {run.confidence_score != null
                        ? `${(run.confidence_score * 100).toFixed(0)}%`
                        : "—"}
                </td>
                <td className="py-3 px-4 text-xs text-gray-500">
                    {run.matched_po || "—"}
                </td>
                <td className="py-3 px-4 text-xs text-gray-600">
                    {run.processing_ms ? `${(run.processing_ms / 1000).toFixed(1)}s` : "—"}
                </td>
                <td className="py-3 px-4 text-xs text-gray-700">
                    {run.timestamp ? new Date(run.timestamp).toLocaleString() : "—"}
                </td>
                <td className="py-3 px-4 text-gray-700">
                    {open
                        ? <ChevronUp className="w-3.5 h-3.5" />
                        : <ChevronDown className="w-3.5 h-3.5" />}
                </td>
            </tr>

            {/* Expanded detail row */}
            {open && (
                <tr className="bg-gray-900/60">
                    <td colSpan={8} className="px-4 py-3">
                        <div className="grid grid-cols-3 gap-5 text-xs">
                            {/* Reason + meta */}
                            <div className="space-y-3">
                                <div>
                                    <p className="text-gray-600 mb-1 uppercase tracking-wider text-[10px]">Reason</p>
                                    <p className="text-gray-300 leading-relaxed">{run.reason || "—"}</p>
                                </div>
                                {traceUrl && (
                                    <a
                                        href={traceUrl}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        title="Opens the project run list — find your run by timestamp"
                                        className="inline-flex items-center gap-1.5 text-xs text-brand-500 hover:text-brand-400"
                                    >
                                        <ExternalLink className="w-3 h-3" />
                                        View runs in LangSmith
                                    </a>
                                )}
                            </div>

                            {/* Extracted fields */}
                            <div>
                                <p className="text-gray-600 mb-1 uppercase tracking-wider text-[10px]">Extracted Fields</p>
                                <div className="space-y-0.5 text-gray-400">
                                    {fields.invoice_number && <p>Invoice #: {fields.invoice_number}</p>}
                                    {fields.vendor_name && <p>Vendor: {fields.vendor_name}</p>}
                                    {fields.total_amount && <p>Amount: ₹{Number(fields.total_amount).toLocaleString("en-IN")}</p>}
                                    {fields.po_reference && <p>PO Ref: {fields.po_reference}</p>}
                                    {fields.invoice_date && <p>Date: {fields.invoice_date}</p>}
                                    <p>Parse: {run.parse_method || "—"}</p>
                                    {run.po_match_method && <p>PO Match: {run.po_match_method}</p>}
                                </div>
                            </div>

                            {/* Validation checklist */}
                            <div>
                                <p className="text-gray-600 mb-1 uppercase tracking-wider text-[10px]">Validation Rules</p>
                                {checks.length === 0 ? (
                                    <p className="text-gray-600 italic">No rules evaluated</p>
                                ) : (
                                    <ul className="space-y-1">
                                        {checks.map((c, idx) => (
                                            <li key={idx} className="flex items-start gap-1.5">
                                                {c.passed
                                                    ? <CheckCircle2 className="w-3 h-3 text-emerald-400 mt-0.5 flex-shrink-0" />
                                                    : <XCircle className="w-3 h-3 text-red-400 mt-0.5 flex-shrink-0" />}
                                                <div className="flex-1 min-w-0">
                                                    <span className={`font-medium ${c.passed ? "text-gray-300" : "text-red-300"}`}>
                                                        {c.rule}
                                                    </span>
                                                    {c.detail && (
                                                        <span className="text-gray-500"> · {c.detail}</span>
                                                    )}
                                                </div>
                                            </li>
                                        ))}
                                    </ul>
                                )}
                            </div>
                        </div>
                    </td>
                </tr>
            )}
        </>
    );
}

export default function Dashboard({ refreshTrigger }) {
    const [runs, setRuns] = useState([]);
    const [stats, setStats] = useState(null);
    const [loading, setLoading] = useState(false);
    const [filter, setFilter] = useState("ALL");
    const [cfg, setCfg] = useState(_config);

    const load = async () => {
        setLoading(true);
        try {
            const [runsRes, statsRes] = await Promise.all([getRuns(), getStats()]);
            setRuns(runsRes.data.runs || []);
            setStats(statsRes.data);
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { load(); }, [refreshTrigger]);
    useEffect(() => {
        if (_config) return;
        getConfig().then((r) => { _config = r.data; setCfg(r.data); }).catch(() => { });
    }, []);

    const filtered = filter === "ALL"
        ? runs
        : runs.filter((r) => r.decision === filter);

    const approvalRate = stats?.total
        ? `${((stats.approved / stats.total) * 100).toFixed(0)}%`
        : "—";

    return (
        <div className="card space-y-5">
            {/* Header */}
            <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-gray-200">Run History</h2>
                <button
                    onClick={load}
                    className="flex items-center gap-1.5 text-xs text-gray-500 hover:text-gray-300 transition-colors"
                >
                    <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
                    Refresh
                </button>
            </div>

            {/* Stats */}
            {stats && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <StatCard label="Total Runs" value={stats.total} />
                    <StatCard label="Approval Rate" value={approvalRate} sub={`${stats.approved} approved`} />
                    <StatCard label="Flagged" value={stats.flagged} />
                    <StatCard
                        label="Avg Processing"
                        value={stats.avg_processing_ms
                            ? `${(stats.avg_processing_ms / 1000).toFixed(1)}s`
                            : "—"}
                    />
                </div>
            )}

            {/* Filter tabs */}
            <div className="flex gap-2">
                {["ALL", "APPROVED", "FLAGGED", "REJECTED"].map((f) => (
                    <button
                        key={f}
                        onClick={() => setFilter(f)}
                        className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${filter === f
                                ? "bg-brand-500 text-white"
                                : "bg-gray-800 text-gray-500 hover:text-gray-300"
                            }`}
                    >
                        {f}
                    </button>
                ))}
            </div>

            {/* Table */}
            {filtered.length === 0 ? (
                <p className="text-xs text-gray-600 py-4 text-center">
                    No runs yet. Upload an invoice to get started.
                </p>
            ) : (
                <div className="overflow-x-auto -mx-1">
                    <table className="w-full text-left">
                        <thead>
                            <tr className="text-[10px] uppercase tracking-wider text-gray-600">
                                <th className="pb-2 px-4">Run ID</th>
                                <th className="pb-2 px-4">File</th>
                                <th className="pb-2 px-4">Decision</th>
                                <th className="pb-2 px-4">Confidence</th>
                                <th className="pb-2 px-4">PO</th>
                                <th className="pb-2 px-4">Time</th>
                                <th className="pb-2 px-4">Timestamp</th>
                                <th className="pb-2 px-4"></th>
                            </tr>
                        </thead>
                        <tbody>
                            {filtered.map((run) => (
                                <RunRow key={run.run_id} run={run} cfg={cfg} />
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}