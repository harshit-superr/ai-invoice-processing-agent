// Build a LangSmith link to the project's run list. LangSmith URLs use the
// project UUID (not the project name) under /projects/p/, so we prefer
// LANGSMITH_PROJECT_ID. Fall back to the name only if no UUID is configured —
// that fallback may land on an empty page if LangSmith can't resolve the name.
//
// We intentionally don't deep-link to a specific run: LangGraph + LangSmith
// assign run IDs out of different ID spaces, so the run_id we capture from
// collect_runs doesn't always resolve in LangSmith's DB. The project-level URL
// always works — the latest run is at the top of the list.
export function buildTraceUrl(cfg /* , runId */) {
    if (!cfg?.langsmith_project && !cfg?.langsmith_project_id) return null;
    const base = cfg.langsmith_base_url || "https://smith.langchain.com";
    const projectSlug = cfg.langsmith_project_id || encodeURIComponent(cfg.langsmith_project);

    if (cfg.langsmith_workspace_id) {
        return `${base}/o/${cfg.langsmith_workspace_id}/projects/p/${projectSlug}?runview=traces`;
    }
    return `${base}/projects/p/${projectSlug}?runview=traces`;
}
