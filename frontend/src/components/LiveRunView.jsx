import { useEffect } from "react";
import { CheckCircle2, Loader2, XCircle, AlertTriangle, Circle, Zap } from "lucide-react";
import { useSSE } from "../hooks/useSSE";
import DecisionCard from "./DecisionCard";

const NODES = [
    { key: "parse", label: "Parse PDF", desc: "Extract raw text" },
    { key: "extract", label: "Extract Fields", desc: "Gemini Flash Lite → JSON" },
    { key: "match", label: "Match PO", desc: "Lookup purchase order" },
    { key: "validate", label: "Validate", desc: "Run business rules" },
    { key: "decide", label: "Final Decision", desc: "Log + output" },
];

function nodeStatus(events, nodeKey) {
    const nodeEvents = events.filter((e) => e.node === nodeKey);
    if (!nodeEvents.length) return "pending";
    const last = nodeEvents[nodeEvents.length - 1];
    if (last.status === "complete") return "complete";
    if (last.status === "error") return "error";
    if (last.status === "skipped") return "skipped";
    return "running";
}

function nodeDuration(events, nodeKey) {
    const nodeEvents = events.filter((e) => e.node === nodeKey && e.ts_ms);
    if (nodeEvents.length < 2) return null;
    const first = nodeEvents[0].ts_ms;
    const last = nodeEvents[nodeEvents.length - 1].ts_ms;
    const ms = last - first;
    if (ms <= 0) return null;
    return ms < 1000 ? `${ms}ms` : `${(ms / 1000).toFixed(1)}s`;
}

function nodeDetail(events, nodeKey) {
    const nodeEvents = events.filter((e) => e.node === nodeKey);
    if (!nodeEvents.length) return null;
    const last = nodeEvents[nodeEvents.length - 1];

    if (nodeKey === "parse") {
        if (last.method) return `Method: ${last.method} · Confidence: ${(last.confidence * 100).toFixed(0)}%`;
        return last.message || null;
    }
    if (nodeKey === "extract") {
        if (last.fields) {
            const f = last.fields;
            return [
                f.invoice_number && `#${f.invoice_number}`,
                f.vendor_name,
                f.total_amount && `₹${Number(f.total_amount).toLocaleString("en-IN")}`,
                f.po_reference && `PO: ${f.po_reference}`,
            ].filter(Boolean).join(" · ");
        }
        return last.message || null;
    }
    if (nodeKey === "match") {
        if (last.po_number) {
            return `${last.method === "fuzzy" ? "Fuzzy" : "Exact"} match: ${last.po_number} · ${last.po_vendor} · ${(last.confidence * 100).toFixed(0)}%`;
        }
        return last.message || null;
    }
    if (nodeKey === "validate") {
        if (last.early_exit) return `Early exit → failed rule: ${last.failed_rule}`;
        if (last.all_passed) return "All rules passed";
        return last.message || null;
    }
    if (nodeKey === "decide") {
        if (last.decision) return `${last.decision} · ${last.processing_ms}ms total`;
        return last.message || null;
    }
    return last.message || null;
}

function CacheBadge({ events }) {
    const extractDone = events.find(
        (e) => e.node === "extract" && e.status === "complete" && e.cached
    );
    if (!extractDone) return null;
    return (
        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[9px] font-semibold bg-purple-500/10 text-purple-300 border border-purple-500/20 ml-2">
            <Zap className="w-2.5 h-2.5" /> cached
        </span>
    );
}

function StepIcon({ status }) {
    if (status === "complete") return <CheckCircle2 className="w-5 h-5 text-emerald-400" />;
    if (status === "running") return <Loader2 className="w-5 h-5 text-blue-400 animate-spin" />;
    if (status === "error") return <XCircle className="w-5 h-5 text-red-400" />;
    if (status === "skipped") return <AlertTriangle className="w-5 h-5 text-amber-400" />;
    return <Circle className="w-5 h-5 text-gray-700" />;
}

export default function LiveRunView({ runId, filename, onDone }) {
    const { events, done, decision } = useSSE(runId);

    // Bubble up completion so the parent can refresh dashboard + PO viewer.
    useEffect(() => {
        if (done && onDone) onDone();
    }, [done]);

    const activeNode = NODES.find(
        (n) => nodeStatus(events, n.key) === "running"
    )?.key;

    return (
        <div className="card space-y-5">
            <div>
                <h2 className="text-sm font-semibold text-gray-200">Live Run</h2>
                <p className="text-xs text-gray-500 mt-0.5 truncate">{filename}</p>
            </div>

            <div className="space-y-1">
                {NODES.map((node, i) => {
                    const status = nodeStatus(events, node.key);
                    const detail = nodeDetail(events, node.key);
                    const duration = nodeDuration(events, node.key);
                    const isActive = status === "running";

                    return (
                        <div key={node.key}>
                            <div
                                className={`
                                    flex items-start gap-3 rounded-lg px-3 py-2.5 transition-all duration-300
                                    ${isActive ? "bg-blue-500/5 border border-blue-500/20" : "border border-transparent"}
                                `}
                            >
                                <div className="mt-0.5 flex-shrink-0">
                                    <StepIcon status={status} />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap">
                                        <span className={`text-xs font-semibold ${
                                            status === "complete" ? "text-gray-200"
                                                : status === "running" ? "text-blue-300"
                                                    : status === "error" ? "text-red-400"
                                                        : "text-gray-600"
                                        }`}>
                                            {node.label}
                                        </span>
                                        <span className="text-xs text-gray-700">{node.desc}</span>
                                        {node.key === "extract" && <CacheBadge events={events} />}
                                    </div>
                                    {detail && (
                                        <p className="text-xs text-gray-500 mt-0.5 truncate">{detail}</p>
                                    )}
                                </div>
                                <div className="flex flex-col items-end gap-0.5 flex-shrink-0">
                                    {duration && (
                                        <span className="text-[10px] text-gray-500 tabular-nums">{duration}</span>
                                    )}
                                    <span className="text-[10px] text-gray-700">
                                        {String(i + 1).padStart(2, "0")}
                                    </span>
                                </div>
                            </div>

                            {i < NODES.length - 1 && (
                                <div className="ml-5 w-px h-2 bg-gray-800" />
                            )}
                        </div>
                    );
                })}
            </div>

            {done && decision && <DecisionCard decision={decision} />}

            {!done && !activeNode && events.length === 0 && (
                <div className="flex items-center gap-2 text-xs text-gray-600">
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    Waiting for agent to start...
                </div>
            )}
        </div>
    );
}
