import { useState } from "react";
import UploadPanel from "./components/UploadPanel";
import LiveRunView from "./components/LiveRunView";
import Dashboard from "./components/Dashboard";
import PoViewer from "./components/PoViewer";
import { Zap } from "lucide-react";

export default function App() {
    const [activeRun, setActiveRun] = useState(null);
    const [dashboardTick, setDashboardTick] = useState(0);

    const handleRunStarted = (runId, filename) => {
        setActiveRun({ runId, filename });
    };

    const handleRunDone = () => {
        setTimeout(() => setDashboardTick((t) => t + 1), 1000);
    };

    return (
        <div className="min-h-screen bg-gray-950 text-gray-100">
            <header className="border-b border-gray-800/60 px-6 py-3 flex items-center gap-3">
                <div className="w-7 h-7 rounded-lg bg-blue-600 flex items-center justify-center">
                    <Zap className="w-4 h-4 text-white" />
                </div>
                <div>
                    <h1 className="text-sm font-bold text-gray-100 leading-none">AI AP Agent</h1>
                    <p className="text-[10px] text-gray-500 mt-0.5">Autonomous invoice processing · LangGraph + Gemini</p>
                </div>
                <div className="ml-auto flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                    <span className="text-xs text-gray-500">Live</span>
                </div>
            </header>

            <main className="max-w-6xl mx-auto px-4 py-6 space-y-5">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                    <UploadPanel onRunStarted={handleRunStarted} />
                    {activeRun ? (
                        <LiveRunView
                            runId={activeRun.runId}
                            filename={activeRun.filename}
                            onDone={handleRunDone}
                        />
                    ) : (
                        <div className="card flex flex-col items-center justify-center text-center py-12 space-y-2">
                            <div className="w-10 h-10 rounded-full bg-gray-800 flex items-center justify-center">
                                <Zap className="w-5 h-5 text-gray-700" />
                            </div>
                            <p className="text-sm text-gray-600">Run view will appear here</p>
                            <p className="text-xs text-gray-700">Upload an invoice PDF to start</p>
                        </div>
                    )}
                </div>
                <PoViewer refreshTrigger={dashboardTick} />
                <Dashboard refreshTrigger={dashboardTick} />
            </main>
        </div>
    );
}
