# Layout generation, template replication and controlled variability: literature and prior art

Workstream F, 22 December 2026. Every reference below was opened during this review (arXiv API record, arXiv HTML, Crossref record or the official page). Summaries are in my own words and rest mostly on abstracts. Where I read further into a paper (PPTAgent, AutoPresent, SlidesGen-Bench), I say so. Nothing here has been run on our corpus yet.

Context: [page anatomy](../2026-12-22-page-anatomy.md) found that the visible gap to real bank pages is composition and density (implied-output strips, grouped headers, sensitivity grids, method colour-coding, badges). It also found that 14 of 35 Claude pages had a rendering defect (overflow, colliding labels), and that GPT used one template whatever the content. The [memory review](README.md) argues for "whole patterns, not atoms" and for exemplars plus distilled rules. This review asks what the layout literature offers on those four points.

## 1. Overview

**Five lessons from the literature.**

1. **Learned layout generators do not fit our problem as they stand, but their metrics do.** LayoutGAN, LayoutTransformer, LayoutDM and their relatives learn to place boxes from tens of thousands of examples (RICO, PubLayNet, posters). We have tens of pages per bank, and finance pages are dense tables and charts, not posters. What carries over is the evaluation toolkit (alignment, overlap, Max-IoU, layout FID), plus the idea of treating hard constraints as a separate step. Kikuchi et al. optimise in a model's latent space so that alignment and non-overlap hold. Inoue et al.'s LayoutDM uses masking and logit adjustment.
2. **For small data and strict rules, constraint and energy methods are the better fit.** Adaptive grid layout (Jacobs et al. 2003) encodes a style as a set of grid templates that adapt to content and page size. Cassowary solves linear layout constraints, mixing required and preferred ones, incrementally. O'Donovan et al. (2014) learn the weights of an energy function of design principles from a *small number* of examples, by inverse optimisation. That is close to "learn a house style from 20 decks".
3. **LLMs now plan layouts well when given a structured, code-like format and retrieved exemplars.** LayoutGPT uses CSS-like style sheets, LayoutNUWA casts layout as code, and PosterLlama uses HTML. LayoutPrompter shows that exemplars selected dynamically, plus a ranking step, match trained models without any training. This supports workstream C writing a JSON spec, with nearest exemplars from the firm pack placed in the prompt.
4. **The strongest slide systems edit a reference rather than generate from scratch.** PPTAgent clusters a reference deck's slides by layout, extracts a per-cluster schema, then edits a chosen reference slide through a small action API. SlideTailor and SlideGen reuse a user's template or slide master. SlideCoder reconstructs editable slides from a reference image. Template-free systems (DeepSlides) aim at "aesthetic" slides, not brand fidelity.
5. **Slide evaluation is split between VLM judges and computational metrics, and both are weakly validated.** PPTEval (a GPT-4o judge) agrees with humans at Pearson 0.90 on its Design dimension, but only 0.55 on Coherence. SlidesGen-Bench's computational aesthetics (colour harmony, colourfulness, contrast, subband-entropy rhythm) reach Spearman 0.71 with human preference, against 0.85 between humans. Its authors call these "human-aligned proxies within the tested style distribution". PresentBench replaces holistic scores with about 54 binary checklist items per instance. No benchmark measures *fidelity to a specific firm's style*. That is our gap, and workstream E's opportunity.

**On variability.** The diversity literature (diverse beam search, DPPs, MMR, MAP-Elites) gives a clean recipe. First generate many candidates that satisfy the hard constraints. Then select a set that is both high quality and spread out on chosen *descriptor* axes. MAP-Elites makes the axes explicit: keep the best candidate per cell of a user-defined grid of variation, for example chart position × panel count × strip placement. That fits "real visual variability that stays on brand", because the axes are drawn from the variation the firm's own decks show.

**On finance exhibits.** Cleveland and McGill rank perceptual tasks by accuracy: position on a common scale is the most accurate, angle and area are worse. Few's *Show Me the Numbers* is the practitioner's guide to tables and graphs. IBCS is a codified notation for business reports, now aligned with ISO 24896. It fixes scenario encodings (actual solid dark, previous year light grey, plan outlined, forecast hatched), which makes it directly checkable by machine.

## 2. Methods table

| Method | What it does | Evidence | Open code? | Relevance (A/B/C/E) |
|---|---|---|---|---|
| Cassowary (Badros, Borning, Stuckey 2001) | Incremental dual-simplex solver for linear equalities and inequalities, with required and preferred constraint strengths | Long-used UI layout solver; the basis of Apple Auto Layout per secondary sources (not verified here) | Yes (UW site; many ports, e.g. kiwisolver) | **B**: express the house grid, gutters and "strip aligned to chart axis" as constraints, and solve per variant |
| Adaptive grid-based layout (Jacobs et al. 2003) | A style is a set of grid templates. The engine picks and fills a template to fit content and page size | SIGGRAPH paper and a Microsoft patent; no quantitative user study found | No | **A, B**: our extracted "page compositions" should be grid templates with slots, not fixed boxes |
| Energy-based layout with learned weights (O'Donovan et al. 2014) | Energy of design principles (alignment, importance, hierarchy). Weights are learned from a few examples by nonlinear inverse optimisation | MTurk study: layouts as good as or better than novice designers' | "Coming soon" on the project page; not released | **A, B, E**: learn per-firm weights from that firm's pages; reuse the energy as a fidelity score |
| LayoutGAN (Li et al. 2019) | GAN with a differentiable wireframe renderer, so the discriminator judges the rendered layout | Qualitative; MNIST, documents, clipart | Not in abstract | E (background): judge layouts as rendered images, not coordinates |
| LayoutTransformer (Gupta et al. 2020) | Autoregressive self-attention over element tokens; generation and completion | Competitive on several domains (no numbers in abstract) | Promised on the project page | B (weak): completion of a partly fixed layout |
| Constrained layout via latent optimisation, LayoutGAN++ (Kikuchi et al. 2021) | Optimises in a pretrained generator's latent space to satisfy alignment, non-overlap and user relations | Realistic constrained and unconstrained results | Yes (`ktrk115/const_layout`, AGPL-3.0): FID, Max-IoU, Alignment, Overlap | **E**: the de facto alignment and overlap metric code; B: constraints as a post-step |
| LayoutDM, discrete diffusion (Inoue et al. 2023) | One discrete diffusion model for many conditional tasks; constraints by masking or logit adjustment | Beats task-specific baselines (paper tables) | Project page linked | B (weak, needs data): constraint injection at sampling time |
| LayoutDM, transformer diffusion (Chai et al. 2023) | Continuous diffusion with a transformer denoiser | Better quality and diversity than GAN and VAE baselines (per abstract) | Not stated | Background only |
| LayoutGPT (Feng et al. 2023) | LLM plans layouts from CSS-like in-context demonstrations | +20–40% over text-to-image systems on its tasks | Not stated in abstract | **C**: code-like layout serialisation helps LLMs |
| LayoutNUWA (Tang et al. 2023) | Layout as code generation, with Code Instruct Tuning | Over 50% better on several datasets (per abstract) | Yes (GitHub) | C: HTML or code serialisation |
| LayoutPrompter (Lin et al. 2023) | Training-free in-context learning: serialisation, dynamic exemplar selection, ranking of outputs | Matches or beats trained models on 4 datasets | Yes (GitHub) | **C, B**: retrieve the nearest firm exemplars, generate several, rank. A ready blueprint |
| PosterLayout (Hsu et al. 2023), PosterLlama (Seol et al. 2024) | Content-aware layout: avoid salient regions of a background; HTML for an LLM | New dataset of 9,974 pairs; PosterLlama SOTA claims | PosterLayout: yes | B (weak): "content-aware" here means image saliency, which is not our case |
| DOC2PPT (Fu et al. 2021) | Hierarchical document-to-slides: summarise, pick figures, predict layout | About 6K paper/deck pairs released | Dataset only | C (background): sectioning and figure selection |
| PPTAgent and PPTEval (Zheng et al. 2025) | Clusters reference slides by layout (ViT embeddings, threshold 0.65), extracts a schema per cluster, then edits a chosen reference through 5 edit actions with self-correction. PPTEval: GPT-4o rates Content, Design and Coherence, 1–5 | Avg 3.67 vs 3.00 for the best baseline; success rate 95–98%. Judge–human Pearson 0.71 overall, 0.90 Design, 0.55 Coherence; human Fleiss κ 0.59 | Yes (GitHub) | **A**: layout clustering plus schema is our template extractor's skeleton. **B**: edit, not generate. **E**: PPTEval as a baseline judge |
| AutoPresent and SlidesBench (Ge et al. 2025) | 8B model writing slide code via a SlidesLib API. Benchmark from 310 decks with reference-based metrics (element match, CIEDE2000 colour, position, text similarity) and a GPT-4o reference-free judge (text, image, layout, colour; ICC 0.74–0.85 with humans) | Program generation beats image generation; best model 58.0 vs a human reference row of 65.7 (labelling ambiguous) | Not in abstract | **E**: reference-based colour and position metrics transfer to "match the firm's real page". **C**: a high-level API beats raw python-pptx |
| SlideCoder and Slide2Code (Tang et al. 2025) | Reference image to editable slide: colour-gradient segmentation, layout-aware prompt with positions, hierarchical RAG over API docs; 7B SlideMaster | Up to +40.5 points over baselines; a later paper (GroundedPPT) scores it lower on layout mIoU | Yes (`vinsontang1/SlideCoder`) | **A**: image to structure, when only PDFs exist |
| GroundedPPT (Zhou et al. 2026) | Slide image to editable PPTX with relation-aware reconstruction, then render-guided local repair | LPIPS 0.145; 2.59% excess image coverage, on 300 slides | Not listed | **A**: render, compare, repair locally. **E**: LPIPS and image-substitution rate |
| SlideTailor (Zeng et al. 2025) | Personalises slides from an example paper/slide pair plus a template; a VLM extracts element roles, grids, palette and fonts | Benchmark with interpretable metrics | Not checked | **A**: closest academic analogue to our "learn the style from examples" |
| SlideGen (Liang et al. 2025) | Multi-agent paper-to-PPTX from a layout library built on slide masters; proposes geometry-aware density (GAD) for clutter, sparsity and fragmentation | Better layout balance on 200 papers; GAD said to agree with humans | Not listed | **E**: GAD is a candidate whitespace and density term (the GPT whitespace failure) |
| Textual-to-visual self-verification (Xu et al. 2025) | LLM reviewer and refiner check a textual layout in rendered form | Beats baselines on alignment and readability (no numbers in abstract) | Not listed | **B, E**: render, critique, refine loop |
| DeepSlides (Cui et al. 2026) | Separates design from code; template-free; multi-agent RL | Human preference wins (per abstract) | Yes (GitHub) | Counterpoint: optimises generic beauty, not brand |
| SlidesWeaver (Zhou et al. 2026) | Hybrid code and image generation that keeps text and geometry native | 1,728 generations, 24 configurations | Not listed | Background |
| SlidesGen-Bench (Yang et al. 2026) | Computational metrics: Content (QuizBank), Aesthetics (harmony, colourfulness, WCAG contrast, subband-entropy rhythm), Editability levels L0–L5 | Aesthetics Spearman 0.71 vs LLM judge 0.57, PPTEval 0.53, humans 0.85 (I read the HTML) | Yes (GitHub) | **E**: the editability ladder fits our native-PPTX claim; aesthetics terms are generic, not style-specific |
| PresentBench (Chen et al. 2026) | 238 instances, about 54 binary checklist items each, written by hand | Better human alignment than holistic judges | Not listed | **E**: per-firm binary checklists derived from the pack |
| VLM-SlideEval (Kang et al. 2025) | Tests VLMs on slide element extraction and perturbation sensitivity | VLMs weak at pixel-accurate extraction | Dataset (Zenodo10K) | **A, E caution**: do not trust a VLM for exact geometry; parse the XML |
| DECKBench (Jang et al. 2026) | Paper-to-slides generation and multi-turn editing benchmark | Fidelity, coherence, layout quality, instruction following | Yes (GitHub) | E (editing turns resemble partner corrections) |
| Ngo, Teo and Byrne (2003) | 14 formula-based aesthetic measures (balance, equilibrium, symmetry, sequence, density...) on element boxes | Theoretical, with later validation studies (not reviewed) | Formulas in the paper | **E**: cheap, box-level, explainable terms; calibrate per firm, not as absolutes |
| Visual clutter (Rosenholtz et al. 2007) | Feature congestion, subband entropy and edge density as clutter measures | Correlate with visual-search performance; a 2025 study finds weak correlation with perceived chart complexity | MATLAB (MIT DSpace) | E (weak): density proxy only; do not use as "quality" |
| UICrit; LLM UI critique (Duan et al. 2024, 2024; Duan et al. 2024/25) | GPT-4 heuristic evaluation of UI mockups; 3,059 expert critiques; iterative visual prompting with grounded boxes | Few-shot visual prompting +55%, but LLM comments still below designers (0.48 vs 0.75) | Dataset | **E**: a critic grounded in a written guideline set plus examples beats a bare judge; still below experts |
| Diverse beam search (Vijayakumar et al. 2016) | Splits the beam into groups with a dissimilarity penalty | Better diversity and top-1 on captioning and MT | Not in abstract | B: if the LLM generates specs, sample in diverse groups |
| DPPs (Kulesza and Taskar 2012) | Probabilistic model of diverse subsets; quality × similarity kernel | Tutorial; many applications | Many implementations | **B**: pick k candidates balancing score and dissimilarity |
| MMR (Carbonell and Goldstein 1998) | Greedy rerank: λ·relevance − (1−λ)·max-similarity to already chosen | Classic, simple | Trivial to write | **B**: the simplest selector; one parameter |
| MAP-Elites (Mouret and Clune 2015) | Keeps the best solution per cell of a grid over user-chosen descriptor dimensions | Diverse high performers on robots | Many implementations | **B**: variability axes made explicit and auditable |
| Design Tokens Format Module 2025.10 (W3C Community Group) | JSON format for named design decisions (colour, dimension, typography...) with aliases and groups | First stable version, Oct 2025; not a W3C Standard | Spec and tooling | **A**: serialise extracted house style as tokens; diffable, versionable |
| Cleveland and McGill (1984) | Ranks elementary perceptual tasks by accuracy | Controlled experiments | n/a | **E, C**: penalise pie and area encodings where bars or position would do |
| Few, *Show Me the Numbers* (2nd ed. 2012) | Practitioner rules for table and graph design | Book; expert guidance, not experiments | n/a | C, E: table design rules (alignment of numbers, minimal gridlines) |
| IBCS 1.2 / 2.0 and ISO 24896 | Codified business-report notation: scenario fills (AC solid dark, PY light grey, PL outlined, FC hatched), the SUCCESS rule areas; v2 split into Notation and Composition | Industry standard, free under CC; v2 aligned with ISO 24896 (published June 2026 per the IBCS site) | Spec (free) | **E, C**: machine-checkable semantics for any chart with scenarios |

## 3. Recommendations per workstream

### A. Template extraction (from pptx or page images)

1. **Extract compositions by clustering, then a schema per cluster (as PPTAgent does).** Mask text and images, embed the rendered page, cluster, then describe each cluster as a grid template with named slots (title, subtitle, chart panel, implied-output strip, notes column, source line), not fixed boxes (Jacobs et al.). Store the slot geometry as *ranges* observed across the cluster, not one mean.
   *Falsified if* held-out pages from the same bank are not assigned to a cluster whose template reproduces their slot boxes (say, median IoU < 0.7 against the parsed boxes), or if clusters merge visibly different compositions on inspection.
2. **Parse geometry from the pptx XML when it exists. Use a VLM only for roles and when there is only an image.** VLM-SlideEval shows VLMs are weak at pixel-accurate extraction. For image-only sources, follow SlideCoder or GroundedPPT: segment, reconstruct, render, compare, repair locally.
   *Falsified if* VLM-only extraction matches XML-parsed boxes as well as the parser does on pages where we have both.
3. **Serialise the style as design tokens (DTCG 2025.10) plus composition templates.** Tokens cover colour roles, type scale, rules, spacing and method-family hues. Templates cover page compositions. This separates "atoms" from "whole patterns", in line with the memory review.
   *Falsified if* swapping one firm's token file onto another's templates does not move a blind rater's bank identification toward the token donor.

### B. Composition engine (several distinct on-brand layouts for the same content)

1. **Generate, then select. Constraints are hard; diversity is chosen.** Express the house grid, margins, alignment to the chart axis and the no-overlap and no-overflow rules as required constraints (a Cassowary-style solver, or simple grid arithmetic). Enumerate composition variants from the firm's own template inventory: strip left or right or under, chart+table vs table-led, notes column on or off. Discard any variant that violates a hard constraint *before* scoring. This directly targets the 14/35 overflow and collision defects.
   *Falsified if* constraint-checked variants still show visible overflow or collisions at render (measured by text-box bounds vs rendered glyph extents).
2. **Select k variants with MMR or MAP-Elites over explicit descriptor axes.** Axes come from variation actually observed in the firm's decks, for example layout family, panel count, strip position and density band. Quality = the E score. MMR with λ around 0.7 is the minimum version. MAP-Elites makes "which variety is allowed" auditable. Variety outside what the firm has ever done is not on-brand, so the descriptor ranges are bounded by the pack.
   *Falsified if* raters do not judge the k variants as more different from each other than k samples of the current generator, or if fidelity (E) drops by more than a preset margin compared with the single best variant.
3. **Learn per-firm weights, not global beauty.** Following O'Donovan et al., fit the weights of a small energy (alignment, whitespace, density, balance, slot-use) by inverse optimisation, so that the firm's real pages score better than perturbed versions of themselves.
   *Falsified if* the learned weights do not rank real pages above their perturbations on held-out pages better than equal weights do.

### C. LLM writing the slide spec

1. **Retrieve the nearest firm exemplars and give them as structured JSON specs, not images, with a closed vocabulary of components (as LayoutPrompter and LayoutGPT do).** AutoPresent's finding that a high-level API beats raw code supports keeping the spec abstract. The engine (B), not the LLM, decides coordinates.
   *Falsified if* specs written with retrieved exemplars do not improve component choice (implied strip, sensitivity grid, grouped headers) compared with zero-shot, on set R.
2. **Make the spec carry content structure that drives composition:** scenario types (IBCS AC, PY, PL, FC), reference values (offer price), method families, and grids. The anatomy gap is mostly missing working numbers, which no layout method can invent.
   *Falsified if* richer specs do not raise number density toward real pages once the generator is given the projections inputs.

### E. Design-fidelity score

1. **Score against the firm, not against generic aesthetics.** Combine three things.
   - Reference-based geometry and colour against the nearest real template, using SlidesBench's position and CIEDE2000 terms and Max-IoU from `const_layout`.
   - Hard-defect checks: overlap, overflow, out-of-bounds, alignment error (Kikuchi metrics; SlideGen's GAD for whitespace).
   - A per-firm binary checklist derived from the pack (as PresentBench does), for example "method rows colour-coded", "source line present", "subtitle in units".

   Keep a VLM judge (PPTEval-style) only as a secondary signal, grounded with written guidelines and examples (UICrit).
   *Falsified if* the score does not rank real bank pages above our generated pages, and above real pages from other banks, on set R (a bank-identity AUC near 0.5).
2. **Validate against the blind human ratings (Addendum H) before using it to choose variants.** Published proxies reach Spearman 0.53–0.71 against humans in-distribution, and humans reach about 0.85. Report our score's correlation with the same ceiling.
   *Falsified if* Spearman with the blind ratings is below the PPTEval-style judge's, in which case the computational score adds nothing.
3. **Add IBCS and Cleveland-McGill checks for charts with scenarios or encodings.** They are cheap, deterministic and explainable.
   *Falsified if* bankers rate pages flagged by these rules no worse than unflagged pages; finance houses may deliberately deviate from IBCS.

## 4. Testable hypotheses

- **H-L1 (constraints remove defects without costing fidelity).** Running the composition engine's hard-constraint check (no overflow, no overlap, grid-aligned) before rendering cuts visibly defective pages from 14/35 to at most 2/35 on the Claude set-R tasks. The fidelity score (E) of the passing pages does not fall by more than 0.05.
  *Metric:* defect count by codebook item, plus E score.
  *Refuted if* defects stay above 2/35 or E falls more.
- **H-L2 (diversity within the firm's envelope stays on brand).** For each set-R task, generate 20 constraint-valid variants and select 3 by MMR over the firm's observed descriptor axes. Blind raters identify the intended bank on all 3 at the same rate as on the single top-scoring variant (within 5 points), and judge the 3 as more varied than 3 unconstrained samples.
  *Refuted if* bank identification drops by more than 5 points, or the selected variants are not judged more varied.
- **H-L3 (firm-relative score beats generic judges).** A score that combines reference geometry and colour, defect checks and a per-firm checklist correlates with the Addendum H blind ratings better than a PPTEval-style GPT judge and than SlidesGen-Bench's generic aesthetics, by at least 0.1 Spearman.
  *Refuted if* it does not beat both.

## 5. References (all opened during this review)

- Badros, G. J., Borning, A., Stuckey, P. J. (2001). The Cassowary linear arithmetic constraint solving algorithm. *ACM TOCHI* 8(4):267–306. doi:10.1145/504704.504705 (Crossref record checked). Project: https://constraints.cs.washington.edu/cassowary/
- Jacobs, C., Li, W., Schrier, E., Bargeron, D., Salesin, D. (2003). Adaptive grid-based document layout. *ACM TOG* 22(3):838–847 (SIGGRAPH 2003). https://research.adobe.com/publication/adaptive-grid-based-document-layout
- O'Donovan, P., Agarwala, A., Hertzmann, A. (2014). Learning layouts for single-page graphic designs. *IEEE TVCG* 20(8):1200–1213. doi:10.1109/TVCG.2014.48. https://www.dgp.toronto.edu/~donovan/layout/
- Li, J. et al. (2019). LayoutGAN: Generating graphic layouts with wireframe discriminators. arXiv:1901.06767
- Li, J. et al. (2020). Attribute-conditioned Layout GAN for automatic graphic design. arXiv:2009.05284
- Gupta, K. et al. (2020). LayoutTransformer: Layout generation and completion with self-attention. arXiv:2006.14615
- Kikuchi, K. et al. (2021). Constrained graphic layout generation via latent optimization. arXiv:2108.00871. Code: https://github.com/ktrk115/const_layout
- Inoue, N. et al. (2023). LayoutDM: Discrete diffusion model for controllable layout generation. arXiv:2303.08137
- Chai, S. et al. (2023). LayoutDM: Transformer-based diffusion model for layout generation. arXiv:2305.02567
- Feng, W. et al. (2023). LayoutGPT: Compositional visual planning and generation with LLMs. arXiv:2305.15393
- Tang, Z. et al. (2023). LayoutNUWA: Revealing the hidden layout expertise of LLMs. arXiv:2309.09506
- Lin, J. et al. (2023). LayoutPrompter: Awaken the design ability of LLMs. arXiv:2311.06495
- Hsu, H. et al. (2023). PosterLayout. arXiv:2303.15937
- Seol, J. et al. (2024). PosterLlama. arXiv:2404.00995
- Pfitzmann, B. et al. (2022). DocLayNet. arXiv:2206.01062
- Fu, T.-J. et al. (2021). DOC2PPT. arXiv:2101.11796
- Zheng, H. et al. (2025). PPTAgent: Generating and evaluating presentations beyond text-to-slides. arXiv:2501.03936
- Ge, J. et al. (2025). AutoPresent: Designing structured visuals from scratch. arXiv:2501.00912
- Tang, W. et al. (2025). SlideCoder. arXiv:2506.07964 (EMNLP 2025). Code: https://github.com/vinsontang1/SlideCoder
- Xu, Y. et al. (2025). Textual-to-visual iterative self-verification for slide generation. arXiv:2502.15412
- Kang, H. et al. (2025). VLM-SlideEval. arXiv:2510.22045
- Liang, X. et al. (2025). SlideGen: Collaborative multimodal agents for scientific slide generation. arXiv:2512.04529
- Zeng, W. et al. (2025). SlideTailor. arXiv:2512.20292
- Yang, Y. et al. (2026). SlidesGen-Bench. arXiv:2601.09487. Code: https://github.com/YunqiaoYang/SlidesGen-Bench
- Jang, D. et al. (2026). DECKBench. arXiv:2602.13318
- Chen, X.-S. et al. (2026). PresentBench. arXiv:2603.07244
- Ozden, T. C. et al. (2026). ArcDeck. arXiv:2604.11969
- Cui, Z. et al. (2026). Design first, code later (DeepSlides). arXiv:2605.26451
- Zhou, W. et al. (2026). Beyond code and pixels (SlidesWeaver). arXiv:2611.28010
- Zhou, K. et al. (2026). GroundedPPT. arXiv:2612.06764
- Ngo, D. C. L., Teo, L. S., Byrne, J. G. (2003). Modelling interface aesthetics. *Information Sciences* 152:25–46. doi:10.1016/S0020-0255(02)00404-8 (Crossref record checked)
- Rosenholtz, R., Li, Y., Nakano, L. (2007). Measuring visual clutter. *Journal of Vision* 7(2):17. doi:10.1167/7.2.17 (seen via PubMed 18217832 and MIT pages)
- Duan, P. et al. (2024). Generating automatic feedback on UI mockups with LLMs. CHI 2024. arXiv:2403.13139
- Duan, P. et al. (2024). UICrit. arXiv:2407.08850
- Duan, P. et al. (2024/2025). Visual prompting with iterative refinement for design critique generation. arXiv:2412.16829
- Vijayakumar, A. K. et al. (2016). Diverse beam search. arXiv:1610.02424
- Kulesza, A., Taskar, B. (2012). Determinantal point processes for machine learning. arXiv:1207.6083
- Carbonell, J., Goldstein, J. (1998). The use of MMR, diversity-based reranking. SIGIR '98:335–336. doi:10.1145/290941.291025
- Mouret, J.-B., Clune, J. (2015). Illuminating search spaces by mapping elites. arXiv:1504.04909
- Design Tokens Community Group (2025). Design Tokens Format Module 2025.10. https://www.designtokens.org/tr/2025.10/
- Cleveland, W. S., McGill, R. (1984). Graphical perception. *JASA* 79(387):531–554. doi:10.2307/2288400 (Crossref record checked)
- Few, S. (2012). *Show Me the Numbers*, 2nd ed. Analytics Press. https://analyticspress.com/smtn.php
- IBCS Association. IBCS Standards 1.2 and 2.0. https://www.ibcs.com/standards/ ; scenario notation in IBCS v1.1 excerpt: https://www.ibcs.com/wp-content/uploads/2021/02/IBCSv1-1_p125-131.pdf (seen via search snippet only)

Not verified: the claim that Apple Auto Layout uses Cassowary; the content of Ngo's 14 measures beyond balance; IBCS v2 rule changes; ISO 24896's publication date (only the IBCS site states it).
