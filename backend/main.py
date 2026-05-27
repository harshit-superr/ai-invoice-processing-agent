import asyncio
import json
import os
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, UploadFile, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import aiofiles

from db.database import (
    init_db,
    save_run,
    get_all_runs,
    get_run_by_id,
    get_all_pos,
    get_run_stats,
    update_run_langsmith_id,
    db_context,
)
from agent.graph import ap_agent
from agent.state import AgentState
from agent import events as event_bus

# ── App setup ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AI AP Agent",
    description="Autonomous invoice processing agent powered by LangGraph + Gemini",
    version="1.0.0",
)

# CORS: comma-separated list of allowed origins via env, or "*" if unset.
# In prod, set ALLOWED_ORIGINS to your Vercel domain to lock this down.
_allowed = os.getenv("ALLOWED_ORIGINS", "*")
_origins = [o.strip() for o in _allowed.split(",")] if _allowed != "*" else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Track background agent tasks so they aren't garbage-collected mid-run
_running_tasks: set[asyncio.Task] = set()

# In-memory store for SSE event queues keyed by run_id
_run_queues: dict[str, asyncio.Queue] = {}


@app.on_event("startup")
async def startup():
    init_db()
    _seed_pos_if_empty()
    print("✓ Database initialised")


def _seed_pos_if_empty():
    """Seed the PO master table on first boot. Render's free tier has an
    ephemeral filesystem — every container restart starts with an empty DB,
    so we re-seed here so the demo always has POs to match against."""
    from db.seed import POS
    with db_context() as conn:
        count = conn.execute("SELECT COUNT(*) FROM purchase_orders").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO purchase_orders
                    (po_number, vendor_name, total_amount, paid_amount, currency, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                POS,
            )
            print(f"✓ Auto-seeded {len(POS)} purchase orders")


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "ap-agent"}


# ── Run invoice ───────────────────────────────────────────────────────────────

@app.post("/api/run-invoice")
async def run_invoice(file: UploadFile = File(...)):
    """
    Accept a PDF invoice, save it, kick off the LangGraph agent
    in the background, and return the run_id immediately.
    The frontend then connects to SSE /api/stream/{run_id}.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    run_id = str(uuid.uuid4())
    safe_name = f"{run_id}_{file.filename}"
    file_path = UPLOAD_DIR / safe_name

    async with aiofiles.open(file_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    # SSE queue for this run, plus an emitter the agent thread can call.
    queue: asyncio.Queue = asyncio.Queue()
    _run_queues[run_id] = queue
    loop = asyncio.get_running_loop()

    def emit_to_queue(event: dict):
        """Called from the agent thread; bridges to the asyncio queue."""
        try:
            asyncio.run_coroutine_threadsafe(
                queue.put({"type": "node_event", "data": event}),
                loop,
            )
        except RuntimeError:
            # Loop closed — drop the event silently.
            pass

    event_bus.register(run_id, emit_to_queue)

    task = asyncio.create_task(_run_agent(run_id, str(file_path), file.filename, queue))
    _running_tasks.add(task)
    task.add_done_callback(_running_tasks.discard)

    return {"run_id": run_id, "status": "processing", "filename": file.filename}


async def _run_agent(run_id: str, file_path: str, filename: str, queue: asyncio.Queue):
    """Run the LangGraph agent. Events stream live via the emitter; this task
    just handles the final 'done' / 'error' signal and the failure-persistence
    safety net."""
    initial_state: AgentState = {
        "run_id": run_id,
        "invoice_file_path": file_path,
        "invoice_filename": filename,
        "start_time_ms": time.time() * 1000,
        "raw_text": None,
        "parse_method": None,
        "parse_confidence": None,
        "parse_error": None,
        "extracted_fields": None,
        "extraction_confidence": None,
        "extraction_error": None,
        "matched_po": None,
        "po_match_method": None,
        "po_match_confidence": None,
        "po_candidates": None,
        "validation_passed": None,
        "validation_checks": None,
        "early_exit_decision": None,
        "early_exit_reason": None,
        "decision": None,
        "reason": None,
        "confidence_score": None,
        "processing_ms": None,
        "events": [],
    }

    try:
        loop = asyncio.get_event_loop()

        def _invoke_with_trace():
            """Run the agent inside collect_runs so we can capture the LangSmith
            trace ID for the top-level graph run."""
            try:
                from langchain_core.tracers.context import collect_runs
                with collect_runs() as cb:
                    result = ap_agent.invoke(initial_state)
                trace_id = None
                if cb.traced_runs:
                    trace_id = str(cb.traced_runs[0].id)
                result["__langsmith_run_id__"] = trace_id
                return result
            except Exception:
                # If langchain tracing context isn't available, fall through.
                return ap_agent.invoke(initial_state)

        final_state = await loop.run_in_executor(None, _invoke_with_trace)

        # Persist the trace ID against the row decide.py already wrote.
        ls_id = final_state.get("__langsmith_run_id__")
        if ls_id:
            try:
                update_run_langsmith_id(run_id, ls_id)
            except Exception:
                pass

        await queue.put({
            "type": "done",
            "data": {
                "run_id": run_id,
                "decision": final_state.get("decision"),
                "reason": final_state.get("reason"),
                "confidence_score": final_state.get("confidence_score"),
                "processing_ms": final_state.get("processing_ms"),
                "langsmith_run_id": ls_id,
            },
        })

    except Exception as e:
        # Last-resort safety net: persist the failure so the dashboard reflects it
        # instead of silently swallowing the run.
        processing_ms = int(time.time() * 1000 - initial_state["start_time_ms"])
        err_msg = str(e)[:500]
        try:
            save_run({
                "run_id": run_id,
                "invoice_filename": filename,
                "extracted_fields": None,
                "parse_method": None,
                "confidence_score": 0.0,
                "matched_po": None,
                "decision": "REJECTED",
                "reason": f"Agent crashed: {err_msg}",
                "processing_ms": processing_ms,
                "langsmith_run_id": None,
            })
        except Exception:
            pass

        await queue.put({"type": "error", "data": {"message": err_msg, "run_id": run_id}})

    finally:
        event_bus.unregister(run_id)
        await queue.put(None)


# ── SSE stream ────────────────────────────────────────────────────────────────

@app.get("/api/stream/{run_id}")
async def stream_run(run_id: str):
    """
    Server-Sent Events stream for live run updates.
    Events are pushed by individual nodes as they execute.
    """
    queue = _run_queues.get(run_id)
    if not queue:
        raise HTTPException(status_code=404, detail="Run not found or already completed.")

    async def event_generator():
        try:
            while True:
                item = await asyncio.wait_for(queue.get(), timeout=120.0)
                if item is None:
                    yield f"data: {json.dumps({'type': 'stream_end'})}\n\n"
                    break
                yield f"data: {json.dumps(item)}\n\n"
        except asyncio.TimeoutError:
            yield f"data: {json.dumps({'type': 'timeout'})}\n\n"
        finally:
            _run_queues.pop(run_id, None)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ── Runs ──────────────────────────────────────────────────────────────────────

@app.get("/api/runs")
async def list_runs():
    runs = get_all_runs()
    return {"runs": runs, "total": len(runs)}


@app.get("/api/runs/{run_id}")
async def get_run(run_id: str):
    run = get_run_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    return run


@app.get("/api/stats")
async def get_stats():
    return get_run_stats()


@app.post("/api/admin/reset")
async def admin_reset(x_admin_token: str = Header(None, alias="X-Admin-Token")):
    """Wipe run history + extraction cache and restore PO budgets to seed values.

    Token-gated so only the demo operator can call it. Endpoint disappears
    entirely if ADMIN_TOKEN env var isn't set, so production deploys stay safe.
    """
    expected = os.getenv("ADMIN_TOKEN")
    if not expected:
        raise HTTPException(status_code=404, detail="Not found.")
    if x_admin_token != expected:
        raise HTTPException(status_code=403, detail="Forbidden.")

    from db.seed import POS
    with db_context() as conn:
        conn.execute("DELETE FROM invoice_runs")
        conn.execute("DELETE FROM extraction_cache")
        conn.execute("DELETE FROM purchase_orders")
        conn.executemany(
            """
            INSERT INTO purchase_orders
                (po_number, vendor_name, total_amount, paid_amount, currency, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            POS,
        )
    return {
        "status": "ok",
        "cleared": ["invoice_runs", "extraction_cache"],
        "reseeded": f"purchase_orders ({len(POS)} rows)",
    }


@app.get("/api/config")
async def get_config():
    """Public-safe config the frontend uses to render LangSmith links."""
    return {
        "langsmith_project": os.getenv("LANGCHAIN_PROJECT") or os.getenv("LANGSMITH_PROJECT"),
        "langsmith_project_id": os.getenv("LANGSMITH_PROJECT_ID"),
        "langsmith_base_url": os.getenv("LANGSMITH_BASE_URL", "https://smith.langchain.com"),
        "langsmith_workspace_id": os.getenv("LANGSMITH_WORKSPACE_ID"),
    }


# ── Purchase Orders ───────────────────────────────────────────────────────────

@app.get("/api/pos")
async def list_pos():
    pos = get_all_pos()
    return {"pos": pos, "total": len(pos)}


# ── Dev runner ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
