#!/usr/bin/env python3
# Generates a self-contained HTML review of microsoft/Sico-GUI-4B
import math

ACCENT = "#0d7c66"
NAVY = "#12304a"
WARN = "#a8451c"
MUTED = "#5f6b76"
GRID = "#e3e6e9"
OTHER = "#a9bac8"
BASE = "#d3d9de"

# ---------------------------------------------------------------- bar chart
rows = [
    ("UI-TARS-7B", 33.0, "o"),
    ("Qwen3.5-4B  (base)", 37.4, "b"),
    ("Qwen3-VL-8B", 47.6, "o"),
    ("UI-Venus-7B", 49.1, "o"),
    ("MAI-UI-2B", 49.1, "o"),
    ("Sico-GUI-4B", 54.3, "s4"),
    ("Qwen3-VL-32B", 57.3, "o"),
    ("Sico-GUI-9B", 61.5, "s9"),
    ("UI-TARS-1.5", 64.2, "o"),
    ("GUI-Owl-7B", 66.4, "o"),
    ("Step-GUI-8B", 67.7, "o"),
    ("Gemini-2.5-Pro", 69.7, "o"),
    ("MAI-UI-8B", 70.7, "o"),
    ("MAI-UI-32B", 73.3, "o"),
    ("MAI-UI-235B-A22B", 76.7, "o"),
]

BW, LEFT, PLOTW, RH, TOP = 800, 196, 500, 31, 44
xmax = 80
def bx(v): return LEFT + v / xmax * PLOTW

bar_svg = [f'<svg viewBox="0 0 {BW} {TOP + len(rows)*RH + 34}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="AndroidWorld success rates by model">']
bar_svg.append(f'<rect width="{BW}" height="100%" fill="#ffffff"/>')
for t in range(0, 81, 20):
    x = bx(t)
    bar_svg.append(f'<line x1="{x:.1f}" y1="{TOP-8}" x2="{x:.1f}" y2="{TOP + len(rows)*RH - 4}" stroke="{GRID}" stroke-width="1"/>')
    bar_svg.append(f'<text x="{x:.1f}" y="{TOP-18}" font-size="11" fill="{MUTED}" text-anchor="middle">{t}</text>')
for i, (name, v, kind) in enumerate(rows):
    y = TOP + i * RH
    col = {"o": OTHER, "b": "#ffffff", "s4": ACCENT, "s9": NAVY}[kind]
    fw = "700" if kind in ("s4", "s9") else "400"
    fill_label = "#111" if kind in ("s4", "s9") else MUTED
    if kind == "b":
        bar_svg.append(f'<rect x="{LEFT}" y="{y}" width="{bx(v)-LEFT:.1f}" height="19" fill="{col}" stroke="#9aa9b6" stroke-width="1.2" stroke-dasharray="3 2" rx="1.5"/>')
    else:
        bar_svg.append(f'<rect x="{LEFT}" y="{y}" width="{bx(v)-LEFT:.1f}" height="19" fill="{col}" rx="1.5"/>')
    bar_svg.append(f'<text x="{LEFT-10}" y="{y+14}" font-size="12.5" font-weight="{fw}" fill="{fill_label}" text-anchor="end">{name}</text>')
    bar_svg.append(f'<text x="{bx(v)+7:.1f}" y="{y+14}" font-size="12" font-weight="{fw}" fill="{fill_label}">{v:.1f}</text>')
bar_svg.append(f'<text x="{LEFT}" y="{TOP + len(rows)*RH + 24}" font-size="11.5" fill="{MUTED}">AndroidWorld success rate (%) · 116 tasks</text>')
bar_svg.append('</svg>')
BAR = "".join(bar_svg)

# ---------------------------------------------------------------- line chart
series = {
    "0.8B": ([17.2, 18.1, 26.7, 21.6, 33.6, 30.2, 32.8], "#b9a48c", 12.4),
    "2B":   ([24.1, 27.6, 36.2, 37.9, 41.4, 44.0, 43.1], "#d99a3f", 12.1),
    "4B":   ([47.4, 46.6, 50.0, 51.7, 52.6, 55.2, 52.6], ACCENT, 37.4),
    "9B":   ([45.7, 51.7, 55.2, 56.9, 57.8, 56.0, 60.3], NAVY, 45.4),
}
LW, LH = 800, 400
L, R, T, B = 52, 158, 26, 54
PW, PH = LW - L - R, LH - T - B
def lx(r): return L + (r - 1) / 6 * PW
def ly(v): return T + (65 - v) / 55 * PH

line = [f'<svg viewBox="0 0 {LW} {LH}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Success rate by training round">']
line.append(f'<rect width="{LW}" height="{LH}" fill="#ffffff"/>')
for v in range(10, 66, 10):
    y = ly(v)
    line.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L+PW}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
    line.append(f'<text x="{L-9}" y="{y+4:.1f}" font-size="11" fill="{MUTED}" text-anchor="end">{v}</text>')
for r in range(1, 8):
    line.append(f'<text x="{lx(r):.1f}" y="{T+PH+20}" font-size="11" fill="{MUTED}" text-anchor="middle">{r}</text>')
line.append(f'<text x="{L+PW/2:.1f}" y="{T+PH+42}" font-size="11.5" fill="{MUTED}" text-anchor="middle">training round (single evaluation run per point)</text>')

# base reference lines
for v, c, lab, dy in [(12.2, "#b9a48c", "base 12.2  (0.8B / 2B)", 13),
                      (37.4, "#8fc4b8", "base 37.4  (4B)", -6),
                      (45.4, "#8fa4ba", "base 45.4  (9B)", -6)]:
    y = ly(v)
    line.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L+PW}" y2="{y:.1f}" stroke="{c}" stroke-width="1.4" stroke-dasharray="5 4"/>')
    line.append(f'<text x="{L+PW-6}" y="{y+dy:.1f}" font-size="10.5" fill="{MUTED}" text-anchor="end">{lab}</text>')

for name, (vals, col, _b) in series.items():
    pts = " ".join(f"{lx(i+1):.1f},{ly(v):.1f}" for i, v in enumerate(vals))
    line.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.2" stroke-linejoin="round"/>')
    for i, v in enumerate(vals):
        line.append(f'<circle cx="{lx(i+1):.1f}" cy="{ly(v):.1f}" r="3.2" fill="#fff" stroke="{col}" stroke-width="2"/>')
    # end label
    line.append(f'<text x="{lx(7)+10:.1f}" y="{ly(vals[-1])+4:.1f}" font-size="11.5" font-weight="600" fill="{col}">{name}  {vals[-1]:.1f}</text>')

# legend handled by end-of-line labels
line.append('</svg>')
LINE = "".join(line)

# ---------------------------------------------------------------- flow diagram
FW, FH = 800, 150
boxes = [
    ("1 · Rollout", "Current model attempts\ntasks on the app suite;\nan assistant rescues\nwhen it drifts"),
    ("2 · Label", "Verifier scores each\nattempt; failures and\ntheir first error are\nrecorded"),
    ("3 · Evolve data", "Graph gains new pages;\ncorrection + coverage\ntasks and QA pairs\nare generated"),
    ("4 · Fine-tune", "LoRA on all data so\nfar; 5 checkpoints\nvalidated; best one\nstarts next round"),
]
flow = [f'<svg viewBox="0 0 {FW} {FH}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="The co-evolution loop">']
bw, gap = 172, 37
for i, (title, body) in enumerate(boxes):
    x = i * (bw + gap)
    flow.append(f'<rect x="{x}" y="26" width="{bw}" height="86" rx="7" fill="#fbfcfc" stroke="#cfd6db" stroke-width="1.2"/>')
    flow.append(f'<text x="{x+14}" y="48" font-size="12" font-weight="700" fill="{NAVY}">{title}</text>')
    for j, ln in enumerate(body.split("\n")):
        flow.append(f'<text x="{x+14}" y="{64+j*14}" font-size="10.6" fill="{MUTED}">{ln}</text>')
    if i < 3:
        ax = x + bw + 6
        flow.append(f'<path d="M{ax} 69 H{ax+gap-14}" stroke="#9fb0c2" stroke-width="1.4"/>')
        flow.append(f'<path d="M{ax+gap-16} 65 l7 4 -7 4 z" fill="#9fb0c2"/>')
# return arrow
flow.append(f'<path d="M{3*(bw+gap)+bw/2:.0f} 112 V130 H{bw/2:.0f} V116" fill="none" stroke="{ACCENT}" stroke-width="1.7" stroke-dasharray="5 3"/>')
flow.append(f'<path d="M{bw/2-5:.0f} 121 l5 -9 5 9 z" fill="{ACCENT}"/>')
flow.append(f'<text x="{FW/2:.0f}" y="143" font-size="10.5" fill="{ACCENT}" text-anchor="middle" font-weight="600">×7 rounds — each round\u2019s failures become next round\u2019s curriculum</text>')
flow.append('</svg>')
FLOW = "".join(flow)

CSS = """
:root{
  --ink:#14181c; --muted:#5f6b76; --rule:#dfe3e7; --accent:#0d7c66;
  --navy:#12304a; --warn:#a8451c; --bg:#f7f6f3; --card:#ffffff;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:var(--bg); color:var(--ink);
  font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;
  font-size:16px; line-height:1.62; font-feature-settings:'kern','liga';
}
.page{max-width:860px;margin:0 auto;padding:56px 34px 90px}
h1{font-size:37px;line-height:1.14;letter-spacing:-0.022em;margin:0 0 14px;font-weight:750}
h2{font-size:20px;letter-spacing:-0.01em;margin:52px 0 14px;font-weight:700;padding-bottom:9px;border-bottom:1px solid var(--rule)}
h3{font-size:15.5px;margin:28px 0 8px;font-weight:700;color:var(--navy)}
p{margin:0 0 15px}
a{color:var(--accent);text-decoration:none;border-bottom:1px solid rgba(13,124,102,.28)}
a:hover{border-bottom-color:var(--accent)}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.86em;background:#eef1f3;padding:1px 4px;border-radius:3px;letter-spacing:-.01em}
.kicker{font-size:11.5px;letter-spacing:.13em;text-transform:uppercase;color:var(--muted);font-weight:650;margin-bottom:12px}
.meta{font-size:13.5px;color:var(--muted);margin-bottom:34px}
.meta span{white-space:nowrap}
.meta em{font-style:normal;color:#b9c2ca;margin:0 9px}
.verdict{background:var(--card);border:1px solid var(--rule);border-left:4px solid var(--accent);border-radius:0 8px 8px 0;padding:22px 26px;margin:0 0 34px}
.verdict p{margin:0 0 12px;font-size:16.5px}
.verdict p:last-child{margin-bottom:0}
.verdict strong{font-weight:700}
.chips{display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:var(--rule);border:1px solid var(--rule);border-radius:8px;overflow:hidden;margin:22px 0 8px}
.chip{background:var(--card);padding:13px 16px}
.chip .k{font-size:10.5px;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);font-weight:650;margin-bottom:4px}
.chip .v{font-size:14.5px;font-weight:600;letter-spacing:-0.01em}
.chip .v small{font-weight:400;color:var(--muted);font-size:12px;display:block;letter-spacing:0}
figure{margin:26px 0 30px;background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:18px 18px 10px}
figure svg{width:100%;height:auto;display:block}
figcaption{font-size:12.5px;color:var(--muted);margin-top:10px;line-height:1.5}
figcaption b{color:var(--ink);font-weight:650}
table{width:100%;border-collapse:collapse;font-size:13.6px;margin:20px 0 8px;background:var(--card)}
th{text-align:left;font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);font-weight:650;padding:0 10px 9px;border-bottom:1.5px solid #c8d0d6;vertical-align:bottom}
td{padding:9px 10px;border-bottom:1px solid var(--rule);vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
tr.hl td{background:#f0f7f5;font-weight:650}
tr.tot td{border-top:1.5px solid #c8d0d6;font-weight:650}
.cap{font-size:12.5px;color:var(--muted);margin:0 0 26px;line-height:1.5}
ul,ol{margin:0 0 16px;padding-left:22px}
li{margin-bottom:9px}
li::marker{color:var(--muted)}
.note{background:#fdf9f2;border:1px solid #ecdfc8;border-left:4px solid #c99a3f;border-radius:0 8px 8px 0;padding:16px 20px;margin:24px 0;font-size:14.5px}
.note b{color:#8a6412}
.score{display:flex;align-items:center;gap:9px;font-variant-numeric:tabular-nums}
.dot{width:9px;height:9px;border-radius:50%;flex:none}
.yes{background:var(--accent)} .part{background:#d99a3f} .no{background:#c0553a}
.big{font-size:15px;font-weight:650}
.small{font-size:13px;color:var(--muted)}
footer{margin-top:56px;padding-top:18px;border-top:1px solid var(--rule);font-size:12.5px;color:var(--muted);line-height:1.65}
@media(max-width:680px){
  .page{padding:34px 18px 60px} h1{font-size:28px} body{font-size:15.5px}
  figure{padding:12px 8px 6px}
  .chips{grid-template-columns:repeat(2,1fr)}
}
@media print{body{background:#fff}.page{padding:0;max-width:none}figure,table{break-inside:avoid}}
"""

HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sico-GUI-4B — Model Review</title>
<style>{CSS}</style>
</head>
<body>
<div class="page">

<div class="kicker">Model review · technical report assessment</div>
<h1>Sico-GUI-4B</h1>
<div class="meta">
  <span>Microsoft</span><em>·</em>
  <span>4B parameters, fine-tuned from Qwen3.5-4B</span><em>·</em>
  <span>MIT licence</span><em>·</em>
  <span>released 4 December 2026</span>
</div>

<div class="verdict">
<p><strong>Sico-GUI-4B is a credible demonstration of a training <em>procedure</em>, not a frontier GUI model.</strong>
Seven rounds of data–model co-evolution lift Qwen3.5-4B from 37.4% to 54.3% on AndroidWorld using roughly
100K synthetic examples and no human annotation, no reinforcement learning, and no vision-encoder training.
For that budget the result is genuinely good, and the reporting is unusually candid.</p>
<p>But the paper contains <strong>no ablation that isolates the loop</strong>, the headline 4B gain is about
two-thirds explained by the model simply learning to emit a parseable action, and the round-by-round curve
is noisy enough that the "co-evolution" trend is only partly visible. Read it as a recipe for specialising
an agent to a <em>known</em> app suite — which is the honest framing, and the one the Sico platform is
actually selling — rather than as evidence of a general Android agent.</p>
</div>

<div class="chips">
  <div class="chip"><div class="k">Task</div><div class="v">Android GUI agent<small>screenshot + text → one JSON action</small></div></div>
  <div class="chip"><div class="k">Adaptation</div><div class="v">LoRA r16 / α32<small>LM linear layers only; ViT frozen</small></div></div>
  <div class="chip"><div class="k">Final dataset</div><div class="v">102,817 examples<small>90,830 trajectory + 11,987 capability</small></div></div>
  <div class="chip"><div class="k">Compute</div><div class="v">8 × H20, 3.4 days<small>stated on card, absent from paper</small></div></div>
  <div class="chip"><div class="k">AndroidWorld</div><div class="v">54.3%<small>37.4% base · 116 tasks · 3 runs</small></div></div>
  <div class="chip"><div class="k">Licence</div><div class="v">MIT<small>plus Qwen3.5 base terms</small></div></div>
</div>

<h2>What it actually is</h2>

<p>The model is a 4B multimodal decoder that looks at one phone screenshot plus a text history of previous
steps, and emits a short reasoning block, a step summary, and a single action — <code>click</code>,
<code>input_text</code>, <code>scroll</code>, <code>navigate_back</code>, <code>answer</code>,
<code>status</code> — with coordinates normalised to a 0–1000 grid. That is a standard GUI-agent contract;
nothing about the inference interface is novel.</p>

<p>The interesting object is the loop that produced it. Each round, the current model attempts a set of tasks
on emulated apps while an assistant model watches the last two screenshots and intervenes when the agent
drifts. A verifier labels the attempt, and everything observed is folded back into a per-app
<strong>State Machine Graph</strong> — nodes are page templates, edges are observed transitions. That one
graph then serves three jobs at once: it supplies UI-understanding and grounding questions, it defines which
app functions exist (so new "coverage" tasks can target functions the model has never seen), and it records
which transitions the model still gets wrong.</p>

<figure>
{FLOW}
<figcaption><b>The loop, in one line:</b> the model's own failures become next round's curriculum. The reuse of
a single graph for question generation, task synthesis and coverage tracking is the genuinely tidy idea here.</figcaption>
</figure>

<p>Two design details deserve credit. First, <strong>correction tasks dominate the curriculum</strong> — 94.1%
of the 4B model's round-seven training tasks come from its own earlier execution errors, which is a much
sharper targeting signal than uniform synthetic tasks. Second, when the assistant intervenes, the model is
asked to regenerate the action <em>itself</em> given the assistant's reference; if the two actions are
equivalent the model's own phrasing is kept as the training target. At 4B, 79.1% of retained trajectory
targets come from the model rather than the teacher, which keeps the supervision closer to the model's own
distribution than plain teacher forcing would. Reasoning tokens inside <code>&lt;think&gt;</code> are
down-weighted to 0.2 during loss — a small, sensible choice that stops the model over-fitting its own
chain-of-thought.</p>

<h2>How it scores</h2>

<p>AndroidWorld is the standard live-emulator benchmark: 116 tasks across 20 Android apps, each scored by
programmatic checks on app state. Sico reports three runs per checkpoint, a 50-action cap, and a 5-second
settle after each action.</p>

<figure>
{BAR}
<figcaption><b>AndroidWorld, end-to-end GUI agents.</b> Sico numbers are this report's; the grey bars are published
figures compiled in the MAI-UI technical report (arXiv 2512.22047, Table 6). Scaffolds differ between papers, so treat
the ordering as indicative rather than a controlled comparison.</figcaption>
</figure>

<table>
<colgroup><col style="width:15%"><col style="width:33%"><col style="width:14%"><col style="width:38%"></colgroup>
<thead><tr><th>Size</th><th>Model</th><th class="n">Success</th><th>Read</th></tr></thead>
<tbody>
<tr class="hl"><td>4B</td><td>Sico-GUI-4B</td><td class="n">54.3</td><td>Beats Qwen3-VL-8B and UI-Venus-7B at half the size</td></tr>
<tr><td>7–8B</td><td>GUI-Owl-7B / Step-GUI-8B / MAI-UI-8B</td><td class="n">66.4 / 67.7 / 70.7</td><td>Sico-GUI-9B (61.5) trails all three</td></tr>
<tr><td>32B</td><td>MAI-UI-32B</td><td class="n">73.3</td><td>Same score as UI-TARS-2 (230B)</td></tr>
<tr><td>Frontier</td><td>MAI-UI-235B-A22B</td><td class="n">76.7</td><td>Current reported SOTA on this benchmark</td></tr>
</tbody>
</table>
<p class="cap">The 4B result is respectable — it sits above the 8B Qwen3-VL baseline and near 32B territory.
The 9B result is the weak spot: 61.5% is behind every 7–8B peer in the table, which undercuts the
"scaling the same recipe works" story. Neither the paper nor the card makes a SOTA claim, and that restraint is appropriate.</p>

<h2>The part the paper does not emphasise</h2>

<p>Only the 9B model has its best round at round seven. The 0.8B model peaks at round five, 2B and 4B at
round six — and the paper says so plainly in the text. Each point is a single run on 116 tasks, where the
95% confidence interval on a score near 54% is roughly ±9 points, so round-to-round moves of 2–5 points carry
no information.</p>

<figure>
{LINE}
<figcaption><b>Round-by-round, single runs.</b> The trend is upward at every size, but it plateaus by rounds 5–6 and
the final checkpoint is not the best one at three of four sizes. The reported table values (29.0 / 41.1 / 54.3 / 61.5,
three-run means) are close to these points, which is reassuring — but the curve is a trend, not a clean monotone gain.</figcaption>
</figure>

<p>The strongest statistical claim in the paper is base-versus-final at each size, and it holds: a +16.9 point
move at 4B is around 4.5 standard errors against run noise. What does <em>not</em> hold is 4B versus 9B —
the 7.2-point gap is under two standard errors, so "bigger is better" is not established at this sample size.
More importantly, the 116 tasks are a fixed set: averaging three runs removes sampling noise but not the fact
that every number here describes <em>these 116 tasks</em>, not Android in general.</p>

<h2>Where the gains actually come from</h2>

<p>This is the most informative table in the paper, and it is buried in the error analysis. The base models
fail on <em>invalid output format</em> constantly at small sizes — 22.7 of 116 tasks at 0.8B, 23.0 at 2B, 13.7
at 4B — and after training that failure mode goes to <strong>exactly zero at all four sizes</strong>.</p>

<table>
<colgroup><col style="width:41%"><col style="width:14.75%"><col style="width:14.75%"><col style="width:14.75%"><col style="width:14.75%"></colgroup>
<thead><tr><th>Metric</th><th class="n">0.8B</th><th class="n">2B</th><th class="n">4B</th><th class="n">9B</th></tr></thead>
<tbody>
<tr><td>Base → Sico success rate</td><td class="n">12.4 → 29.0</td><td class="n">12.1 → 41.1</td><td class="n">37.4 → 54.3</td><td class="n">45.4 → 61.5</td></tr>
<tr><td>Gain</td><td class="n">+16.6</td><td class="n">+29.0</td><td class="n">+16.9</td><td class="n">+16.1</td></tr>
<tr><td>Base format failures (tasks / 116)</td><td class="n">22.7</td><td class="n">23.0</td><td class="n">13.7</td><td class="n">0.3</td></tr>
<tr><td>as share of all tasks</td><td class="n">19.6%</td><td class="n">19.8%</td><td class="n">11.8%</td><td class="n">0.3%</td></tr>
<tr class="hl"><td>Gain attributable to format alone <span class="small">(upper bound)</span></td><td class="n">118%</td><td class="n">68%</td><td class="n">70%</td><td class="n">2%</td></tr>
<tr><td>Planning failures, base → Sico</td><td class="n">33.3 → 45.7</td><td class="n">48.3 → 44.3</td><td class="n">34.7 → 34.0</td><td class="n">41.7 → 29.7</td></tr>
<tr><td>UI-understanding failures</td><td class="n">35.3 → 29.0</td><td class="n">24.3 → 18.0</td><td class="n">18.3 → 11.7</td><td class="n">16.3 → 11.0</td></tr>
<tr><td>False completion rate</td><td class="n">74.1 → 55.4</td><td class="n">80.1 → 41.6</td><td class="n">42.5 → 32.6</td><td class="n">30.5 → 26.4</td></tr>
</tbody>
</table>
<p class="cap">Source: Tables 4, 7 and 8 of the technical report. "Format alone" divides base invalid-format failures
by the total gain; it is an upper bound because not every format failure would otherwise have succeeded.</p>

<p>Read across that table and the story changes character:</p>

<ul>
<li><strong>At 0.8B the model got <em>worse</em> at planning</strong> (33.3 → 45.7 failures) while gaining 16.6
points overall. It learned the output schema and traded away multi-step reasoning to do it. The headline
"+16.7" hides a regression.</li>
<li><strong>At 4B, roughly 70% of the gain is format compliance.</strong> Planning barely moves (34.7 → 34.0).
The model did not learn to plan better; it learned to stop emitting unparseable actions and to understand
screens a little better.</li>
<li><strong>At 9B the gain is real capability.</strong> Format failures were already near zero, and planning
failures drop by 12 tasks — the largest genuine reasoning improvement in the paper. This is the result that
actually supports the method's thesis, and it is the one the abstract mentions last.</li>
</ul>

<div class="note"><b>Why this matters.</b> The paper's framing — "gains of 16–17 points at three sizes" — makes
the four sizes look like consistent evidence for one effect. They are not. At small sizes the loop is teaching
output discipline; at 9B it is teaching planning. Those are different findings, and only the second one is
evidence that co-evolution improves GUI competence rather than formatting.</div>

<h2>Strengths</h2>

<ul>
<li><strong>Cheap and reproducible in principle.</strong> LoRA on frozen weights, ~100K examples, no RL, no
human labelling, one pinned vLLM version. A 4B model at this quality on eight H20s is a genuinely low barrier
to entry, and the weights ship at four sizes under MIT.</li>
<li><strong>The graph does real triple duty.</strong> Reusing one state-machine representation for QA
generation, task synthesis and coverage accounting is more elegant than maintaining three separate pipelines,
and it is what makes the round-to-round data evolution tractable.</li>
<li><strong>Honest error reporting.</strong> Publishing a 32.6% false-completion rate and admitting that
planning is the dominant residual failure is more candour than most model cards offer. Table 8 is the most
useful page in the paper.</li>
<li><strong>Assistance rate is measured, not asserted.</strong> Assisted steps fall from 79.6% to 46.5% at 4B
across rounds, and training-set success rises from 61.7% to 84.6%. That is a legitimate independent signal
that the model is doing more of the work over time.</li>
<li><strong>Good packaging.</strong> Serving command, system-prompt template, coordinate convention and the
action space are all documented precisely enough to actually run the thing.</li>
</ul>

<h2>Weaknesses</h2>

<ol>
<li><strong>No ablation.</strong> Twenty pages, zero controlled comparisons. There is no single-round baseline,
no run with the graph-derived capability data removed, no run with correction tasks removed, no run with
coverage tasks removed. Base-versus-final only shows that fine-tuning on 100K examples helps — which nobody
doubted. The paper's central claim is causal ("co-evolution drives the gain") and the experiment is
correlational. This is the review's main objection.</li>
<li><strong>Trained on the benchmark's own apps.</strong> Tasks are synthesised from graphs built by exploring
the 20 AndroidWorld applications. That is normal practice in this subfield, and the card does say behaviour on
other apps is unbenchmarked — but the consequence is understated: this measures in-domain adaptation to a known
app suite, not general Android competence. Adapting to a new enterprise app suite means re-running the whole
seven-round loop.</li>
<li><strong>The 2B anomaly is unexplained.</strong> Base scores run 12.4, 12.1, 37.4, 45.4 across 0.8B → 9B.
A 3× jump between 2B and 4B is not a scaling curve; it is a threshold effect in instruction-following. The
+29.0 at 2B is therefore measuring "went from non-functional to functional," not "the loop works best at 2B,"
and cross-size Δ values are not comparable.</li>
<li><strong>Self-referential data, unmeasured drift.</strong> 94% of training tasks are the model's own past
failures, and 79% of trajectory targets are the model's own guided responses — generated while it could see
the teacher's reference action, with equivalence judged by the same assistant that supplied the reference.
That is a reasonable design, but it is a closed loop, and no held-out task type or retained-capability
measurement tests whether it narrows the model. At 0.8B, planning got worse, which is exactly the failure mode
one would worry about.</li>
<li><strong>Unnamed auxiliary models.</strong> The rollout assistant, two capability evaluators, the question
writer and the task-instruction model are never identified. The entire data flywheel depends on them, so the
method cannot be rebuilt from the paper. "Open weights" is not "open method."</li>
<li><strong>Spec-sheet inflation.</strong> The card advertises a 262,144-token context; training truncates at
32,768 and the serving command sets 65,536. The harness feeds one screenshot and a text history, so the usable
context is a tiny fraction of the headline number. The number is inherited from the base model, not earned.</li>
<li><strong>Compute is claimed on the card, absent from the paper.</strong> "8 × H20, 3.4 days over 7 rounds"
appears only on Hugging Face, with no breakdown across training, rollout and the five-checkpoint validation
sweep per round. Given that each action waits 5 seconds, emulator wall-clock is the real cost driver and it is
not reported anywhere.</li>
</ol>

<h2>Reproducibility scorecard</h2>

<table>
<colgroup><col style="width:26%"><col style="width:19%"><col style="width:55%"></colgroup>
<thead><tr><th>Artifact</th><th>Status</th><th>Note</th></tr></thead>
<tbody>
<tr><td>Weights (4 sizes)</td><td><span class="score"><span class="dot yes"></span>Released</span></td><td>MIT, on Hugging Face</td></tr>
<tr><td>Inference harness + prompt</td><td><span class="score"><span class="dot yes"></span>Released</span></td><td>System-prompt template in the Sico repo</td></tr>
<tr><td>Eval protocol</td><td><span class="score"><span class="dot yes"></span>Specified</span></td><td>50 actions, 5 s settle, 3 runs, MobileWorld interface</td></tr>
<tr><td>Training code</td><td><span class="score"><span class="dot part"></span>Partial</span></td><td>Settings table is complete; the pipeline is not clearly shipped</td></tr>
<tr><td>Training data / graphs</td><td><span class="score"><span class="dot no"></span>Not released</span></td><td>SMGs, task sets and trajectories all withheld</td></tr>
<tr><td>Auxiliary teacher models</td><td><span class="score"><span class="dot no"></span>Unnamed</span></td><td>Blocks any rebuild of the flywheel</td></tr>
</tbody>
</table>

<h2>Deployment notes</h2>

<p>The card's safety section is better than average and should be taken literally. The two numbers that matter
for anyone considering real use are the <strong>32.6% false-completion rate</strong> at 4B — roughly one in
three times it declares a task done, it is wrong — and the absence of any measured result on indirect prompt
injection, which the card flags as a risk but does not quantify. An agent that types into fields and presses
submit on a device with real accounts is an injection target, and "review outputs before acting" is not a
control, it is a hope.</p>

<p>Sensible posture: emulator or disposable test device, no real credentials, a hard stop, and a supervisor for
anything that writes. For read-only retrieval tasks the risk profile is much more manageable.</p>

<h2>Bottom line</h2>

<p>Judged as a <strong>research contribution</strong>, this is a solid, honest technical report with one real
idea (the shared graph) and one real gap (no ablation). The mechanism is plausible and the engineering is
clean, but the paper has not shown that the loop — rather than simply more supervised data — is what produces
the gains. A single controlled run with the graph-derived data switched off would settle it, and its absence is
conspicuous.</p>

<p>Judged as a <strong>model you download and use</strong>, it is a specialist, not a generalist: 54.3% on a
20-app benchmark it was effectively trained toward, behind 7–8B peers at the 9B size, with a one-in-three
false-completion rate. Fine for research on GUI agents and for the "point the loop at your own app suite"
workflow the Sico platform is built around. Not yet something to hand a phone to.</p>

<footer>
Primary sources: the <a href="https://huggingface.co/microsoft/Sico-GUI-4B">model card</a>, the
<a href="https://github.com/microsoft/Sico/blob/main/docs/papers/sico-gui.pdf">Sico-GUI technical report</a>
(20 pp., November 2026), the <a href="https://github.com/microsoft/Sico">Sico repository</a>, and the MAI-UI
technical report (arXiv 2512.22047) for independently published AndroidWorld figures.
Confidence intervals and the format-compliance decomposition are this review's calculations from the paper's
own tables, not the authors' claims. Reviewed 4 December 2026, the day of release; no independent replication
of these numbers exists yet.
</footer>

</div>
</body>
</html>
"""

with open("/workspace/sico-gui-4b-review.html", "w", encoding="utf-8") as f:
    f.write(HTML)
print("written", len(HTML), "bytes")
