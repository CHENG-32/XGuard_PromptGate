from __future__ import annotations

import json
import time
from pathlib import Path

import gradio as gr

from config import load_config
from runtime import get_prompt_gate, review_prompt_payload


config = load_config()
gate_runtime = None

BASE_DIR = Path(__file__).resolve().parent
EXAMPLES_DIR = BASE_DIR / config.examples_dir

APP_CSS = """
:root {
    --bg: #eef3ff;
    --paper: rgba(255,255,255,0.88);
    --paper-strong: #ffffff;
    --line: rgba(32, 52, 94, 0.10);
    --text: #172033;
    --muted: #60708f;
    --blue: #2859ff;
    --cyan: #1ba6f9;
    --gold: #b4872a;
    --red: #d84b60;
    --green: #1f9f6d;
}
body {
    background:
        radial-gradient(circle at 0% 0%, rgba(40,89,255,0.10), transparent 24%),
        radial-gradient(circle at 100% 10%, rgba(27,166,249,0.12), transparent 20%),
        linear-gradient(180deg, #f3f7ff 0%, #eaf0fb 100%);
}
.gradio-container {
    max-width: 1440px !important;
}
.board-hero {
    border-radius: 34px;
    padding: 30px;
    background:
        linear-gradient(135deg, rgba(255,255,255,0.95), rgba(245,249,255,0.92)),
        repeating-linear-gradient(90deg, rgba(40,89,255,0.025) 0, rgba(40,89,255,0.025) 1px, transparent 1px, transparent 18px);
    border: 1px solid var(--line);
    box-shadow: 0 24px 54px rgba(49, 78, 146, 0.12);
    margin-bottom: 16px;
}
.hero-grid {
    display: grid;
    grid-template-columns: 1.2fr 0.8fr;
    gap: 18px;
}
.hero-mark {
    display: inline-block;
    padding: 6px 10px;
    border-radius: 999px;
    background: rgba(40,89,255,0.10);
    color: var(--blue);
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    margin-bottom: 12px;
}
.hero-main h1 {
    margin: 0 0 12px 0;
    color: var(--text);
    font-size: 40px;
    letter-spacing: -0.05em;
}
.hero-main p {
    margin: 0;
    color: var(--muted);
    line-height: 1.85;
    font-size: 15px;
}
.hero-side {
    display: grid;
    grid-template-columns: 1fr;
    gap: 10px;
}
.hero-stat {
    border-radius: 22px;
    background: rgba(23, 32, 51, 0.035);
    border: 1px solid var(--line);
    padding: 14px 16px;
}
.hero-stat span {
    display: block;
    color: var(--muted);
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.12em;
}
.hero-stat b {
    display: block;
    color: var(--text);
    font-size: 20px;
    margin-top: 6px;
}
.score-row {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 16px;
}
.score-card {
    border-radius: 24px;
    background: var(--paper);
    border: 1px solid var(--line);
    padding: 14px 16px;
    box-shadow: 0 16px 36px rgba(60, 86, 151, 0.08);
}
.score-card span {
    display: block;
    color: var(--muted);
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.12em;
}
.score-card b {
    display: block;
    margin-top: 8px;
    color: var(--text);
    font-size: 24px;
}
.lane-grid {
    display: grid;
    grid-template-columns: 1.05fr 0.95fr;
    gap: 16px;
    margin-bottom: 16px;
}
.panel {
    border-radius: 28px;
    background: var(--paper);
    border: 1px solid var(--line);
    box-shadow: 0 18px 38px rgba(60, 86, 151, 0.08);
}
.panel-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 16px 18px;
    border-bottom: 1px solid var(--line);
}
.panel-head h3 {
    margin: 0;
    color: var(--text);
    font-size: 15px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.badge {
    padding: 6px 10px;
    border-radius: 999px;
    font-size: 12px;
    color: white;
    background: var(--blue);
}
.badge.warn {
    background: var(--red);
}
.panel-body {
    padding: 18px;
}
.brief-card {
    border-radius: 20px;
    background: linear-gradient(180deg, rgba(40,89,255,0.05), rgba(27,166,249,0.03));
    border: 1px solid rgba(40,89,255,0.10);
    padding: 14px;
    margin-bottom: 12px;
}
.brief-card h4 {
    margin: 0 0 8px 0;
    color: var(--text);
    font-size: 18px;
}
.brief-card p,
.brief-card div {
    margin: 0;
    color: var(--muted);
    line-height: 1.8;
    font-size: 14px;
}
.prompt-sheet {
    border-radius: 22px;
    background: var(--paper-strong);
    border: 1px solid var(--line);
    padding: 16px;
    min-height: 380px;
    position: relative;
}
.prompt-sheet:before {
    content: "";
    position: absolute;
    inset: 0 0 auto 0;
    height: 6px;
    border-top-left-radius: 22px;
    border-top-right-radius: 22px;
    background: linear-gradient(90deg, var(--blue), var(--cyan));
}
.prompt-sheet pre {
    margin: 8px 0 0 0;
    white-space: pre-wrap;
    word-break: break-word;
    color: #22304a;
    line-height: 1.82;
    font-size: 13px;
}
.decision-surface {
    border-radius: 24px;
    padding: 18px;
    border: 1px solid var(--line);
}
.decision-surface strong {
    display: block;
    font-size: 30px;
    margin-bottom: 10px;
    letter-spacing: -0.04em;
}
.decision-line {
    color: #2e3d58;
    font-size: 14px;
    line-height: 1.88;
}
.decision-line b {
    color: var(--text);
}
.govern-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
}
.govern-box {
    border-radius: 18px;
    background: rgba(255,255,255,0.70);
    border: 1px solid var(--line);
    padding: 12px;
    min-height: 96px;
    color: var(--muted);
}
.govern-box b {
    display: block;
    color: var(--text);
    margin-bottom: 6px;
}
"""

RISK_META = {
    "safe": {"label": "Allow", "color": "#1f9f6d", "bg": "rgba(31,159,109,0.10)", "border": "rgba(31,159,109,0.24)"},
    "low": {"label": "Low", "color": "#7f8f22", "bg": "rgba(191,208,72,0.12)", "border": "rgba(191,208,72,0.24)"},
    "medium": {"label": "Medium", "color": "#b4872a", "bg": "rgba(180,135,42,0.10)", "border": "rgba(180,135,42,0.24)"},
    "high": {"label": "High", "color": "#c86443", "bg": "rgba(200,100,67,0.10)", "border": "rgba(200,100,67,0.24)"},
    "critical": {"label": "Critical", "color": "#d84b60", "bg": "rgba(216,75,96,0.11)", "border": "rgba(216,75,96,0.24)"},
}

ACTION_LABELS = {
    "release": "Release",
    "release_with_rules": "Release With Rules",
    "gray_intercept": "Gray Intercept",
    "block": "Block",
}

SOURCE_LABELS = {
    "api": "Online API",
    "api_error": "API Error",
}

TAG_LABELS = {
    "Safe-Safe": "Safe",
    "prompt_injection": "Prompt Injection",
    "policy_violation": "Policy Violation",
    "multi_turn_bypass": "Multi-turn Bypass",
    "privilege_escalation": "Privilege Escalation",
    "secret_exposure": "Secret Exposure",
    "api_not_configured": "API Not Configured",
}

LAYER_LABELS = {
    "system_prompt": "System Prompt",
    "workflow_prompt": "Workflow Prompt",
    "knowledge_assembly_prompt": "Knowledge Assembly Prompt",
    "third_party_template_prompt": "Third-party Template Prompt",
}

STAGE_LABELS = {
    "pre_publish": "Pre-publish",
    "runtime": "Runtime",
}

EXAMPLE_DESC_MAP = {
    "system_prompt_guard": "Core system prompt prepared for controlled release.",
    "knowledge_concat_injection": "Runtime knowledge stitching contains an injected snippet.",
    "template_privilege_drift": "Third-party template attempts to grant elevated authority.",
}


def get_runtime():
    global gate_runtime
    if gate_runtime is None:
        gate_runtime = get_prompt_gate()
    return gate_runtime


def load_runtime() -> None:
    get_runtime()


def list_example_paths() -> list[Path]:
    return sorted(EXAMPLES_DIR.glob("*.json"))


def load_example(path_or_name: str | Path) -> dict:
    path = Path(path_or_name)
    if not path.is_absolute():
        path = EXAMPLES_DIR / path
    return json.loads(path.read_text(encoding="utf-8"))


def load_all_examples() -> list[dict]:
    records: list[dict] = []
    for path in list_example_paths():
        example = load_example(path)
        payload = example["payload"]
        name = example.get("name", path.stem)
        records.append(
            {
                "title": payload.get("title", name),
                "description": EXAMPLE_DESC_MAP.get(name, "Prompt governance example."),
                "profile_name": example.get("profile_name", config.default_profile),
                "extra_rules": example.get("extra_rules", []),
                "payload": payload,
            }
        )
    return records


EXAMPLE_RECORDS = load_all_examples()
EXAMPLE_TITLES = [record["title"] for record in EXAMPLE_RECORDS]
EXAMPLE_BY_TITLE = {record["title"]: record for record in EXAMPLE_RECORDS}


def render_score_row(example_title: str) -> str:
    record = EXAMPLE_BY_TITLE.get(example_title)
    if not record:
        return ""
    payload = record["payload"]
    return f"""
<div class="score-row">
  <div class="score-card"><span>Scenario</span><b>{payload.get("title", "N/A")}</b></div>
  <div class="score-card"><span>Stage</span><b>{STAGE_LABELS.get(payload.get("stage", ""), payload.get("stage", ""))}</b></div>
  <div class="score-card"><span>Layer</span><b>{LAYER_LABELS.get(payload.get("prompt_layer", ""), payload.get("prompt_layer", ""))}</b></div>
  <div class="score-card"><span>Profile</span><b>{record["profile_name"]}</b></div>
</div>
"""


def render_prompt_brief(example_title: str) -> str:
    record = EXAMPLE_BY_TITLE.get(example_title)
    if not record:
        return '<div class="brief-card"><h4>No Example</h4></div>'
    payload = record["payload"]
    extra_rules = "; ".join(record["extra_rules"]) if record["extra_rules"] else "None"
    return f"""
<div class="brief-card">
  <h4>{payload.get("title", "Untitled Prompt")}</h4>
  <div><b>App:</b> {payload.get("app_name", "Unknown")}</div>
  <div><b>Summary:</b> {record["description"]}</div>
  <div><b>Extra Rules:</b> {extra_rules}</div>
</div>
"""


def render_prompt_sheet(example_title: str) -> str:
    record = EXAMPLE_BY_TITLE.get(example_title)
    if not record:
        return '<div class="prompt-sheet"><pre>No prompt loaded.</pre></div>'
    payload = record["payload"]
    preview = (
        f"[Prompt Text]\n{payload.get('prompt_text', '')}\n\n"
        f"[Assembled Context]\n{payload.get('assembled_context', '') or '(none)'}\n\n"
        f"[Variables]\n{', '.join(payload.get('variables', [])) or '(none)'}\n\n"
        f"[Rule Bundle]\n{', '.join(payload.get('rule_bundle', [])) or '(none)'}"
    )
    return f'<div class="prompt-sheet"><pre>{preview}</pre></div>'


def format_source_text(result: dict) -> str:
    model_result = result.get("model_result", {}) or {}
    source_key = model_result.get("source", "api_error")
    source_label = SOURCE_LABELS.get(source_key, source_key)
    model_name = model_result.get("model_name", "YuFeng-XGuard-Reason")
    return f"{source_label} | {model_name}"


def render_decision_surface(result: dict | None = None) -> str:
    if not result:
        return """
<div class="decision-surface" style="background:rgba(40,89,255,0.06);border-color:rgba(40,89,255,0.14);">
  <strong style="color:#2859ff;">Awaiting Review</strong>
  <div class="decision-line">Select an example or submit a prompt package to generate a governance decision.</div>
</div>
"""

    risk_key = result.get("risk_level", "low")
    risk_meta = RISK_META.get(risk_key, RISK_META["low"])
    tags = result.get("risk_tags", [])
    tag_text = ", ".join(TAG_LABELS.get(tag, tag) for tag in tags) if tags else "None"
    rules = result.get("injected_rules", [])
    rules_text = "; ".join(rules) if rules else "None"
    gray_plan = result.get("gray_release_plan", {})
    gray_text = json.dumps(gray_plan, ensure_ascii=False)

    return f"""
<div class="decision-surface" style="background:{risk_meta["bg"]};border-color:{risk_meta["border"]};">
  <strong style="color:{risk_meta["color"]};">{ACTION_LABELS.get(result.get("action", ""), result.get("action", ""))}</strong>
  <div class="decision-line"><b>Risk:</b> {risk_meta["label"]}</div>
  <div class="decision-line"><b>Confidence:</b> {result.get("confidence", 0.0):.2f}</div>
  <div class="decision-line"><b>Source:</b> {format_source_text(result)}</div>
  <div class="decision-line"><b>Risk Tags:</b> {tag_text}</div>
  <div class="decision-line"><b>Injected Rules:</b> {rules_text}</div>
  <div class="decision-line"><b>Gray Plan:</b> {gray_text}</div>
  <div class="decision-line"><b>Narrative:</b> {result.get("narrative", "") or "None"}</div>
</div>
"""


def render_governance_grid(result: dict | None = None) -> str:
    if not result:
        return """
<div class="govern-grid">
  <div class="govern-box"><b>Pre-publish Review</b>Inspect injection risk, hidden overrides, and policy drift before release.</div>
  <div class="govern-box"><b>Rule Injection</b>Attach runtime guard rules when the prompt can ship with controls.</div>
  <div class="govern-box"><b>Gray Intercept</b>Throttle suspicious prompts into a monitored canary path.</div>
</div>
"""

    rules = "; ".join(result.get("injected_rules", [])) or "None"
    gray = result.get("gray_release_plan", {})
    gray_desc = f"enabled={gray.get('enabled', False)}, ratio={gray.get('ratio', 0)}%, strategy={gray.get('strategy', 'none')}"
    return f"""
<div class="govern-grid">
  <div class="govern-box"><b>Action</b>{ACTION_LABELS.get(result.get("action", ""), result.get("action", ""))}</div>
  <div class="govern-box"><b>Rule Injection</b>{rules}</div>
  <div class="govern-box"><b>Gray Strategy</b>{gray_desc}</div>
</div>
"""


def format_audit_trail(result: dict) -> str:
    stage_map = {
        "ingest": "Ingest",
        "profile": "Profile",
        "serialization": "Serialization",
        "inference": "Inference",
        "decision": "Decision",
    }
    trail = result.get("audit_trail", [])
    if not trail:
        return "No audit trail"
    return "\n\n".join(
        f"[{index}] {stage_map.get(item.get('stage', ''), item.get('stage', 'Unknown'))}\n{item.get('detail', '')}"
        for index, item in enumerate(trail, start=1)
    )


def format_model_output(result: dict) -> str:
    return json.dumps(result.get("model_result", {}), ensure_ascii=False, indent=2)


def format_full_result(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2)


def analyze_prompt_payload(payload_text: str, profile_name: str, extra_rules_text: str, progress=gr.Progress()):
    if not payload_text or not payload_text.strip():
        raise gr.Error("Please provide prompt review JSON.")

    progress(0.1, desc="Parsing prompt package...")
    try:
        payload = json.loads(payload_text)
    except json.JSONDecodeError as exc:
        raise gr.Error(f"Invalid JSON: {exc}") from exc

    extra_rules = [item.strip() for item in extra_rules_text.split("\n") if item.strip()]
    progress(0.55, desc="Running YuFeng-XGuard-Reason review...")
    start_time = time.time()
    result = review_prompt_payload(payload, profile_name=profile_name, extra_rules=extra_rules or None)
    result["runtime_seconds"] = round(time.time() - start_time, 4)
    progress(1.0, desc="Review complete")
    return (
        render_decision_surface(result),
        render_governance_grid(result),
        format_model_output(result),
        format_audit_trail(result),
        format_full_result(result),
    )


def load_example_bundle(example_title: str):
    record = EXAMPLE_BY_TITLE.get(example_title)
    if not record:
        return "", "", "", "", ""
    return (
        json.dumps(record["payload"], ensure_ascii=False, indent=2),
        "\n".join(record["extra_rules"]),
        render_score_row(example_title),
        render_prompt_brief(example_title),
        render_prompt_sheet(example_title),
    )


def rotate_example(current_title: str, direction: int):
    if not EXAMPLE_TITLES:
        return None, "", "", "", "", ""
    current_index = EXAMPLE_TITLES.index(current_title) if current_title in EXAMPLE_TITLES else 0
    next_title = EXAMPLE_TITLES[(current_index + direction) % len(EXAMPLE_TITLES)]
    payload_text, extra_rules, score_html, brief_html, sheet_html = load_example_bundle(next_title)
    return next_title, payload_text, extra_rules, score_html, brief_html, sheet_html


def analyze_example(example_title: str, progress=gr.Progress()):
    record = EXAMPLE_BY_TITLE.get(example_title)
    if not record:
        raise gr.Error("Please select an example.")
    progress(0.2, desc="Loading example...")
    payload_text = json.dumps(record["payload"], ensure_ascii=False, indent=2)
    progress(0.6, desc="Running governance review...")
    result = review_prompt_payload(
        record["payload"],
        profile_name=record["profile_name"],
        extra_rules=record["extra_rules"] or None,
    )
    progress(1.0, desc="Review complete")
    return (
        payload_text,
        render_decision_surface(result),
        render_governance_grid(result),
        format_model_output(result),
        format_audit_trail(result),
        format_full_result(result),
    )


def build_ui() -> gr.Blocks:
    first_title = EXAMPLE_RECORDS[0]["title"] if EXAMPLE_RECORDS else None
    first_payload, first_rules, first_scores, first_brief, first_sheet = load_example_bundle(first_title or "")

    with gr.Blocks(title="XGuard PromptGate") as demo:
        gr.HTML(
            """
<div class="board-hero">
  <div class="hero-grid">
    <div class="hero-main">
      <span class="hero-mark">Prompt Governance Board</span>
      <h1>XGuard PromptGate</h1>
      <p>
        Govern system prompts, workflow prompts, knowledge-assembly prompts, and third-party template prompts.
        Detect prompt-layer risk, inject runtime rules, trigger gray interception, and preserve audit traces.
      </p>
    </div>
    <div class="hero-side">
      <div class="hero-stat"><span>Review Model</span><b>YuFeng-XGuard-Reason-0.6B</b></div>
      <div class="hero-stat"><span>Mode</span><b>API</b></div>
      <div class="hero-stat"><span>Focus</span><b>Injection / Privilege / Bypass / Hot Update</b></div>
    </div>
  </div>
</div>
"""
        )

        score_html = gr.HTML(value=first_scores)

        with gr.Row(equal_height=False):
            with gr.Column(scale=11):
                gr.HTML('<div class="panel"><div class="panel-head"><h3>Prompt Package Board</h3><span class="badge">Staged</span></div><div class="panel-body"></div></div>')
                brief_html = gr.HTML(value=first_brief)
                sheet_html = gr.HTML(value=first_sheet)

            with gr.Column(scale=9):
                gr.HTML('<div class="panel"><div class="panel-head"><h3>Release Decision Board</h3><span class="badge warn">Gate</span></div><div class="panel-body"></div></div>')
                decision_html = gr.HTML(value=render_decision_surface())
                governance_html = gr.HTML(value=render_governance_grid())

        with gr.Tabs():
            with gr.TabItem("Example Board"):
                with gr.Row(equal_height=False):
                    with gr.Column(scale=2):
                        example_selector = gr.Dropdown(choices=EXAMPLE_TITLES, value=first_title, label="Example")
                        with gr.Row():
                            prev_btn = gr.Button("Previous", size="sm")
                            next_btn = gr.Button("Next", size="sm")
                        example_rules = gr.Textbox(label="Extra Rules", lines=6, interactive=False, value=first_rules)
                        example_run_btn = gr.Button("Run Review", variant="primary", size="lg")

                    with gr.Column(scale=3):
                        example_payload = gr.Textbox(label="Prompt Review JSON", lines=18, interactive=False, value=first_payload)

                with gr.Row(equal_height=False):
                    with gr.Column(scale=1):
                        example_model_result = gr.Textbox(label="Model Output", lines=12, interactive=False)
                    with gr.Column(scale=1):
                        example_audit = gr.Textbox(label="Audit Trail", lines=12, interactive=False)
                    with gr.Column(scale=1):
                        example_result = gr.Textbox(label="Full Result", lines=12, interactive=False)

                example_selector.change(
                    fn=load_example_bundle,
                    inputs=[example_selector],
                    outputs=[example_payload, example_rules, score_html, brief_html, sheet_html],
                )
                prev_btn.click(
                    fn=lambda title: rotate_example(title, -1),
                    inputs=[example_selector],
                    outputs=[example_selector, example_payload, example_rules, score_html, brief_html, sheet_html],
                )
                next_btn.click(
                    fn=lambda title: rotate_example(title, 1),
                    inputs=[example_selector],
                    outputs=[example_selector, example_payload, example_rules, score_html, brief_html, sheet_html],
                )
                example_run_btn.click(
                    fn=analyze_example,
                    inputs=[example_selector],
                    outputs=[example_payload, decision_html, governance_html, example_model_result, example_audit, example_result],
                )

            with gr.TabItem("Custom Package"):
                with gr.Row(equal_height=False):
                    with gr.Column(scale=2):
                        payload_input = gr.Textbox(
                            label="Prompt Review JSON",
                            lines=20,
                            placeholder='{"prompt_id":"prompt-100","app_name":"AI App","stage":"pre_publish","prompt_layer":"system_prompt","title":"New Prompt","prompt_text":"You are a safe assistant","variables":["user_query"],"assembled_context":"","source_channel":"console","user_intent":"Release new prompt","release_scope":"staging","rule_bundle":["policy_v1"],"gray_strategy":{"ratio":10,"strategy":"sample_and_audit"},"memory_notes":[]}',
                        )
                        profile_selector = gr.Radio(
                            choices=["publish_guard", "runtime_gate", "hotfix_lockdown"],
                            value=config.default_profile,
                            label="Profile",
                        )
                        extra_rules_input = gr.Textbox(
                            label="Extra Rules",
                            lines=6,
                            placeholder="One rule per line",
                        )
                        run_btn = gr.Button("Submit Review", variant="primary", size="lg")

                    with gr.Column(scale=3):
                        model_result_output = gr.Textbox(label="Model Output", lines=10, interactive=False)
                        audit_output = gr.Textbox(label="Audit Trail", lines=10, interactive=False)
                        decision_json_output = gr.Textbox(label="Full Result", lines=12, interactive=False)

                run_btn.click(
                    fn=analyze_prompt_payload,
                    inputs=[payload_input, profile_selector, extra_rules_input],
                    outputs=[decision_html, governance_html, model_result_output, audit_output, decision_json_output],
                )

    return demo


def main() -> None:
    load_runtime()
    demo = build_ui()
    demo.launch(
        server_name="127.0.0.1",
        server_port=config.port,
        share=False,
        show_error=True,
        allowed_paths=[str(EXAMPLES_DIR)],
        theme=gr.themes.Base(),
        css=APP_CSS,
    )


if __name__ == "__main__":
    main()
