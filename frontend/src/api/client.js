import axios from "axios";

// In dev, vite proxies /api → http://localhost:8000. In prod, VITE_API_URL
// points at the deployed backend (e.g. https://ap-agent.onrender.com).
const baseURL = `${import.meta.env.VITE_API_URL || ""}/api`;

const api = axios.create({ baseURL });

export const runInvoice = (file) => {
    const form = new FormData();
    form.append("file", file);
    return api.post("/run-invoice", form, { headers: { "Content-Type": "multipart/form-data" } });
};
export const getRuns   = ()   => api.get("/runs");
export const getRun    = (id) => api.get(`/runs/${id}`);
export const getStats  = ()   => api.get("/stats");
export const getPOs    = ()   => api.get("/pos");
export const getConfig = ()   => api.get("/config");

// Exposed so the SSE hook can build EventSource URLs against the same base.
export const apiBaseUrl = baseURL;
