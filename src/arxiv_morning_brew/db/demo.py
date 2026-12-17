"""Seed data for READ-ONLY demo mode (`DEMO_MODE=1`).

Fictional papers and summaries so a visitor can see a populated digest and
usage dashboard without an API key, a GPU, or any external call.
"""

import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from arxiv_morning_brew.db.models import (
    DigestRun,
    Interest,
    LlmRequestLog,
    Paper,
    Summary,
)

DEMO_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "stat.ML"]

# (arxiv_id, title, authors, categories, abstract, summary, hours_ago)
DEMO_PAPERS: list[tuple[str, str, list[str], list[str], str, str, int]] = [
    (
        "2601.10001",
        "Sparse Mixture Routing for Small Language Models",
        ["A. Delgado", "M. Hoshino", "L. Fontaine"],
        ["cs.AI", "cs.LG"],
        "We study how a sparse mixture-of-experts routing layer behaves when the "
        "total parameter budget is kept under one billion parameters. A lightweight "
        "router is trained jointly with the experts and regularised toward uniform "
        "load. On three instruction benchmarks the model matches a dense baseline "
        "twice its size while using 38% fewer FLOPs per token.",
        "- Problem: dense small models waste compute on tokens that need no extra capacity.\n"
        "- Method: sparse MoE routing with a load-balancing penalty under a 1B budget.\n"
        "- Results: matches a 2x larger dense baseline on three benchmarks, 38% fewer FLOPs.\n"
        "- Why it matters: cheaper serving without a larger checkpoint.",
        3,
    ),
    (
        "2601.10002",
        "Retrieval Augmented Summaries Can Drift: A Controlled Study",
        ["S. Okafor", "J. Lindqvist"],
        ["cs.CL", "cs.AI"],
        "We measure how often retrieval-augmented summarisation systems introduce "
        "claims that are absent from both the retrieved passages and the source "
        "document. Across 1,200 summaries, 6.4% contained at least one unsupported "
        "statement; longer contexts increased the rate. A sentence-level entailment "
        "filter reduced the rate to 1.9%.",
        "- Problem: RAG summaries can add claims not grounded in the sources.\n"
        "- Method: 1,200 summaries annotated for unsupported statements, context length varied.\n"
        "- Results: 6.4% of summaries drifted; an entailment filter cut this to 1.9%.\n"
        "- Why it matters: grounding checks belong in the summarisation pipeline.",
        5,
    ),
    (
        "2601.10003",
        "Latency-Aware Batching for Local LLM Serving",
        ["K. Petrov", "R. Adeyemi"],
        ["cs.LG", "cs.AI"],
        "Single-GPU serving of open models is dominated by queueing delay when several "
        "clients share the device. We propose a latency-aware scheduler that admits a "
        "request only when the predicted time-to-first-token stays under a budget. "
        "Compared with greedy batching it reduces p95 latency by 41% at equal throughput.",
        "- Problem: shared-GPU inference queues inflate tail latency.\n"
        "- Method: admission control using predicted time-to-first-token budgets.\n"
        "- Results: p95 latency down 41% at the same throughput as greedy batching.\n"
        "- Why it matters: interactive use of local models needs predictable latency.",
        7,
    ),
    (
        "2601.10004",
        "Evaluating Tool-Use Agents on Reproducible Benchmarks",
        ["E. Nakamura", "D. Costa", "P. Singh"],
        ["cs.AI"],
        "Agent evaluations are hard to compare because prompts, tools and seeds differ "
        "between papers. We release a harness that pins tool outputs and random seeds "
        "and report baseline results for six open models. Run-to-run variance on the "
        "same model is larger than the gap between the two best models on two tasks.",
        "- Problem: tool-use agent results are not reproducible across papers.\n"
        "- Method: a harness that fixes tool responses and seeds, six open model baselines.\n"
        "- Results: run-to-run variance exceeds the top-two gap on two of four tasks.\n"
        "- Why it matters: small reported gains may be noise.",
        10,
    ),
    (
        "2601.10005",
        "Structured Pruning of Attention Heads with a Calibration Budget",
        ["T. Ibrahim", "Y. Chen"],
        ["cs.LG"],
        "We prune attention heads by importance measured on a small calibration set. "
        "With 128 calibration sequences, 30% of heads can be removed with a 0.6 point "
        "drop on average accuracy, and retraining for one epoch recovers the gap.",
        "- Problem: attention heads are redundant but importance estimates are noisy.\n"
        "- Method: head importance on 128 calibration sequences, then one epoch of recovery.\n"
        "- Results: 30% of heads removed for a 0.6 point drop, recovered after retraining.\n"
        "- Why it matters: cheap inference savings without architecture changes.",
        14,
    ),
    (
        "2601.10006",
        "A Survey of Evaluation Leakage in Code Generation Benchmarks",
        ["M. Rossi", "H. Almeida"],
        ["cs.CL", "cs.AI"],
        "We collect 14 code-generation benchmarks and check for overlap with public "
        "training corpora and with widely used prompt sets. Nine show direct or "
        "near-duplicate leakage. We suggest a reporting checklist for benchmark "
        "authors and a deduplication pass for dataset curators.",
        "- Problem: many code benchmarks leak training data or prompts.\n"
        "- Method: overlap analysis across 14 benchmarks against public corpora.\n"
        "- Results: 9 of 14 show direct or near-duplicate overlap.\n"
        "- Why it matters: leaderboard gains may not reflect generalisation.",
        20,
    ),
    (
        "2601.10007",
        "Depth-Wise Quantisation for On-Device Vision Transformers",
        ["L. Vogel", "S. Mehta"],
        ["cs.CV", "cs.LG"],
        "Block-wise quantisation of vision transformers usually assumes uniform bit "
        "widths. We allocate precision per block using a sensitivity estimate derived "
        "from the Fisher information of the block. An 8 GB device keeps the model "
        "resident while top-1 accuracy falls by 0.4 points relative to int8.",
        "- Problem: uniform quantisation wastes accuracy on insensitive vision blocks.\n"
        "- Method: per-block bit allocation from a Fisher-information sensitivity score.\n"
        "- Results: 0.4 point top-1 drop versus int8, fits an 8 GB device.\n"
        "- Why it matters: more headroom for images on consumer hardware.",
        26,
    ),
    (
        "2601.10008",
        "Prompt Compression with Task-Aware Token Selection",
        ["N. Bakker", "C. Souza"],
        ["cs.CL"],
        "Long prompts dominate cost in many production pipelines. We train a small "
        "selector that keeps tokens with high task-specific attention and drops the "
        "rest. On two summarisation and one question-answering task it cuts prompt "
        "length by 45% with less than 0.8 point degradation.",
        "- Problem: prompt length drives cost and latency.\n"
        "- Method: a small task-aware token selector trained on attention signal.\n"
        "- Results: 45% shorter prompts with under 0.8 point drop across three tasks.\n"
        "- Why it matters: directly lowers per-request spend.",
        30,
    ),
    (
        "2601.10009",
        "Caching KV States Across Similar Requests",
        ["V. Kaur", "F. Moretti"],
        ["cs.LG", "cs.AI"],
        "Similar prompts share large prefixes, yet most serving stacks recompute "
        "their key/value projections every time. We index cached prefixes by "
        "content hash and reuse them when a request extends a known prefix. "
        "Cache hit rate reaches 62% on a chat trace and time-to-first-token "
        "drops by half.",
        "- Problem: shared prompt prefixes are recomputed on every request.\n"
        "- Method: content-addressed prefix cache for KV states.\n"
        "- Results: 62% hit rate on a chat trace, time-to-first-token halved.\n"
        "- Why it matters: large savings for chat and RAG workloads.",
        34,
    ),
    (
        "2601.10010",
        "Benchmarking Vision-Language Models on Lab Safety Signage",
        ["P. Novák", "A. Wanjiru"],
        ["cs.CV"],
        "We assemble 2,300 photographs of laboratory safety signs from open sources "
        "and evaluate six vision-language models on reading and following them. "
        "Recognition is high for standard symbols and poor for hand-written notes. "
        "A small classification head beats the largest model on symbol recall.",
        "- Problem: no benchmark for reading lab safety signage.\n"
        "- Method: 2,300 open-licensed sign photos, six vision-language models evaluated.\n"
        "- Results: strong on standard symbols, weak on handwritten notes; "
        "small head wins recall.\n"
        "- Why it matters: safety-relevant images expose a real weakness.",
        40,
    ),
    (
        "2601.10011",
        "Distribution Shift Detection with Margin Scores",
        ["R. Alvarez", "J. Park"],
        ["stat.ML", "cs.LG"],
        "We show that the margin between the top two predicted classes is a "
        "competitive out-of-distribution score when combined with a simple "
        "normalisation per class. The method needs no retraining and improves "
        "AUROC by 4 to 7 points on three image benchmarks over max-logit scores.",
        "- Problem: detecting input distribution shift cheaply.\n"
        "- Method: normalised top-class margin score, no retraining required.\n"
        "- Results: +4 to +7 AUROC over max-logit on three image benchmarks.\n"
        "- Why it matters: a simple guard before trusting predictions.",
        46,
    ),
    (
        "2601.10012",
        "Sampling Matters: Variance in Small-Batch Fine-Tuning",
        ["I. Dimitrov", "W. Osei"],
        ["stat.ML"],
        "Fine-tuning results on small datasets vary substantially with the order of "
        "training examples. We report variance across 20 seeds for four tasks and "
        "show that a deterministic curriculum derived from loss ranking halves it "
        "at the same mean accuracy.",
        "- Problem: small-batch fine-tuning is sensitive to example order.\n"
        "- Method: 20-seed variance study on four tasks; a deterministic loss-ranked curriculum.\n"
        "- Results: variance halved, mean accuracy unchanged.\n"
        "- Why it matters: stabilises reported results on small datasets.",
        52,
    ),
    (
        "2601.10013",
        "Agentic RAG with Verification Loops",
        ["G. Lefèvre", "M. Tanaka"],
        ["cs.AI", "cs.CL"],
        "We add a verification loop to an agentic retrieval system: after drafting an "
        "answer the agent queries the retriever with claims it is unsure about. Two "
        "iterations cut hallucinated answers from 11% to 4% on an internal QA set at "
        "the cost of 1.6x more retrieval calls.",
        "- Problem: agentic RAG still produces unsupported claims.\n"
        "- Method: up to two extra retrieval rounds targeted at uncertain claims.\n"
        "- Results: hallucinated answers drop from 11% to 4% for 1.6x retrieval calls.\n"
        "- Why it matters: a tunable accuracy/latency trade-off.",
        58,
    ),
    (
        "2601.10014",
        "What Does a Low-Rank Adaptation Actually Learn?",
        ["B. Adeleke", "C. Laurent"],
        ["cs.LG"],
        "We project LoRA updates onto the base model's singular directions for "
        "several instruction datasets. Most of the update energy lies in a "
        "small subspace that is largely shared between tasks, while task-specific "
        "behaviour sits in a lower-ranked residual.",
        "- Problem: LoRA adapters work but their updates are poorly understood.\n"
        "- Method: project adapter updates onto the base model's singular directions.\n"
        "- Results: most energy is in a small shared subspace across tasks.\n"
        "- Why it matters: informs adapter merging and reuse.",
        61,
    ),
    (
        "2601.10015",
        "Confidence Calibration of Retrieval Scores Under Domain Shift",
        ["H. Meier", "S. Iyer"],
        ["stat.ML", "cs.CL"],
        "Retrieval scores such as cosine similarity are not calibrated probabilities. "
        "We fit a lightweight temperature model on in-domain pairs and test it on "
        "shifted corpora. Expected calibration error drops from 0.19 to 0.06 while "
        "retrieval ranking stays unchanged.",
        "- Problem: retrieval similarity scores are not probabilities.\n"
        "- Method: scikit-style temperature scaling fitted on in-domain pairs.\n"
        "- Results: ECE drops from 0.19 to 0.06, ranking unchanged.\n"
        "- Why it matters: lets thresholds mean the same thing across corpora.",
        66,
    ),
    (
        "2601.10016",
        "Evaluating Sentence Embeddings for German Scientific Text",
        ["L. Zimmer", "A. Kovács"],
        ["cs.CL", "cs.LG"],
        "We release a small German-language scientific-sentence similarity set and "
        "evaluate 11 multilingual and German embedding models on it. Multilingual "
        "models trained on scientific paraphrases outperform general-purpose ones "
        "by 5 points on Spearman correlation with human judgements.",
        "- Problem: no German scientific sentence-similarity evaluation set.\n"
        "- Method: release a small judged set and evaluate 11 embedding models.\n"
        "- Results: science-tuned multilingual models beat general ones by 5 Spearman points.\n"
        "- Why it matters: fills a language gap in retrieval evaluation.",
        70,
    ),
]


async def seed_demo_data(session: AsyncSession) -> None:
    """Populate sample papers, interests, usage logs and run history once."""
    existing = await session.scalar(select(func.count(Paper.id)))
    if existing:
        return

    now = datetime.datetime.now(datetime.UTC)
    interest_rows = {
        row[0] for row in (await session.execute(select(Interest.arxiv_category))).all()
    }
    for cat in DEMO_CATEGORIES:
        if cat not in interest_rows:
            session.add(Interest(user_id=1, arxiv_category=cat))

    total_prompt = 0
    total_completion = 0
    for arxiv_id, title, authors, categories, abstract, summary_text, hours_ago in DEMO_PAPERS:
        published = now - datetime.timedelta(hours=hours_ago)
        paper = Paper(
            arxiv_id=arxiv_id,
            title=title,
            authors=[{"name": name} for name in authors],
            abstract=abstract,
            pdf_url=f"https://arxiv.org/pdf/{arxiv_id}",
            published_date=published,
            categories=categories,
            fetched_at=now - datetime.timedelta(hours=max(hours_ago - 2, 0)),
        )
        session.add(paper)
        await session.flush()
        session.add(
            Summary(
                paper_id=paper.id,
                content=summary_text,
                provider="demo",
                model="demo-summary-model",
            )
        )

        prompt_tokens = 700 + (hash(arxiv_id) % 700)
        completion_tokens = 90 + (hash(arxiv_id) % 120)
        total_prompt += prompt_tokens
        total_completion += completion_tokens
        session.add(
            LlmRequestLog(
                provider="demo",
                model="demo-summary-model",
                endpoint="/chat/completions",
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
                estimated_cost_usd=_demo_cost(prompt_tokens, completion_tokens),
                created_at=now - datetime.timedelta(hours=hours_ago),
            )
        )

    session.add(
        DigestRun(
            started_at=now - datetime.timedelta(hours=2, minutes=4),
            finished_at=now - datetime.timedelta(hours=2, minutes=1),
            status="ok",
            categories=len(DEMO_CATEGORIES),
            papers_fetched=len(DEMO_PAPERS),
            papers_new=len(DEMO_PAPERS),
            summaries_generated=len(DEMO_PAPERS),
            summaries_cached=0,
            failures=0,
            llm_ms_total=len(DEMO_PAPERS) * 1840,
        )
    )
    await session.commit()


def _demo_cost(prompt_tokens: int, completion_tokens: int) -> float:
    """Cost for a demo log row, using the same rates as the running config."""
    from arxiv_morning_brew.services.summaries import estimate_cost_usd

    return estimate_cost_usd(prompt_tokens, completion_tokens)
