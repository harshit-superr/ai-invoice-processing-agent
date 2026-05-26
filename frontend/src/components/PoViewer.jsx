import { useEffect, useState } from "react";
import { Database, RefreshCw, ChevronDown, ChevronUp } from "lucide-react";
import { getPOs } from "../api/client";

function StatusPill({ status }) {
    const cls =
        status === "OPEN" ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
            : status === "PARTIALLY_PAID" ? "bg-amber-500/10 text-amber-400 border-amber-500/20"
                : "bg-gray-700/30 text-gray-500 border-gray-700/40";
    return (
        <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold border ${cls}`}>
            {status}
        </span>
    );
}

function ProgressBar({ paid, total }) {
    const pct = total > 0 ? Math.min(100, (paid / total) * 100) : 0;
    const colour = pct >= 100 ? "bg-gray-600" : pct > 0 ? "bg-amber-500" : "bg-emerald-500";
    return (
        <div className="w-full h-1.5 bg-gray-800 rounded-full overflow-hidden">
            <div className={`h-full ${colour} transition-all duration-300`} style={{ width: `${pct}%` }} />
        </div>
    );
}

export default function PoViewer({ refreshTrigger }) {
    const [pos, setPos] = useState([]);
    const [loading, setLoading] = useState(false);
    const [open, setOpen] = useState(false);

    const load = async () => {
        setLoading(true);
        try {
            const res = await getPOs();
            setPos(res.data.pos || []);
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { load(); }, [refreshTrigger]);

    const openCount = pos.filter((p) => p.status === "OPEN").length;
    const partialCount = pos.filter((p) => p.status === "PARTIALLY_PAID").length;
    const closedCount = pos.filter((p) => p.status === "CLOSED").length;

    return (
        <div className="card space-y-3">
            <div className="flex items-center justify-between">
                <button
                    onClick={() => setOpen((o) => !o)}
                    className="flex items-center gap-2 text-sm font-semibold text-gray-200 hover:text-gray-100"
                >
                    <Database className="w-4 h-4 text-brand-500" />
                    PO Master
                    <span className="text-xs text-gray-600 font-normal">
                        ({pos.length} total · {openCount} open · {partialCount} partial · {closedCount} closed)
                    </span>
                    {open ? <ChevronUp className="w-3.5 h-3.5 text-gray-500" /> : <ChevronDown className="w-3.5 h-3.5 text-gray-500" />}
                </button>
                <button
                    onClick={load}
                    className="flex items-center gap-1.5 text-xs text-gray-500 hover:text-gray-300 transition-colors"
                >
                    <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
                </button>
            </div>

            {open && (
                <div className="overflow-x-auto -mx-1">
                    <table className="w-full text-left">
                        <thead>
                            <tr className="text-[10px] uppercase tracking-wider text-gray-600">
                                <th className="pb-2 px-3">PO #</th>
                                <th className="pb-2 px-3">Vendor</th>
                                <th className="pb-2 px-3 text-right">Total</th>
                                <th className="pb-2 px-3 text-right">Paid</th>
                                <th className="pb-2 px-3 text-right">Remaining</th>
                                <th className="pb-2 px-3 w-32">Progress</th>
                                <th className="pb-2 px-3">Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            {pos.map((po) => {
                                const remaining = po.total_amount - (po.paid_amount || 0);
                                return (
                                    <tr key={po.po_number} className="border-t border-gray-800">
                                        <td className="py-2 px-3 text-xs text-gray-300 font-mono">{po.po_number}</td>
                                        <td className="py-2 px-3 text-xs text-gray-400">{po.vendor_name}</td>
                                        <td className="py-2 px-3 text-xs text-gray-400 text-right tabular-nums">
                                            ₹{Number(po.total_amount).toLocaleString("en-IN")}
                                        </td>
                                        <td className="py-2 px-3 text-xs text-gray-500 text-right tabular-nums">
                                            ₹{Number(po.paid_amount || 0).toLocaleString("en-IN")}
                                        </td>
                                        <td className="py-2 px-3 text-xs text-gray-300 text-right tabular-nums">
                                            ₹{Number(remaining).toLocaleString("en-IN")}
                                        </td>
                                        <td className="py-2 px-3">
                                            <ProgressBar paid={po.paid_amount || 0} total={po.total_amount} />
                                        </td>
                                        <td className="py-2 px-3"><StatusPill status={po.status} /></td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}
