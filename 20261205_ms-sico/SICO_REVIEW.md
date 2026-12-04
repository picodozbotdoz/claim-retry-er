I'll start by fetching the page to see what we're working with.Now let me dig into the paper, the repo, and the benchmark context to check the claims against the wider field.The paper is a PDF, so I'll download and read it directly, and check the base model page in parallel.Two tool hiccups: the artifact directory doesn't exist yet, and one fetch returned unrelated content. Let me set up the workspace and retry.The paper downloaded (20 pages) and both model repos are real. Let me read the paper.I have the full paper. Let me ground the comparison against published AndroidWorld results and check the repo.The fetch tool is returning garbage again, so I'll pull the arXiv page directly.I now have the paper, the model card, the repo, and an independent AndroidWorld comparison table. Let me verify my statistical read on the numbers before writing.Numbers check out. Now I'll build the review as a self-contained report.Let me render it to verify the layout and charts look right.Several fixes needed: an empty chip cell, a nearly invisible baseline bar, stray marks in the line chart, and bad table column widths. Let me correct them.Layout is clean across all sections. Let me do a final validity check before presenting.I read the model card, pulled the 20-page technical report and the repo, and cross-checked the numbers against independently published AndroidWorld results. The full review is in the report above; here's the substance.

## Verdict

**A credible demonstration of a training procedure, not a frontier GUI model.** Seven rounds of data–model co-evolution lift Qwen3.5-4B from **37.4% → 54.3%** on AndroidWorld with ~100K synthetic examples, LoRA on frozen weights, no RL, no human labelling. For that budget it's genuinely good, and the reporting is unusually candid. But the paper has **no ablation isolating the loop**, and the headline gain is less impressive than it looks.

## The one real idea

One per-app **State Machine Graph** does triple duty: it generates UI-understanding/grounding questions, defines which app functions exist (so "coverage" tasks can target unseen ones), and records which transitions still fail. Round-to-round, **94.1% of the 4B model's training tasks are its own earlier execution errors** — a sharp curriculum rather than uniform synthetic data.

## What the numbers actually say

AndroidWorld context (grey bars in the chart are from MAI-UI's published table):

| Model | Score | Read |
|---|---|---|
| Qwen3.5-4B base | 37.4 | — |
| **Sico-GUI-4B** | **54.3** | beats Qwen3-VL-8B (47.6) at half the size |
| **Sico-GUI-9B** | **61.5** | **loses** to GUI-Owl-7B (66.4), Step-GUI-8B (67.7), MAI-UI-8B (70.7) |
| MAI-UI-235B | 76.7 | reported SOTA |

Three findings the paper doesn't foreground:

1. **~70% of the 4B gain is just learning to emit a parseable action.** Base models fail on invalid output format 13.7/116 tasks at 4B (22.7 at 0.8B); after training that goes to *exactly zero* at all sizes. Planning failures barely move (34.7 → 34.0).
2. **At 0.8B the model got *worse* at planning** (33.3 → 45.7 failures) while gaining 16.6 points overall — it traded reasoning for format compliance.
3. **Only 9B shows real capability gain** — format was already clean, planning failures drop by 12 tasks. That's the result that supports the thesis, and the abstract mentions it last.

Also: only 9B peaks at round 7 (0.8B peaks at 5, 2B/4B at 6). With 116 tasks, a single run has a ±9 point 95% CI, so round-to-round moves of 2–5 points carry no information. And 4B vs 9B (7.2 points) is under two standard errors — "bigger is better" isn't established.

## Main criticisms

- **No ablation, in 20 pages.** No single-round baseline, no run with graph-derived data removed, no run with correction tasks removed. Base-vs-final only shows that SFT on 100K examples helps. The causal claim is untested.
- **Trained on the benchmark's own 20 apps.** Normal in this subfield, but it measures in-domain adaptation, not general Android competence. A new app suite means re-running all seven rounds.
- **The 2B anomaly is unexplained.** Base scores run 12.4 / 12.1 / 37.4 / 45.4 — a 3× jump from 2B to 4B is an instruction-following threshold, not a scaling curve, so cross-size Δ values aren't comparable.
- **Unnamed auxiliary models.** The rollout assistant, two evaluators, and question writer are never identified — the flywheel can't be rebuilt. Open weights ≠ open method.
- **Spec inflation.** Card advertises 262,144 context; training truncates at 32,768, serving at 65,536. Compute ("8×H20, 3.4 days") appears only on Hugging Face, absent from the paper.

## If you're considering using it

The **32.6% false-completion rate** at 4B is the number that matters — one in three times it says "done", it's wrong. No measured result on indirect prompt injection, despite the card flagging it. Emulator or disposable device, no real credentials, hard stop, supervisor for anything that writes.

**Bottom line:** the deliverable is the loop, not the checkpoint. Point it at your own app suite and it's a coherent product; download the weights expecting a general Android agent and you'll be disappointed. Reviewed on release day — no independent replication exists yet.
