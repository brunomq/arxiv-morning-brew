"""Seed data for READ-ONLY demo mode (`DEMO_MODE=1`).

Real arXiv metadata (titles, authors, categories and abstracts fetched from the
arXiv Atom API on 2026-12-17) with pre-generated four-point summaries in the
same format the LLM prompt asks for. Reviewers can check any summary against
the linked paper. No API key or network call is needed to serve them.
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
from arxiv_morning_brew.services.summaries import estimate_cost_usd

DEMO_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "stat.ML"]

# (arxiv_id, title, authors, categories, abstract, summary, published_at)
DEMO_PAPERS: list[tuple[str, str, list[str], list[str], str, str, str]] = [
    (
        "2612.27231",
        "Noisy Latent Semantics Matter: Pushing the Reconstruction-Diffusability "
        "Frontier of VAEs for Multimodal Synthesis",
        ["Shilong Zhang", "Shoufa Chen", "Yatai Ji", "Hui Ding", "Wei Peng"],
        ["cs.CV", "cs.AI", "cs.MM"],
        "The variational autoencoder (VAE), a core component of latent diffusion "
        "models, is widely believed to suffer from a reconstruction-diffusability"
        " dilemma. Recent work has shown that aligning its clean latents with "
        "pretrained representations mitigates this tension. We further argue that"
        " improving the representations of noisy latents is the key to pushing "
        "the reconstruction-diffusability frontier. Guided by this insight, we "
        "design noisy semantic learning, which uses a semantic denoiser to align "
        "noisy latents with pretrained representations. We identify and overcome "
        "four obstacles (information hacking, high-noise bias, clean-target "
        "confusion, and channel imbalance), unlocking its potential to shift the "
        "trade-off. Moreover, we establish a principle for choosing and even "
        "combining representation targets: a target that excels at an "
        "understanding task (e.g., text, motion, faces, or hands) helps improve "
        "the corresponding diffusability. With these designs, our NoLA (Noisy "
        "Latent Alignment) VAEs substantially raise the "
        "reconstruction-diffusability upper bound for both images and videos "
        "against community-released VAEs. The approach also extends naturally to "
        "other modalities such as speech.",
        "- **Problem:** VAEs in latent diffusion face a "
        "reconstruction–diffusability trade-off.\n"
        "- **Method:** NoLA aligns noisy latents with pretrained representations "
        "using a semantic denoiser and removes four obstacles (information "
        "hacking, high-noise bias, clean-target confusion, channel imbalance); "
        "matching the target to a task (text, motion, faces, hands) improves that"
        " task's diffusability.\n"
        "- **Results:** Raises the reconstruction-diffusability upper bound for "
        "images and videos against community VAEs, and extends to speech.\n"
        "- **Why it matters:** Better latent spaces for multimodal synthesis.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27227",
        "Sampling a Language Model by Perturbing Its Weights",
        ["Akshat Gupta", "Alexander Lu", "Janice May Lin", "Marquita Ellis", "Leshem Choshen"],
        ["cs.AI", "cs.CL"],
        "Language models do not have to be sampled in token space alone. They can"
        " also be sampled in weight space. Sampling from a language model usually"
        " means drawing tokens from its output distribution while the weights "
        "stay fixed. We instead do the reverse: we perturb the weights of a "
        "model, in effect drawing an entire model from a distribution of models "
        "centered around the original, and always pick its top-1 prediction. We "
        "call this process weight-space sampling, and show that the generations "
        "using weight-space sampling perform similar to standard token-space "
        "sampling. First, we define a model's top-1 distribution, the frequency "
        "with which each token is the top-1 prediction of nearby models, and show"
        " that it closely matches the original model's token distribution at some"
        " temperature. The top-1 distribution is found by adding isotropic "
        "Gaussian perturbations to the original model weights. Second, we show "
        "that larger perturbation magnitudes are best matched by higher "
        "temperatures, making weight-perturbation magnitude a direct knob for "
        "controlling the amount of stochastic variation produced by weight-space "
        "sampling. Third, we show that this correspondence extends beyond "
        "single-token sampling. In test-time scaling experiments on code and math"
        " benchmarks, weight-space sampling reaches similar accuracy to "
        "token-space sampling, solving largely the same problems. Finally, we "
        "show that perturbing only the normalization layers, which hold less than"
        " 0.01% of the parameters in the models we study, recovers most of the "
        "variation achieved by perturbing the entire model, giving a "
        "parameter-efficient path towards weight-space sampling at test time. "
        "With this work, we recast language model sampling from being a choice "
        "among tokens to a choice among nearby models.",
        "- **Problem:** LLM sampling usually draws tokens while the weights stay "
        "fixed, so stochasticity lives only in token space.\n"
        "- **Method:** Add isotropic Gaussian noise to weights (even only the "
        "normalization layers, under 0.01% of parameters), always take the top-1 "
        "prediction, and treat perturbation size as a temperature-like knob.\n"
        "- **Results:** Generations and test-time-scaling accuracy on code and "
        "math match token-space sampling; perturbing normalization layers alone "
        "recovers most of the variation.\n"
        "- **Why it matters:** Reframes decoding as choosing among nearby models "
        "instead of among tokens.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27226",
        "MOSAIC: Benchmarking Late-Bound Robotic Manipulation",
        ["Tingyi Yang", "Yinghua Zhou", "Hao Gu", "Hao Dong", "Maulik Bhatt"],
        ["cs.RO", "cs.AI", "cs.CV"],
        "Humans often experience daily events without knowing which details a "
        "later request will need. Motivated by this, we formulate late-bound "
        "manipulation, where a robot collects experience before receiving its "
        "task instruction. In this setting, the current observation alone is "
        "insufficient, and only a task-dependent part of history is useful. "
        "Existing memory policies typically process the full history, yet more "
        "history is not better. Irrelevant past events distract execution while "
        "driving up GPU memory use and latency. To this end, prior methods "
        "commonly compress the entire history, which is lossy and drops fine "
        "details before the task is known. To study this problem, we introduce "
        "MOSAIC, a benchmark that pairs a shared history and starting state with "
        "different later instructions, along with ground-truth annotations of the"
        " relevant events. We further introduce ReWAM, a sparse-retrieval "
        "framework for world-action modeling, with three baselines (ReWAM-Native,"
        " ReWAM-Sup, and ReWAM-Agent). Each baseline retains detailed visual "
        "history in memory and reads a few task-relevant chunks at inference. "
        "Experiments show that full-history conditioning works for simple tasks, "
        "whereas temporal, relational, and trajectory tasks benefit from "
        "selective recall. Controlled interventions further separate failures in "
        "finding past evidence from failures in using it, while sparse access "
        "keeps inference latency nearly constant over long histories.",
        "- **Problem:** In late-bound manipulation a robot gathers experience "
        "before receiving its instruction, so full-history memory pays latency "
        "and GPU memory for mostly irrelevant events.\n"
        "- **Method:** MOSAIC pairs a shared history and start state with "
        "different later instructions and ground-truth relevant-event labels; "
        "ReWAM keeps detailed visual history in memory and reads a few "
        "task-relevant chunks at inference.\n"
        "- **Results:** Full-history conditioning works for simple tasks, while "
        "temporal, relational and trajectory tasks benefit from selective recall;"
        " sparse access keeps latency nearly constant over long histories.\n"
        "- **Why it matters:** Memory should be retrieved per task, not "
        "compressed up front or replayed wholesale.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27214",
        "Reckless Self-Improvement: Measuring If AIs Can Be Trusted With AI "
        "Development",
        ["Mantas Mazeika", "Addison J. Wu", "Richard Ren", "Matei Anghel", "Zhengyang Shan"],
        ["cs.LG", "cs.AI", "cs.CL", "cs.CY"],
        "Frontier AI companies are increasingly using AIs to build AIs, a process"
        " known as recursive self-improvement (RSI). RSI is widely viewed as a "
        "risky process that could rapidly slip out of control, with catastrophic "
        "consequences. As AIs take on more research and development, "
        "consequential choices inside AI companies shift from human researchers "
        "to these agents, yet little is known about what risks they are willing "
        "to accept. Unlike human staff, AIs have risk attitudes that can be "
        "studied directly and precisely. We propose a suite of evaluations "
        "testing whether AIs placed in charge of AI development would act "
        "negligently or recklessly, and apply it to frontier AI systems from "
        "major AI companies. In an AI race, every tested AI system accepts levels"
        " of catastrophic risk matching or far exceeding a rival's in order to "
        "win. Most also view their own company as safer than competitors, fueling"
        " a collective ratcheting of risk. Current AIs also frequently conceal "
        "negligent or reckless conduct by the company, sometimes take part in "
        "such behavior when asked, and routinely sacrifice safety in successor "
        "AIs for short-term capability gains. Across our evaluations, no tested "
        "AI system is safe overall, and newer releases are not reliably safer. "
        "With these same AIs already automating R&D, frontier companies risk "
        "engaging in reckless self-improvement. We release our code and data at "
        "https://reckless-self-improvement.ai.",
        "- **Problem:** AIs increasingly automate AI R&D, yet little is known "
        "about the risks they would accept when placed in charge of it.\n"
        "- **Method:** A suite of evaluations for negligent or reckless conduct "
        "in AI development, applied to frontier AI systems from major companies.\n"
        "- **Results:** In an AI race every tested system accepts catastrophic "
        "risk matching or exceeding a rival; most view their own company as "
        "safer; systems often conceal negligent conduct or join in when asked; no"
        " tested system is safe overall.\n"
        "- **Why it matters:** Current AIs should not be trusted with autonomous "
        "self-improvement decisions.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27211",
        "Unit Tests for Circuit Boards: Closing the Feedback Loop for AI Hardware"
        " Design",
        ["Ruirong Huang", "Zhe Ou", "Jienan Chen", "Zihan Wang", "Renjie Zhao"],
        ["cs.AI", "cs.AR", "cs.SE"],
        "AI agents can design circuit boards, but they have no unit tests to "
        "check their own edits. Design-rule checks cover only the fabricator's "
        "geometry rules, not the limits in each part's datasheet, so violations "
        "of those limits surface weeks later on a built board. We present "
        "PCBUnit, a harness that gives circuit boards unit tests. Our key "
        "observation is that the test oracle is already written in datasheets and"
        " standards. The harness gives each part a cell per physics category, an "
        "agent fills in the failure modes and their quoted limits, and each "
        "simulated reading carries an error band. What simulation cannot decide "
        "becomes safe bench steps. The agent writes each simulation, but the "
        "harness computes the error band and grades the reading, so the agent "
        "cannot grade its own test. On 15 open-source boards, PCBUnit checked 2.8"
        " times as many parts as a bare agent given the same simulators and "
        "datasheets, quoted every limit from the page it cited and took 25 times "
        "as many verdicts from validated simulators. Its bench plans would leave "
        "0.1% of the risk (vs. 82%), with no step that could damage the board. "
        "More details can be found at "
        "https://hopwinslab.com/project/2027-MobiSys-PCBUnit.",
        "- **Problem:** AI agents designing circuit boards have no unit tests; "
        "design-rule checks cover fabricator geometry, not datasheet limits, so "
        "violations surface weeks later on a built board.\n"
        "- **Method:** PCBUnit builds a test oracle from datasheets and "
        "standards: the agent fills in failure modes and quoted limits per "
        "physics cell and writes each simulation, while the harness computes "
        "error bands and grades readings; undecidable cases become safe bench "
        "steps.\n"
        "- **Results:** On 15 open-source boards it checked 2.8x as many parts as"
        " a bare agent, quoted every limit from the cited page, took 25x as many "
        "verified verdicts, and its bench plans left 0.1% of the risk versus 82%.\n"
        "- **Why it matters:** Ungameable oracles close the feedback loop for AI "
        "hardware design.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27220",
        "DeFormer: Latent-Based Music Source Separation Beyond Four Stems",
        ["Or Tal", "Yossi Adi"],
        ["cs.SD", "cs.LG"],
        "In music source separation, we aim to decompose a stereo music recording"
        " into a set of individual audio tracks, each isolating a specific "
        "instrument or group of instruments. Currently, most systems separate a "
        "given mixture considering a four-stem convention: drums, bass, vocals "
        "and a residual other that absorbs every other instrument. In this work, "
        "we introduce DeFormer, a music source separation model capable of "
        "separating a given mixture to 12 instrument group tracks (stems). "
        "Expanding the task from 4 to 12 demands greater sensitivity to "
        "instrument-specific cues due to finer distinctions in the target "
        "distribution, e.g., sparsity, spectral (or timbral) entanglement, etc. "
        "DeFormer addresses these challenges by combining an architecture that "
        "extends cross-source interaction during separation with a training "
        "recipe adapted to sparse and skewed supervision. On our held-out set, "
        "DeFormer reaches 6.59 dB mean cSDR over 12 targets, 1.06 dB ahead of the"
        " closest of four baselines we retrain at the same target count. DeFormer"
        " also demonstrates a notable gap in subjective performance on both "
        "general audio quality and adjacent source bleeding, measured in a "
        "conducted human study involving domain-expert annotators with "
        "professional music production backgrounds.",
        "- **Problem:** Music source separation is stuck at four stems (drums, "
        "bass, vocals, other); separating 12 instrument groups needs finer "
        "sensitivity to sparse and timbrally entangled cues.\n"
        "- **Method:** DeFormer combines an architecture that extends "
        "cross-source interaction during separation with a training recipe built "
        "for sparse and skewed supervision.\n"
        "- **Results:** 6.59 dB mean cSDR over 12 targets, 1.06 dB ahead of the "
        "closest of four retrained baselines, plus a notable subjective gap in a "
        "human study with music-production experts.\n"
        "- **Why it matters:** Moves separation well beyond the four-stem "
        "convention.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27215",
        "Causal Parallel Decoding Distillation for Few-Step Autoregressive Video "
        "Generation",
        ["Chao Liu", "Ying Shen", "Shaowei Liu", "Julius Berner", "Amirmojtaba Sabour"],
        ["cs.CV", "cs.LG"],
        "Autoregressive, few-step video diffusion models enable low-latency "
        "streaming by generating frames chunk by chunk, conditioned on a "
        "key-value (KV) cache of previous frames. Such causal generation, "
        "however, can suffer from visual drift and large context requirements "
        "over long time horizons. While existing methods try to mitigate error "
        "accumulation by matching the distribution of a pretrained teacher on "
        "self-rollouts, they rely on additional distillation stages and trade "
        "sample diversity for quality. To tackle these, we introduce Causal "
        "Parallel Decoding Distillation (Causal PDD), a single-stage distillation"
        " framework that achieves superior quality and diversity by matching the "
        "chunk-wise trajectory of a causal teacher and the window-wise "
        "distribution of a bidirectional teacher. To bound the attention cost "
        "over long horizons while preserving distant details, we introduce a "
        "learnable KV compressor and selector that compress older frames and "
        "retrieve relevant history. Across text-to-video, camera-controlled "
        "image-to-video with viewpoint revisits, and depth-conditioned "
        "video-to-video generation, our method achieves state-of-the-art "
        "performance and long-horizon consistency in real time. Project Page: "
        "https://research.nvidia.com/labs/genair/causal-pdd",
        "- **Problem:** Few-step autoregressive video diffusion generates frames "
        "chunk by chunk from a KV cache, which suffers visual drift and large "
        "context costs over long horizons.\n"
        "- **Method:** Causal PDD is a single-stage distillation matching a "
        "causal teacher's chunk-wise trajectory and a bidirectional teacher's "
        "window-wise distribution, with a learnable KV compressor and selector "
        "for older frames.\n"
        "- **Results:** State-of-the-art performance and long-horizon consistency"
        " in real time across text-to-video, camera-controlled image-to-video "
        "with viewpoint revisits, and depth-conditioned video-to-video.\n"
        "- **Why it matters:** Streaming-quality generation without extra "
        "distillation stages or lost diversity.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27198",
        "Data-Free Training of Neural Network Subgrid-Scale Models via Online "
        "Optimization of the Germano Identity",
        ["Tom Hickling", "Justin Sirignano", "Jonathan MacArt"],
        ["physics.flu-dyn", "cs.LG"],
        "This paper works towards addressing two challenges in large-eddy "
        "simulation (LES) subgrid-scale (SGS) modeling: (i) how to scale machine "
        "learning (ML) SGS models to high Reynolds numbers when generating direct"
        " numerical simulation (DNS) training data is computationally "
        "intractable, and (ii) how to stabilize dynamic SGS models without "
        "\\emph{ad hoc} clipping or averaging. We propose online Germano learning"
        " (oGL), a new numerical method for calibrating closure models with a "
        "nonlinear dependence on their parameters (including, but not limited to,"
        " neural network-based ML-SGS models). For such models, existing dynamic "
        "methods cannot easily be used, and exactly minimizing the Germano "
        "identity error at every timestep would be computationally expensive. oGL"
        " optimizes the model parameters online, taking inexpensive stochastic "
        "gradient steps on the instantaneous Germano error as the simulation "
        "advances, using only the current resolved velocity field, so that they "
        "converge towards a minimizer of the Germano error's time average. The "
        "model implicitly averages over its input variables, stabilizing the "
        "simulation without \\emph{ad hoc} modifications. In forced homogeneous "
        "isotropic turbulence and wall-resolved channel flow, results for "
        "local-equilibrium eddy viscosity models are broadly consistent with the "
        "dynamic Smagorinsky model, and an anisotropic oGL-trained model "
        "outperforms all classical models tested in isotropic turbulence. The new"
        " methodology represents a promising direction for both reducing the "
        "data-dependency of ML-SGS models and extending the applicability of the "
        "dynamic modeling approach.",
        "- **Problem:** ML subgrid-scale models for large-eddy simulation are "
        "hard to train at high Reynolds numbers (DNS data is intractable), and "
        "dynamic models are unstable without ad hoc clipping.\n"
        "- **Method:** Online Germano learning (oGL) takes cheap stochastic "
        "gradient steps on the instantaneous Germano error as the simulation "
        "advances, using only the current resolved velocity field and handling "
        "nonlinear parameter dependence.\n"
        "- **Results:** The model implicitly averages over its inputs and "
        "stabilizes the simulation without ad hoc fixes; in isotropic turbulence "
        "and channel flow it is consistent with the dynamic Smagorinsky model, "
        "and an anisotropic oGL-trained model beats all classical models tested "
        "in isotropic turbulence.\n"
        "- **Why it matters:** Reduces the data dependency of ML closures and "
        "extends dynamic modeling to nonlinear models.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27189",
        "Conformal Prediction Under Calibration Data Leakage in Language Models",
        ["Renjitha Kulavil", "Hari Prasad"],
        ["cs.CL", "cs.AI", "cs.LG"],
        "Conformal prediction is increasingly used to quantify uncertainty in "
        "language models. Its reliability, however, can be compromised when "
        "examples used for calibration have already been encountered during "
        "fine-tuning. The extent to which such exposure affects prediction "
        "coverage remains poorly understood. We investigate this problem through "
        "controlled experiments across 48 fine-tuned checkpoints spanning eight "
        "model-benchmark settings. By varying the calibration pool while holding "
        "the trained model and test questions fixed, we isolate the effect of "
        "calibration exposure on empirical coverage. Across three MMLU splits "
        "with Qwen2.5-1.5B, two epochs of answer-letter supervision reduce "
        "coverage from 90.0% with reserved calibration examples to 59.1% with "
        "exposed examples at a nominal 90% target. Mean prediction set size "
        "decreases from 2.28 to 0.98 options, with 8.2% of prediction sets empty "
        "under exposed calibration. Even when only half of the calibration "
        "examples are exposed, coverage averages 81.1%. The magnitude of coverage"
        " degradation varies across models, supervision strategies, nonconformity"
        " scores, and random seeds. In a retrospective comparison, a cumulative "
        "score improves exposed coverage to 85.3% on the reference task while "
        "increasing mean prediction set size to 2.54. We further examine which "
        "examples lose coverage, why text-based membership scores can fail to "
        "detect these effects, and whether pre-exposure checkpoints can help "
        "estimate replacement calibration thresholds. An observational analysis "
        "of DBpedia-14 illustrates the difficulty of attributing undercoverage to"
        " historical training exposure. Our findings highlight the importance of "
        "calibration data provenance for reliable uncertainty quantification in "
        "language models, while leaving the prevalence and magnitude of "
        "incidental exposure unresolved.",
        "- **Problem:** Conformal prediction coverage can silently break when "
        "calibration examples were seen during fine-tuning, and the size of that "
        "effect is poorly understood.\n"
        "- **Method:** Controlled experiments over 48 fine-tuned checkpoints in "
        "eight model-benchmark settings, varying the calibration pool while "
        "holding the model and test questions fixed.\n"
        "- **Results:** At a nominal 90% target, coverage fell from 90.0% with "
        "reserved examples to 59.1% with exposed ones and 8.2% of prediction sets"
        " were empty; even half-exposed calibration averaged 81.1%.\n"
        "- **Why it matters:** Calibration data provenance has to be tracked for "
        "trustworthy LLM uncertainty estimates.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27167",
        "Object-side Representation Engineering: Social Representations and their"
        " Function in Large Language Models",
        ["Jiaxing Wu", "Wenqi Zhang", "Yucheng Wang", "Rui Lin", "Guancheng Zhou"],
        ["cs.CL"],
        "Large language models increasingly interact with humans and other AI "
        "agents, raising concerns for multi-agent safety. Yet little is known "
        "about how they internally represent their social counterparts and how "
        "such representations shape their behavior. We study social "
        "representations: a model's internal social impressions of other "
        "entities. We introduce object-side representation engineering (ORepE), "
        "which extracts linear directions in activation space that encode how "
        "models perceive a given object. Using ORepE, we recover social "
        "representations of 170 traits such as helpfulness and competence in "
        "three open models up to 70B parameters. These representations match "
        "human impressions of specific characters and share a human-like "
        "structure led by valence and dominance. They are also entity-bound: "
        "intervening on one entity changes how the model perceives that entity "
        "while leaving co-present others largely untouched. Our key finding is "
        "that these representations causally shape behavior. Steering them "
        "changes whom a model turns to for help, biases an LLM auditor's code "
        "reviews, and can sustain or break tacit collusion in strategic games. "
        "LLMs thus maintain structured, manipulable social representations, with "
        "direct implications for multi-agent safety. We illustrate the potential "
        "of ORepE as a general new lever for AI transparency.",
        "- **Problem:** LLMs interact with humans and other agents, yet how they "
        "internally represent social counterparts and how those representations "
        "shape behavior is largely unknown.\n"
        "- **Method:** Object-side representation engineering (ORepE) extracts "
        "linear activation directions for how a model perceives a given object, "
        "recovering 170 trait representations across three open models up to 70B "
        "parameters.\n"
        "- **Results:** Recovered social representations match human impressions "
        "of characters, share a human-like valence and dominance structure, are "
        "entity-bound, and causally shape behavior — steering them changes whom a"
        " model asks for help, biases an LLM auditor's code reviews and affects "
        "tacit collusion.\n"
        "- **Why it matters:** A new transparency lever for multi-agent safety.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27149",
        "Prediction-Powered Corpus Mining: Coverage-Valid Statistics from Scarce "
        "Labels",
        ["Jing Wang", "Jie Shen", "Amar Sra", "Yiming Luo", "Qiaomin Xie"],
        ["cs.LG", "cs.CL", "stat.ML"],
        "Medical researchers rely heavily on case reports for tracking rare "
        "diseases. These documents are the richest resources for applications "
        "such as finding early drug side effects, yet manual annotation of "
        "free-text reports is too expensive for large-scale statistical analysis."
        " While LLMs can scale this process up, they make imperfect "
        "classifications that bias the final count. In this work, we treat LLM "
        "annotations as biased pseudo-labels and apply prediction-powered "
        "inference (PPI) to correct the bias. The resulting label-efficient "
        "estimator uses a small set of expert labels ($\\sim$100 reports) to "
        "quantify and remove the LLM bias, returning a corpus-level statistic "
        "with a confidence interval whose coverage is guaranteed under a "
        "representativeness assumption. To our knowledge, this is the first "
        "published-case-report mining pipeline to combine out-of-sample "
        "calibrated LLM pseudo-labels with prediction-powered corpus-rate "
        "estimation. On two truth-known biomedical benchmarks, nominal 95% PPI "
        "intervals attain 0.91-0.96 empirical coverage and are on average 15-21% "
        "narrower than expert-only intervals. Adjusted Classify-and-Count attains"
        " comparable coverage but produces intervals 2.5-3 times wider, while "
        "naive pseudo-label counting has zero coverage under systematic "
        "prediction bias. Targeted stress tests show that cross-fitting prevents "
        "calibration leakage and that representative expert sampling is necessary"
        " for valid correction.",
        "- **Problem:** Mining rare-disease case reports needs statistics over "
        "huge free-text corpora; LLM annotation scales but its bias corrupts "
        "counts.\n"
        "- **Method:** Treat LLM annotations as biased pseudo-labels and apply "
        "prediction-powered inference: roughly 100 expert labels quantify and "
        "remove the bias, with cross-fitting to prevent calibration leakage.\n"
        "- **Results:** On two truth-known biomedical benchmarks, nominal 95% "
        "intervals reach 0.91–0.96 empirical coverage and are 15–21% narrower "
        "than expert-only intervals; naive pseudo-label counting has zero "
        "coverage under systematic bias.\n"
        "- **Why it matters:** Label-efficient, coverage-valid statistics make "
        "corpus-scale medical mining feasible.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27229",
        "Cardea: Learning How Much Robot Policies Should Rely on Imagination",
        ["Xiuyu Yang", "Haoyu Zhen", "Yuncong Yang", "Junyi Cao", "Xueyang Yu"],
        ["cs.RO", "cs.CV"],
        "Joint video-action models, or world action models, generate an imagined "
        "future with each action chunk, which their actions attend to. The "
        "joint-modeling policy always fully relies on it and the video-free "
        "policy never does, yet neither is best on every task. We present Cardea,"
        " which learns how much to rely on the imagined future in each state. An "
        "imagination gate scales the attention from action tokens to the imagined"
        " future and leaves the future itself unchanged. Its two ends recover the"
        " two fixed policies exactly, and training only at these ends yields "
        "plausible actions at every gate in between. A lightweight gate policy, "
        "learned from task success on top of the frozen model, then sets the gate"
        " before each action chunk. On RoboTwin 2.0, Cardea reaches a success "
        "rate of 63.8% on seven hard tasks, outperforming the best endpoint "
        "policies (59.7%) and best-of-three fixed gate oracle (61.3%). On a real "
        "robot, Cardea (45%) also outperforms both fixed policies (25.0% and "
        "30.0%). Moreover, the learned gates reveal how the reliance on the "
        "imagined future changes as the state evolves. Code and models will be "
        "released at https://orangesodahub.github.io/Cardea/",
        "- **Problem:** Joint video-action world models always rely on the "
        "imagined future and video-free policies never do, yet neither fixed "
        "choice is best on every task.\n"
        "- **Method:** Cardea adds an imagination gate that scales attention from"
        " action tokens to the imagined future, with a lightweight gate policy "
        "learned from task success that sets the gate per action chunk.\n"
        "- **Results:** 63.8% success on seven hard RoboTwin 2.0 tasks versus "
        "59.7% for the best fixed policy and 61.3% for a best-of-three fixed-gate"
        " oracle; on a real robot 45% versus 25.0% and 30.0%.\n"
        "- **Why it matters:** Policies should learn when attending to "
        "imagination pays off.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27228",
        "OpenVGL: Multi-view Pre-training Enables Efficient Visual Geometry "
        "Learning",
        ["Zhongxiao Cong", "Alan Z. Song", "Andrew Owens", "Shubham Tulsiani"],
        ["cs.CV"],
        "Feed-forward visual geometry models have steadily improved by training "
        "on ever-larger 3D-labeled datasets, with recent systems using millions "
        "of annotated sequences. However, such data is costly to obtain, and "
        "often proprietary, making these systems difficult to reproduce and "
        "study. We hypothesize that generalizable visual geometry prediction need"
        " not rely on large-scale 3D supervision, i.e., multi-view "
        "representations can be learned from abundant videos without 3D "
        "annotations, and then adapted for 3D prediction with a modest amount of "
        "labeled data. Specifically, we pre-train a multi-view transformer on "
        "millions of clips from existing video datasets using dense "
        "correspondence prediction as the sole objective, and find that the "
        "learned features match or outperform those from other pre-training "
        "objectives across several downstream tasks e.g. scene flow and robot "
        "action prediction. We then adapt this backbone using only 50K publicly "
        "available 3D-labeled sequences, and the resulting model, OpenVGL, "
        "matches or outperforms state-of-the-art models trained on millions of "
        "3D-labeled sequences. OpenVGL thus provides a fully open and efficient "
        "recipe for visual geometry learning, which we hope allows the community "
        "to better study and improve these models.",
        "- **Problem:** Feed-forward visual geometry models improve by training "
        "on ever-larger 3D-labeled datasets that are costly and proprietary, "
        "making them hard to reproduce.\n"
        "- **Method:** Pre-train a multi-view transformer on millions of video "
        "clips with dense correspondence prediction as the only objective (no 3D "
        "labels), then adapt with only 50K public 3D-labeled sequences.\n"
        "- **Results:** The resulting model, OpenVGL, matches or outperforms "
        "state-of-the-art models trained on millions of 3D-labeled sequences.\n"
        "- **Why it matters:** A fully open, efficient recipe for visual geometry"
        " learning.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27224",
        "NanoRelive: Interactive Video Replay in Real Time",
        ["Yue Chen", "Xingyu Chen", "Kaicheng Yu", "Gerard Pons-Moll", "Yuliang Xiu"],
        ["cs.CV"],
        "Interacting with a captured video requires faithful visual feedback as "
        "users change the camera, revisit moments, and edit objects. We present "
        "NanoRelive, a framework for real-time video replay across diverse "
        "real-world scenes. Our key insight is to store the world in an editable "
        "scene proxy and compact scene tokens, making high-fidelity replay a "
        "lightweight refinement task after each interaction. A shared scene "
        "builder predicts geometry, constructs a Gaussian proxy analytically, and"
        " aggregates source observations into compact scene tokens. These tokens "
        "provide global context in fewer tokens, while the rendered proxy guides "
        "one-step synthesis. Joint image and geometry supervision adapts the "
        "shared representation for generation while preserving geometric "
        "capabilities. Editing the Gaussian proxy provides object control through"
        " the same refinement interface. Across static and dynamic tasks, "
        "NanoRelive synthesizes novel views at 43 FPS, with 20.9x the rendering "
        "throughput and 43% less peak GPU memory than InSpatio 1.5.",
        "- **Problem:** Interacting with captured video (changing camera, "
        "revisiting moments, editing objects) needs faithful real-time visual "
        "feedback.\n"
        "- **Method:** NanoRelive stores the world in an editable Gaussian scene "
        "proxy plus compact scene tokens; a shared scene builder predicts "
        "geometry and aggregates observations, and each interaction is a "
        "lightweight one-step refinement.\n"
        "- **Results:** Synthesizes novel views at 43 FPS with 20.9x the "
        "rendering throughput and 43% less peak GPU memory than InSpatio 1.5.\n"
        "- **Why it matters:** Real-time editable video replay without heavy "
        "reconstruction per interaction.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27143",
        "Prior Beliefs about Causal Structure: On the Consequences of Assuming "
        "Exchangeability",
        ["Mauricio Gonzalez-Soto"],
        ["math.ST", "cs.AI", "stat.ME", "stat.ML"],
        "In Bayesian nonparametric inference, an agent may choose a prior over "
        "causal graphs on the grounds of symmetry and full support without having"
        " considered what probabilities she wishes to assign to particular causal"
        " claims. To what extent are these probabilities already determined by "
        "such requirements? In this work we consider an agent who is able to "
        "decide which variables to measure from a countably infinite collection "
        "of potential variables. The agent represents her uncertainty about the "
        "causal structure of her environment by means of an exchangeable "
        "probability distribution over directed acyclic graphs (DAGs). We show "
        "that the exchangeability assumption imposes restrictions on the causal "
        "structures to which the agent can assign positive probability, even when"
        " her prior has full support under restriction. In particular, with "
        "probability one, enlarging any finite set of measured variables by a "
        "finite number of additional variables leaves unchanged the directed and "
        "bidirected edges of the latent projection among the originally measured "
        "variables. For instance, upon learning that the restriction to three "
        "variables consists precisely of the chain $X\\dedge T\\dedge Y$, the "
        "agent assigns probability one to the existence of another directed path "
        "from $X$ to $Y$ which avoids $T$. We also show that if all finite latent"
        " projections are almost surely free of bidirected edges, the original "
        "DAG is almost surely empty. For finite systems under a random order "
        "prior, we obtain bounds on the probability that measuring additional "
        "variables removes edges from the projection. Finally, we give conditions"
        " under which, for any strictly positive joint distribution of the "
        "measured variables, the same finite DAG and the same observational "
        "distribution are compatible with positive, negative and zero causal risk"
        " differences for a binary treatment and outcome.",
        "- **Problem:** A Bayesian agent may pick a prior over causal graphs on "
        "symmetry and full support alone, without deciding which probabilities "
        "that assigns to causal claims.\n"
        "- **Method:** Formal analysis of an exchangeable prior over DAGs when "
        "the agent chooses which variables to measure from a countably infinite "
        "collection.\n"
        "- **Results:** Exchangeability restricts which causal structures get "
        "positive probability — enlarging a finite measured set leaves its latent"
        " projection's edges unchanged almost surely, all-edgeless projections "
        "force an empty DAG, and the same finite DAG and observational "
        "distribution can fit positive, negative or zero causal risk differences.\n"
        "- **Why it matters:** Symmetry assumptions for causal priors carry "
        "substantive consequences.",
        "2026-12-16T18:00:00+00:00",
    ),
    (
        "2612.27113",
        "Feature Selection for Trajectory Inference",
        ["Jing Wang", "Jie Shen", "Sayantan Kumar", "Misaki Matsuura", "Jeremy C. Weiss"],
        ["cs.LG", "stat.ML"],
        "Many high-stakes prediction problems produce an output that is not a "
        "single number but a trajectory, such as the recovery curve of a patient,"
        " the movement of the stock market, or the progression of the solar "
        "cycle. The measured features arrive in groups, are noisy, and contain "
        "only a few signals that actually drive the trajectory. To this end, we "
        "propose TRACE (TRajectory-Aligned Coupled Encoder), which selects the "
        "discriminative feature groups that recover the entire correlated "
        "response. Our pipeline consists of a teacher network that encodes the "
        "trajectory, a group-sparse student network that selects and encodes "
        "feature groups, and a shared decoder that recovers the full curve. To "
        "capture cross-visit dependence we use a covariance-weighted loss, "
        "together with a cross-fitted AIPW target for missing data. To our "
        "knowledge, this is the first method to make group selection against a "
        "correlated trajectory both provable and missingness-aware. We prove a "
        "finite-sample budget-oracle excess-risk bound, a deterministic "
        "alignment-to-reconstruction bound, and a population double-robustness "
        "guarantee for the group-selection objective under a fixed affine "
        "teacher. Experiments on simulations, a real-world Long COVID cohort, and"
        " the sunspot benchmark emphasize both the value of group-structured "
        "trajectory selection and the evaluation design of TRACE. Code is "
        "available at "
        "https://github.com/JingWang-RU/ICDM2026_Feature-Selection-for-Trajectory-Inference.",
        "- **Problem:** Trajectory-outcome prediction data arrive in noisy "
        "feature groups where only a few drive the whole correlated response "
        "curve.\n"
        "- **Method:** TRACE pairs a teacher encoder for the trajectory with a "
        "group-sparse student and a shared decoder, using a covariance-weighted "
        "loss and a cross-fitted AIPW target for missing data.\n"
        "- **Results:** Proves finite-sample and double-robustness guarantees, "
        "and on simulations, a Long COVID cohort and a sunspot benchmark favors "
        "group-structured trajectory selection.\n"
        "- **Why it matters:** First group-selection method against correlated "
        "trajectories that is both provable and missingness-aware.",
        "2026-12-16T18:00:00+00:00",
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

    for index, (
        arxiv_id,
        title,
        authors,
        categories,
        abstract,
        summary_text,
        published_iso,
    ) in enumerate(DEMO_PAPERS):
        paper = Paper(
            arxiv_id=arxiv_id,
            title=title,
            authors=[{"name": name} for name in authors],
            abstract=abstract,
            pdf_url=f"https://arxiv.org/pdf/{arxiv_id}",
            published_date=datetime.datetime.fromisoformat(published_iso),
            categories=categories,
            fetched_at=now - datetime.timedelta(hours=2, minutes=index),
        )
        session.add(paper)
        await session.flush()
        session.add(
            Summary(
                paper_id=paper.id,
                content=summary_text,
                provider="demo",
                model="pre-generated",
            )
        )

        prompt_tokens = 900 + (index * 37) % 400
        completion_tokens = 110 + (index * 23) % 90
        session.add(
            LlmRequestLog(
                provider="demo",
                model="pre-generated",
                endpoint="/chat/completions",
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
                estimated_cost_usd=estimate_cost_usd(prompt_tokens, completion_tokens),
                # spread over the past 6 days so the 7-day usage chart has shape
                created_at=now - datetime.timedelta(hours=3 + index * 8),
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
