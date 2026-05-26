import { useState, useEffect } from "react";
import { apiBaseUrl } from "../api/client";

export function useSSE(runId) {
    const [events, setEvents] = useState([]);
    const [done, setDone] = useState(false);
    const [decision, setDecision] = useState(null);

    useEffect(() => {
        if (!runId) return;
        setEvents([]); setDone(false); setDecision(null);
        const es = new EventSource(`${apiBaseUrl}/stream/${runId}`);
        es.onmessage = (e) => {
            try {
                const payload = JSON.parse(e.data);
                if (payload.type === "stream_end" || payload.type === "timeout") { setDone(true); es.close(); return; }
                if (payload.type === "done") { setDecision(payload.data); setDone(true); es.close(); return; }
                if (payload.type === "node_event") setEvents((prev) => [...prev, payload.data]);
                if (payload.type === "error") { setEvents((prev) => [...prev, { node: "error", status: "error", message: payload.data.message }]); setDone(true); es.close(); }
            } catch (err) { console.error("SSE parse error", err); }
        };
        es.onerror = () => { setDone(true); es.close(); };
        return () => es.close();
    }, [runId]);

    return { events, done, decision };
}
