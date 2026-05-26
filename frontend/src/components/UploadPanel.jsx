import { useState, useRef } from "react";
import { Upload, FileText, Loader2, AlertCircle, Download } from "lucide-react";
import { runInvoice } from "../api/client";

const DEMO_PDFS = [
    { file: "clean_invoice.pdf",       label: "Clean",         expected: "APPROVED" },
    { file: "scanned_invoice.pdf",     label: "Scanned (OCR)", expected: "FLAGGED"  },
    { file: "duplicate_invoice.pdf",   label: "Duplicate",     expected: "REJECTED" },
    { file: "missing_po_invoice.pdf",  label: "Fuzzy match",   expected: "FLAGGED"  },
    { file: "partial_po_invoice.pdf",  label: "PO overage",    expected: "REJECTED" },
];

const PILL_CLASS = {
    APPROVED: "text-emerald-400/80",
    FLAGGED:  "text-amber-400/80",
    REJECTED: "text-red-400/80",
};

export default function UploadPanel({ onRunStarted }) {
    const [dragging, setDragging] = useState(false);
    const [file, setFile] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);
    const inputRef = useRef(null);

    const handleFile = (f) => {
        if (!f) return;
        if (f.type !== "application/pdf") {
            setError("Only PDF files are accepted.");
            return;
        }
        setError(null);
        setFile(f);
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setDragging(false);
        handleFile(e.dataTransfer.files[0]);
    };

    const handleRun = async () => {
        if (!file || loading) return;
        setLoading(true);
        setError(null);
        try {
            const res = await runInvoice(file);
            onRunStarted(res.data.run_id, file.name);
            setFile(null);
        } catch (err) {
            setError(err?.response?.data?.detail || "Failed to start run. Is the backend running?");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="card space-y-4">
            <div className="flex items-center gap-2 mb-1">
                <div className="w-7 h-7 rounded-lg bg-brand-500/20 flex items-center justify-center">
                    <Upload className="w-4 h-4 text-brand-500" />
                </div>
                <h2 className="text-sm font-semibold text-gray-200">Upload Invoice</h2>
            </div>

            {/* Drop zone */}
            <div
                onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
                onDragLeave={() => setDragging(false)}
                onDrop={handleDrop}
                onClick={() => !file && inputRef.current?.click()}
                className={`
          relative border-2 border-dashed rounded-xl p-8 text-center cursor-pointer
          transition-all duration-200
          ${dragging
                        ? "border-brand-500 bg-brand-500/5"
                        : file
                            ? "border-gray-700 bg-gray-800/50 cursor-default"
                            : "border-gray-700 hover:border-gray-600 hover:bg-gray-800/30"
                    }
        `}
            >
                <input
                    ref={inputRef}
                    type="file"
                    accept="application/pdf"
                    className="hidden"
                    onChange={(e) => handleFile(e.target.files[0])}
                />

                {file ? (
                    <div className="flex flex-col items-center gap-2">
                        <div className="w-10 h-10 rounded-lg bg-brand-500/20 flex items-center justify-center">
                            <FileText className="w-5 h-5 text-brand-500" />
                        </div>
                        <p className="text-sm font-medium text-gray-200">{file.name}</p>
                        <p className="text-xs text-gray-500">{(file.size / 1024).toFixed(1)} KB</p>
                        <button
                            onClick={(e) => { e.stopPropagation(); setFile(null); }}
                            className="text-xs text-gray-500 hover:text-gray-300 underline mt-1"
                        >
                            Remove
                        </button>
                    </div>
                ) : (
                    <div className="flex flex-col items-center gap-2">
                        <div className="w-10 h-10 rounded-full bg-gray-800 flex items-center justify-center">
                            <Upload className="w-5 h-5 text-gray-500" />
                        </div>
                        <p className="text-sm text-gray-400">
                            Drop a PDF here or <span className="text-brand-500 font-medium">browse</span>
                        </p>
                        <p className="text-xs text-gray-600">Supports text PDFs and scanned images</p>
                    </div>
                )}
            </div>

            {/* Error */}
            {error && (
                <div className="flex items-start gap-2 text-xs text-red-400 bg-red-500/10
                        border border-red-500/20 rounded-lg px-3 py-2">
                    <AlertCircle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
                    {error}
                </div>
            )}

            {/* Run button */}
            <button
                onClick={handleRun}
                disabled={!file || loading}
                className={`
          w-full py-2.5 rounded-lg text-sm font-semibold transition-all duration-150
          flex items-center justify-center gap-2
          ${file && !loading
                        ? "bg-brand-500 hover:bg-brand-600 text-white shadow-lg shadow-brand-500/20"
                        : "bg-gray-800 text-gray-600 cursor-not-allowed"
                    }
        `}
            >
                {loading ? (
                    <><Loader2 className="w-4 h-4 animate-spin" /> Running agent...</>
                ) : (
                    <><Upload className="w-4 h-4" /> Run Agent</>
                )}
            </button>

            {/* Demo invoices */}
            <div className="pt-2 border-t border-gray-800/60">
                <p className="text-[10px] uppercase tracking-wider text-gray-600 mb-2">
                    Try a demo invoice
                </p>
                <div className="flex flex-wrap gap-1.5">
                    {DEMO_PDFS.map((d) => (
                        <a
                            key={d.file}
                            href={`/test-invoices/${d.file}`}
                            download
                            title={`Expected: ${d.expected}`}
                            className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] bg-gray-800/60 hover:bg-gray-800 border border-gray-800 hover:border-gray-700 text-gray-400 hover:text-gray-200 transition-colors"
                        >
                            <Download className="w-2.5 h-2.5" />
                            {d.label}
                            <span className={PILL_CLASS[d.expected] || "text-gray-500"}>· {d.expected}</span>
                        </a>
                    ))}
                </div>
                <p className="text-[10px] text-gray-600 mt-1.5">
                    Download, then drop it in above.
                </p>
            </div>
        </div>
    );
}