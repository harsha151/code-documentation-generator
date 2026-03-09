"""
Code Documentation Generator — Streamlit UI
All required panels: State Machine, Agent Transcript, Tool I/O,
Metrics Dashboard, Run Controls (Start/Stop/Reset/Seed).
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import json
import threading
import time
from datetime import datetime

import streamlit as st

from state.machine import State
from agent.agent import DocAgent
from evaluation.scenarios import SCENARIOS, get_scenario_by_name
from evaluation.runner import run_all_baselines, generate_report
from observability.logger import list_runs, load_run

# ──────────────────────────────────────────────────────────────────
# Page config
# ──────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Code Doc Generator",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────────
# CSS
# ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  :root {
    --teal: #0A7E8C; --mint: #04D9C4; --dark: #0D1F2D;
    --card: #132637; --accent: #F0A500;
  }
  .stApp { background-color: #0D1F2D; color: #E8F7F8; }
  .stSidebar { background-color: #132637 !important; }
  h1, h2, h3 { color: #04D9C4 !important; }
  .metric-card {
    background: #132637; border-left: 4px solid #0A7E8C;
    padding: 12px 16px; border-radius: 8px; margin: 6px 0;
  }
  .state-badge {
    display: inline-block; padding: 4px 12px; border-radius: 20px;
    font-weight: bold; font-size: 0.9em;
  }
  .state-IDLE       { background: #1B3A4B; color: #94A3B8; }
  .state-PARSING    { background: #0A4A6E; color: #38BDF8; }
  .state-ANALYZING  { background: #5B4400; color: #F0A500; }
  .state-GENERATING { background: #065A44; color: #04D9C4; }
  .state-DONE       { background: #064E3B; color: #34D399; }
  .state-ERROR      { background: #4C1D1D; color: #F87171; }
  .tool-card {
    background: #1B3A4B; border: 1px solid #0A7E8C;
    border-radius: 8px; padding: 12px; margin: 8px 0;
  }
  .msg-user { background: #1B3A4B; border-radius: 8px; padding: 10px; margin: 4px 0; }
  .msg-assistant { background: #0D3D2A; border-radius: 8px; padding: 10px; margin: 4px 0; }
  .stButton > button {
    background-color: #0A7E8C; color: white;
    border: none; border-radius: 6px; font-weight: bold;
  }
  .stButton > button:hover { background-color: #04D9C4; color: #0D1F2D; }
  pre { background: #1B3A4B !important; color: #04D9C4 !important; }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────
# Session state initialization
# ──────────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "current_state": "IDLE",
        "state_history": [],
        "agent_messages": [],
        "tool_calls": [],
        "final_doc": "",
        "metrics": {},
        "run_id": None,
        "running": False,
        "stop_flag": False,
        "error": None,
        "run_complete": False,
        "eval_results": None,
        "eval_report": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ──────────────────────────────────────────────────────────────────
# Sidebar — Run Controls
# ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📄 Code Doc Generator")
    st.markdown("---")
    st.markdown("### ⚙️ Run Controls")

    api_key = st.text_input("Groq API Key", type="password",
                             value=os.getenv("GROQ_API_KEY", ""),
                             help="YourGroq API Key")

    seed = st.number_input("Seed 🎲", min_value=0, max_value=9999, value=42,
                            help="Same seed = same output (reproducibility)")

    scenario_names = ["custom"] + [s["name"] for s in SCENARIOS]
    selected_scenario = st.selectbox("Scenario", scenario_names, index=0)

    language = st.selectbox("Language", ["python", "javascript", "java"], index=0)
    output_format = st.selectbox("Output Format", ["markdown", "json", "html"], index=0)

    st.markdown("---")
    col1, col2 = st.columns(2)
    start_btn = col1.button("▶ Start", use_container_width=True, disabled=st.session_state.running)
    reset_btn = col2.button("↺ Reset", use_container_width=True)
    stop_btn  = st.button("⏹ Stop", use_container_width=True, disabled=not st.session_state.running)

    st.markdown("---")
    st.markdown("### 📊 Evaluation")
    eval_btn = st.button("Run All 10 Scenarios (Baseline)", use_container_width=True)

    st.markdown("---")
    st.markdown("### 📜 Past Runs")
    past_runs = list_runs(10)
    if past_runs:
        run_options = {f"{r['run_id']} ({r['scenario']})": r['run_id'] for r in past_runs}
        selected_past = st.selectbox("Load Past Run", ["—"] + list(run_options.keys()))
        if selected_past != "—" and st.button("Load"):
            run_id = run_options[selected_past]
            record = load_run(run_id)
            if record:
                st.session_state.current_state = record.state_history[-1]["next_state"] if record.state_history else "IDLE"
                st.session_state.state_history = record.state_history
                st.session_state.agent_messages = [m.model_dump() for m in record.agent_messages]
                st.session_state.tool_calls = [t.model_dump() for t in record.tool_calls]
                st.session_state.final_doc = record.final_doc or ""
                st.session_state.metrics = record.metrics or {}
                st.session_state.run_id = record.run_id
                st.rerun()


# ──────────────────────────────────────────────────────────────────
# Code input area
# ──────────────────────────────────────────────────────────────────
st.markdown("# 📄 Code Documentation Generator")
st.markdown("*Agentic AI Project — Single Agent + Tools*")

# Load scenario code if selected
default_code = ""
if selected_scenario != "custom":
    sc = get_scenario_by_name(selected_scenario)
    if sc:
        default_code = sc["code"]
        language = sc["language"]

code_input = st.text_area(
    "📝 Paste your source code here",
    value=default_code,
    height=200,
    placeholder="Paste Python, JavaScript, or Java code here...",
)

filename = st.text_input("Filename", value=f"main.{language[:2]}", help="Used for documentation title")


# ──────────────────────────────────────────────────────────────────
# Handlers
# ──────────────────────────────────────────────────────────────────
def do_reset():
    keys = ["current_state", "state_history", "agent_messages", "tool_calls",
            "final_doc", "metrics", "run_id", "running", "stop_flag",
            "error", "run_complete"]
    for k in keys:
        if k == "current_state":
            st.session_state[k] = "IDLE"
        elif k in ("running", "stop_flag", "run_complete"):
            st.session_state[k] = False
        elif k in ("error", "run_id", "final_doc"):
            st.session_state[k] = None if k != "final_doc" else ""
        else:
            st.session_state[k] = [] if k != "metrics" else {}


if reset_btn:
    do_reset()
    st.rerun()

if stop_btn:
    st.session_state.stop_flag = True


def run_agent():
    """Run agent in background thread, updating session state."""
    def on_state_change(state: str, sm_dict: dict):
        st.session_state.current_state = state
        st.session_state.state_history = sm_dict.get("history", [])

    def on_tool_call(tool_name: str, tool_input: dict, tool_output):
        if tool_output is not None:
            tc = {
                "tool_name": tool_name,
                "input": tool_input,
                "output": tool_output,
                "timestamp": datetime.utcnow().isoformat(),
            }
            st.session_state.tool_calls.append(tc)

    def on_message(role: str, content: str):
        st.session_state.agent_messages.append({
            "role": role, "content": content,
            "timestamp": datetime.utcnow().isoformat(),
        })

    def stop_flag():
        return st.session_state.stop_flag

    agent = DocAgent(api_key=api_key)
    result = agent.run(
        code=code_input,
        language=language,
        filename=filename,
        output_format=output_format,
        seed=seed,
        scenario=selected_scenario,
        on_state_change=on_state_change,
        on_tool_call=on_tool_call,
        on_message=on_message,
        stop_flag=stop_flag,
    )

    st.session_state.run_id   = result["run_id"]
    st.session_state.final_doc = result["final_doc"]
    st.session_state.metrics   = result["metrics"]
    st.session_state.error     = result["error"]
    st.session_state.running   = False
    st.session_state.run_complete = True
    if result["state"]:
        st.session_state.state_history = result["state"].get("history", [])
        last = result["state"].get("current_state", "DONE")
        st.session_state.current_state = last


if start_btn:
    if not api_key:
        st.error("⚠️ Please enter yourGroq API Key in the sidebar.")
    elif not code_input.strip():
        st.error("⚠️ Please enter some source code.")
    else:
        do_reset()
        st.session_state.running = True
        t = threading.Thread(target=run_agent, daemon=True)
        try:
            from streamlit.runtime.scriptrunner import add_script_run_ctx
            add_script_run_ctx(t)
        except ImportError:
            pass
        t.start()


# ──────────────────────────────────────────────────────────────────
# Main dashboard — 3 columns
# ──────────────────────────────────────────────────────────────────
st.markdown("---")

col_state, col_agent, col_tools = st.columns([1, 1.5, 1.5])

# ── Column 1: State Machine ──────────────────────────────────────
with col_state:
    st.markdown("### 🔄 State Machine")

    current = st.session_state.current_state
    st.markdown(f'<div class="state-badge state-{current}">{current}</div>', unsafe_allow_html=True)

    if st.session_state.run_id:
        st.caption(f"Run ID: `{st.session_state.run_id}`")
    if st.session_state.running:
        st.info("⏳ Agent running...")

    # All states with highlight
    ALL_STATES = ["IDLE", "PARSING", "ANALYZING", "GENERATING", "DONE", "ERROR"]
    for s in ALL_STATES:
        is_current = s == current
        icon = "▶" if is_current else " "
        color = "#04D9C4" if is_current else "#556677"
        st.markdown(
            f'<div style="padding:4px 8px; margin:2px; border-radius:4px; '
            f'background: {"#0D3D2A" if is_current else "#1B2B38"}; '
            f'color: {color}; font-size: 0.85em;">'
            f'{icon} {s}</div>',
            unsafe_allow_html=True
        )

    # Transition history
    st.markdown("#### Transition Log")
    history = st.session_state.state_history
    if history:
        for t in history[-8:]:
            st.markdown(
                f'<div style="font-size:0.75em; color:#94A3B8; padding:2px 0;">'
                f'<b style="color:#0A7E8C">{t["previous_state"]}</b> '
                f'→ <span style="color:#F0A500">{t["event"]}</span> '
                f'→ <b style="color:#04D9C4">{t["next_state"]}</b></div>',
                unsafe_allow_html=True
            )
    else:
        st.caption("No transitions yet.")


# ── Column 2: Agent Transcript ───────────────────────────────────
with col_agent:
    st.markdown("### 🤖 Agent Transcript")
    messages = st.session_state.agent_messages
    if messages:
        for msg in messages[-10:]:
            role = msg["role"]
            content = msg["content"][:600] + ("..." if len(msg["content"]) > 600 else "")
            icon = "👤" if role == "user" else "🤖"
            css_class = "msg-user" if role == "user" else "msg-assistant"
            ts = msg.get("timestamp", "")[:19]
            st.markdown(
                f'<div class="{css_class}">'
                f'<small style="color:#556677">{icon} {role.upper()} · {ts}</small><br>'
                f'<span style="font-size:0.9em">{content}</span></div>',
                unsafe_allow_html=True
            )
    else:
        st.caption("Agent messages will appear here during a run.")

    if st.session_state.running:
        st.markdown("⏳ *Waiting for agent response...*")


# ── Column 3: Tool Calls ─────────────────────────────────────────
with col_tools:
    st.markdown("### 🔧 Tool Calls")
    tool_calls = st.session_state.tool_calls
    if tool_calls:
        for i, tc in enumerate(tool_calls):
            tool_name = tc.get("tool_name", "?")
            icon = "🔍" if "parse" in tool_name else "📝"
            with st.expander(f"{icon} {tool_name} #{i+1}", expanded=(i == len(tool_calls)-1)):
                st.markdown("**Input:**")
                inp = tc.get("input", {})
                if isinstance(inp, dict):
                    # Don't show full code in input, just key fields
                    display_inp = {k: (v[:200] + "..." if isinstance(v, str) and len(v) > 200 else v)
                                   for k, v in inp.items()}
                    st.json(display_inp)
                else:
                    st.code(str(inp)[:300])

                st.markdown("**Output:**")
                out = tc.get("output", {})
                if isinstance(out, dict):
                    result = out.get("result", out)
                    # Show summary
                    if "functions" in result:
                        st.markdown(f"✅ Parsed: **{len(result.get('functions',[]))}** functions, "
                                    f"**{len(result.get('classes',[]))}** classes")
                    if "coverage_percent" in result:
                        st.markdown(f"📊 Coverage: **{result['coverage_percent']}%**")
                    if "rendered_content" in result:
                        st.markdown(f"📄 Doc length: **{len(result.get('rendered_content',''))}** chars")
                    st.json({k: v for k, v in result.items()
                             if k not in ("rendered_content", "code")})
                ts = tc.get("timestamp", "")[:19]
                st.caption(f"⏱ {ts}")
    else:
        st.caption("Tool calls will appear here during a run.")


# ──────────────────────────────────────────────────────────────────
# Metrics Dashboard
# ──────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 📊 Metrics Dashboard")

metrics = st.session_state.metrics
m1, m2, m3, m4 = st.columns(4)

m1.metric("📝 Doc Coverage",
          f"{metrics.get('documentation_coverage_pct', 0)}%",
          help="% of functions with existing docstrings")
m2.metric("✅ Schema Validity",
          f"{metrics.get('schema_validity_rate_pct', 0)}%",
          help="% of tool calls that passed schema validation")
m3.metric("🔄 Agent Steps",
          metrics.get("agent_steps", 0),
          help="Number of agent reasoning steps")
m4.metric("📄 Doc Length",
          f"{metrics.get('doc_length_chars', 0)} chars",
          help="Characters in generated documentation")

extra = st.columns(3)
extra[0].metric("🔍 Parse Success",
                "✅" if metrics.get("parse_success") else ("❌" if metrics else "—"))
extra[1].metric("🛠 Tool Calls",
                metrics.get("total_tool_calls", 0))
extra[2].metric("🏷 Run ID",
                st.session_state.run_id or "—")


# ──────────────────────────────────────────────────────────────────
# Documentation Output
# ──────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 📋 Generated Documentation")

if st.session_state.final_doc:
    tab1, tab2, tab3 = st.tabs(["📄 Rendered", "📝 Raw", "💾 Download"])
    with tab1:
        if output_format == "markdown":
            st.markdown(st.session_state.final_doc)
        elif output_format == "html":
            st.components.v1.html(st.session_state.final_doc, height=600, scrolling=True)
        else:
            try:
                parsed_json = json.loads(st.session_state.final_doc)
                st.json(parsed_json)
            except Exception:
                st.text(st.session_state.final_doc)
    with tab2:
        st.code(st.session_state.final_doc, language="markdown")
    with tab3:
        ext = {"markdown": "md", "html": "html", "json": "json"}.get(output_format, "txt")
        st.download_button(
            "⬇️ Download Documentation",
            data=st.session_state.final_doc,
            file_name=f"docs_{st.session_state.run_id or 'output'}.{ext}",
            mime="text/plain",
        )
elif st.session_state.error:
    st.error(f"❌ Error: {st.session_state.error}")
elif st.session_state.running:
    st.info("⏳ Documentation will appear here after the run completes.")
else:
    st.info("Start a run to generate documentation.")


# ──────────────────────────────────────────────────────────────────
# Evaluation Tab
# ──────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 🧪 Evaluation Harness (10 Scenarios)")

if eval_btn:
    with st.spinner("Running all 10 baseline scenarios..."):
        progress = st.progress(0)
        results = {}

        for i, scenario in enumerate(SCENARIOS):
            progress.progress((i + 1) / len(SCENARIOS))
            from evaluation.runner import run_baseline
            results[scenario["name"]] = run_baseline(scenario)

        st.session_state.eval_results = results
        st.session_state.eval_report = generate_report(results)

if st.session_state.eval_results:
    st.markdown("#### Results")
    for scenario in SCENARIOS:
        name = scenario["name"]
        r = st.session_state.eval_results.get(name, {})
        ok = "✅" if r.get("parse_success") else "❌"
        is_error = scenario.get("expected", {}).get("is_error_scenario", False)
        if is_error:
            ok = "✅ (Expected error)" if not r.get("parse_success") else "⚠️ Should have failed"
        st.markdown(
            f"**{ok} Scenario {scenario['id']}: {name}**  "
            f"| Functions: {r.get('n_functions','?')} "
            f"| Classes: {r.get('n_classes','?')} "
            f"| Coverage: {r.get('coverage_pct','?')}% "
            f"| {r.get('duration_ms','?')}ms"
        )
        if r.get("doc_content"):
            with st.expander(f"📥 View/Download Doc: {name}"):
                st.markdown(r.get("doc_content"))
                st.download_button(
                    label=f"⬇️ Download {name}.md",
                    data=r.get("doc_content"),
                    file_name=f"{name}.md",
                    mime="text/markdown",
                    key=f"dl_{name}"
                )

    with st.expander("📄 Full Evaluation Report (Markdown)"):
        st.markdown(st.session_state.eval_report)
        st.download_button("⬇️ Download Report",
                           data=st.session_state.eval_report,
                           file_name="eval_report.md", mime="text/plain", key="dl_report")


# ──────────────────────────────────────────────────────────────────
# Auto-refresh while running
# ──────────────────────────────────────────────────────────────────
if st.session_state.running:
    time.sleep(0.5)
    st.rerun()

if st.session_state.run_complete:
    st.session_state.run_complete = False
    st.rerun()
