# MarketPulse from Zero: A Complete Learning Guide to the Research, the Machine Learning and the Mathematics

**For:** readers with no background in machine learning, statistics or research.
**Covers:** the MarketPulse study as recorded on branch `finish-research` (final report dated 2026-12-25).
**Companion documents:** [FINAL_REPORT.md](FINAL_REPORT.md) (the study's write-up), the gate decisions `docs/PHASE_*_GATE_DECISION.md`, the specifications `docs/PHASE_*_SPECIFICATION.md`, the pre-registrations in `experiments/preregistrations/`, and the [decision log](decisions/DECISION_LOG.md).

---

## How to use this guide

This guide is a textbook built around one real research project. It assumes you have never studied machine learning, never trained a model and never read a research paper. By the end you should be able to:

1. explain what machine learning is and how a model learns;
2. follow every equation MarketPulse uses, and compute small examples by hand;
3. understand each model in the study, from "tomorrow equals today" to gradient-boosted trees;
4. read the MarketPulse research report, and research papers generally, without getting lost;
5. state the study's question, method, results and limits in your own words;
6. judge which conclusions the evidence supports and which it does not;
7. rerun the study, and design a sound follow-up experiment.

**Reading paths.**

| You are… | Read |
|---|---|
| A complete beginner | Everything, in order. Do the Level 1 and 2 exercises (Chapter 28) after Part II. |
| Comfortable with school algebra and some statistics | Skim Chapter 5 and use it as a reference. Start properly at Chapter 6. |
| Already know basic ML | Read Chapter 4 (leakage and distribution shift), then go straight to Part IV. |
| Want only the results | Chapters 12 and 19, then Chapter 21 for the caveats. |

> **A note on effort.** This is long on purpose. Each idea is explained from the ground up, so you will rarely need another source to follow the argument. When you do want more depth, Chapter 27 lists where to find it.

### What "the paper" means in this guide

MarketPulse did not produce a journal or conference paper. Its research write-up is [docs/FINAL_REPORT.md](FINAL_REPORT.md), backed by more detailed documents:

| Document | Role in a normal paper |
|---|---|
| `docs/FINAL_REPORT.md` | The paper itself: question, data, method, results, limitations |
| `docs/PHASE_4_GATE_DECISION.md`, `PHASE_4_V2_GATE_NOTE.md` | "Baselines" section and its appendix |
| `docs/PHASE_5_GATE_DECISION.md`, `PHASE_6_…`, `PHASE_7_…` | Results sections, with full tables |
| `docs/PHASE_5_SPECIFICATION.md`, `PHASE_6_…`, `PHASE_7_…` | Methods section |
| `experiments/preregistrations/phase{5,6,7}_v1.md` | Pre-registered analysis plan (rare in ML papers; common in medicine) |
| `docs/planning/05_RESEARCH_IMPLEMENTATION_PLAN.md` | Research design: hypotheses, metrics, tests |
| `docs/decisions/DECISION_LOG.md` | A lab notebook of every design decision |
| `reports/phase*/` CSV and JSON files | Supplementary data: every reported number lives here |

The guide treats this collection as "the paper". Because no academic paper was written, the guidance on journals, conferences, peer review and submission is kept short (parts of Chapters 1 and 25). The paper-reading chapters (9–11) are kept, but they teach the skill using the MarketPulse documents. Reading this project's report and reading a published paper take the same skill.

### Labels used throughout

Research writing has to keep apart what was already known, what this project chose, what it measured, and what the guide's author thinks. These labels mark the difference:

| Label | Meaning |
|---|---|
| **[ESTABLISHED]** | Standard knowledge that existed before MarketPulse. It is not a contribution of this project. |
| **[PROJECT DESIGN]** | A choice MarketPulse made. The decision-log entry (D-nnn) or specification is cited. |
| **[PROJECT RESULT]** | A number or finding measured by MarketPulse. The committed output file is cited. |
| **[ILLUSTRATIVE]** | A made-up example invented for teaching. These numbers do **not** come from the project. |
| **[GUIDE INTERPRETATION]** | The guide author's own reading, analogy or criticism. It is not stated in the project documents. |

The project documents use their own evidence tags, which you will meet when reading them: **REQ** (a requirement from the PRD, the product requirements document), **VERIFIED**, **ACCEPTED**, **PROPOSED**, **PROVISIONAL** and **UNRESOLVED**. Chapter 9 explains them.

### Notation used throughout

Symbols are introduced again where they are first needed; this table is a reference.

| Symbol | Meaning |
|---|---|
| $i$ | An **issue**: one company's share class (e.g. one stock ticker over its life) |
| $t$ | The **origin session**: the trading day on whose evening the forecast is made |
| $t+1$ | The **target session**: the next regular trading day, the one being forecast |
| $O_{i,t}, H_{i,t}, L_{i,t}, C_{i,t}$ | Open, high, low and close price of issue $i$ in session $t$ |
| $R_{i,t}$ | Intraday range, $\ln(H_{i,t}/L_{i,t})$ |
| $G_{i,t}$ | Absolute overnight gap, $\lvert \ln(O_{i,t}/C_{i,t-1}) \rvert$ |
| $Q^R_{i,t}, Q^G_{i,t}$ | The issue's event thresholds at origin $t$ (trailing-252 90th percentiles) |
| $Y^R_{i,t+1}, Y^G_{i,t+1}$ | Event labels: 1 if the target exceeds the threshold, otherwise 0 |
| $\hat{y}$ ("y-hat") | Any forecast. A hat always means "estimated" or "predicted". |
| $\hat{p}$ | A predicted probability |
| $L$ | A loss: a number measuring how wrong a forecast was (lower is better) |
| $d_t$ | Loss differential on date $t$: reference loss minus model loss, averaged over issues |
| $n$ | A count (rows, dates or observations, depending on context) |
| $\tau$ ("tau") | A quantile level, e.g. $\tau = 0.9$ for the 90th percentile |
| $\alpha$ ("alpha") | A significance level (0.05), a miscoverage rate (0.10), or an EWMA smoothing weight. The meaning is always stated where it is used. |
| $\delta$ ("delta") | The equivalence margin: 2% relative (D-017) |

---

## Table of contents

**Part I: Foundations**

- [Chapter 1: What is scientific research?](#chapter-1-what-is-scientific-research)
- [Chapter 2: What is machine learning?](#chapter-2-what-is-machine-learning)
- [Chapter 3: Types of machine learning](#chapter-3-types-of-machine-learning)
- [Chapter 4: Data and datasets](#chapter-4-data-and-datasets)
- [Chapter 5: Essential mathematics](#chapter-5-essential-mathematics)

**Part II: How models work**

- [Chapter 6: How machine learning models learn](#chapter-6-how-machine-learning-models-learn)
- [Chapter 7: Neural networks and deep learning](#chapter-7-neural-networks-and-deep-learning)
- [Chapter 8: Every model used in MarketPulse](#chapter-8-every-model-used-in-marketpulse)

**Part III: How to read research**

- [Chapter 9: Anatomy of a research report](#chapter-9-anatomy-of-a-research-report)
- [Chapter 10: Reading a research report step by step](#chapter-10-reading-a-research-report-step-by-step)
- [Chapter 11: Interpreting figures, tables and equations](#chapter-11-interpreting-figures-tables-and-equations)

**Part IV: The MarketPulse study in depth**

- [Chapter 12: Overview of the study](#chapter-12-overview-of-the-study)
- [Chapter 13: Problem formulation](#chapter-13-problem-formulation)
- [Chapter 14: Related work and existing approaches](#chapter-14-related-work-and-existing-approaches)
- [Chapter 15: The methodology, end to end](#chapter-15-the-methodology-end-to-end)
- [Chapter 16: Mathematical deep dive](#chapter-16-mathematical-deep-dive)
- [Chapter 17: Experimental setup](#chapter-17-experimental-setup)
- [Chapter 18: Evaluation metrics](#chapter-18-evaluation-metrics)
- [Chapter 19: Results and their analysis](#chapter-19-results-and-their-analysis)
- [Chapter 20: Ablation studies](#chapter-20-ablation-studies)
- [Chapter 21: Critical evaluation](#chapter-21-critical-evaluation)
- [Chapter 22: Where the study fits in the research landscape](#chapter-22-where-the-study-fits-in-the-research-landscape)

**Part V: From understanding to doing research**

- [Chapter 23: Reproducing MarketPulse](#chapter-23-reproducing-marketpulse)
- [Chapter 24: Designing research extensions](#chapter-24-designing-research-extensions)
- [Chapter 25: Building your own research workflow](#chapter-25-building-your-own-research-workflow)

**Part VI: Reference and self-assessment**

- [Chapter 26: Glossary](#chapter-26-glossary)
- [Chapter 27: Learning resources](#chapter-27-learning-resources)
- [Chapter 28: Knowledge assessment](#chapter-28-knowledge-assessment)
- [Answers to the knowledge assessment](#answers-to-the-knowledge-assessment)
- [References](#references)

---

# Part I: Foundations

## Chapter 1: What is scientific research?

### 1.1 Research in plain English

**Scientific research** is a disciplined way of finding out whether something is true, so that other people can check your answer. "Disciplined" is the important word. Anyone can have an opinion about whether news moves stock prices. Research means:

- stating the question precisely;
- deciding in advance how it will be answered;
- collecting evidence in a way that does not favour the answer you hope for;
- reporting the result, including when it disappoints you.

*Analogy:* a court case. A suspicion is not a verdict. There are rules about which evidence is admissible, the defence gets to challenge it, and "not proven" is a legitimate outcome. MarketPulse's documents behave much like court records: each phase ends in a "gate decision" that states what the evidence supports.

### 1.2 The research problem

A **research problem** is a gap in what we know, stated precisely enough to work on. "Does news matter for markets?" is too vague: matter for what, measured how, compared with what? MarketPulse narrows it to this (FINAL_REPORT §2):

> Does information from financial news improve forecasts of next-session intraday range and overnight gap risk for large US stocks, **beyond what market data alone already provides**?

Each part of that sentence was argued over and fixed in writing: which news, which forecasts, which stocks, which years, and what "improve" means.

### 1.3 Hypotheses

A **hypothesis** is a specific, testable statement that could turn out false. MarketPulse states five (PRD §9.2; research plan §7):

| ID | Hypothesis (paraphrased) |
|---|---|
| H1 | Adding news improves forecasts of the next session's **intraday range**. |
| H2 | Adding news improves forecasts of the next session's **overnight gap**. |
| H3 | The value of news differs between range and gap. |
| H4 | Probability calibration gets worse when market conditions change (e.g. in high volatility). |
| H5 | Updating the calibration online, as new outcomes arrive, beats a calibration fitted once. |

The PRD adds: "These are testable hypotheses, not promised outcomes." That sentence is the mark of honest research. A hypothesis is a question you are prepared to have answered *no*.

In statistics, a hypothesis is tested against a **null hypothesis**, the "nothing is going on" claim. For H1 the null is "news makes no difference to range forecast error". The test asks whether the data are surprising enough, *if the null were true*, to reject it. Chapter 5 §E explains how.

### 1.4 Contributions

A **research contribution** is what a study adds to knowledge: a new method, a new dataset, a new measurement, or a careful answer to an open question. Contributions can be negative. "We tested X carefully and it did not help, within a margin we declared in advance" is a real contribution, because it saves others from chasing X. MarketPulse's central finding is of exactly that kind (Chapter 12).

### 1.5 Experiments

An **experiment** changes one thing on purpose while holding everything else fixed, then measures the effect. In MarketPulse's news experiment (Phase 6), the "one thing" is whether news features are given to the model. Everything else is held fixed: the same rows, the same learning algorithm, the same settings, the same number of training rounds. This is called a *ceteris paribus* comparison (Latin, "other things being equal"). If anything else differed, a difference in results could not be blamed on the news.

### 1.6 Pre-registration and the test lock

A subtle danger in research is that researchers, without meaning to, keep adjusting an analysis until it gives the answer they hoped for. This is sometimes called "p-hacking" or "the garden of forking paths". Two defences are used:

- **Pre-registration** [ESTABLISHED in medicine and psychology; less common in ML]. Before seeing the final data, you write down the hypothesis, the data, the models, the metrics and the statistical test, and you timestamp the document. MarketPulse committed its pre-registrations to Git before any test result existed. Git records the time and a cryptographic hash, which is a fingerprint that changes if one character changes (Phase 5: commit `d6fcfaa`, SHA-256 `e56b8269…`).
- **A locked test set** [PROJECT DESIGN, D-052]. The final two years of data (2022–2023) were hidden from all modelling code. The code physically blanked out their answers (the "label firewall"). They were unlocked **exactly once**, on 2026-12-25 at 10:56:13 UTC, for all three experimental phases together. The unlock is logged in `reports/phase5/test_access_log.jsonl`. After that, re-running to get a different answer is forbidden. Any later change has to be a new, labelled experiment.

> **Why this matters for you as a reader.** When a result was pre-registered and the test was opened once, you can take it at face value. When a paper does not say how its test data were protected, you cannot know how many attempts came before the one reported.

### 1.7 Reproducibility, replication and limitations

- **Reproducibility:** running the same code on the same data gives the same numbers. MarketPulse records configuration hashes and output hashes for every stage, and checks that re-runs give identical prediction hashes (FINAL_REPORT §9).
- **Replication:** a new study on *new* data reaches the same conclusion. MarketPulse has not been replicated. Its test window is a single period, 2022–2023.
- **Limitations:** the conditions under which a conclusion may not hold. Honest papers list them. MarketPulse lists eight (FINAL_REPORT §8), for example that the news data carry only a date, not a time of day.

### 1.8 Publications, peer review, conferences and journals (brief)

Researchers write **papers** so that others can check, use and build on their work. Most papers go through **peer review**: independent experts read the paper before publication and point out errors or overclaims. In machine learning, the main venues are **conferences** (e.g. NeurIPS, ICML, KDD), where papers are reviewed in a few months, and **journals**, where review is slower and often deeper. **Preprints** on arXiv are public but not yet peer-reviewed.

MarketPulse was not submitted anywhere, so its findings are **not peer-reviewed**. The guide keeps this in view in Chapter 21. Several of its design decisions were made "by delegation" (by the AI assistant on the owner's instruction) and have not been individually reviewed by the owner. The decision log records this, and FINAL_REPORT §8.7 repeats it.

### 1.9 How research builds on research

No study starts from zero. MarketPulse uses methods developed over decades: exponentially weighted averages, the HAR model, gradient boosting, the Diebold–Mariano test, conformal prediction. Its contribution lies in how it **combines and applies** them, and in the answer it gets. Chapter 14 sorts out which ideas came from where.

---

## Chapter 2: What is machine learning?

### 2.1 Artificial intelligence, machine learning and deep learning

These three terms nest inside one another:

```mermaid
flowchart TB
    subgraph AI["Artificial intelligence: machines doing tasks that seem to need intelligence"]
        subgraph ML["Machine learning: systems that learn rules from data instead of being told them"]
            DL["Deep learning: machine learning with many-layered neural networks"]
        end
    end
```

- **Artificial intelligence (AI)** is the broad goal of making computers do things that seem to require intelligence: playing chess, translating, recognising faces, forecasting. It includes hand-written rule systems as well as learning systems.
- **Machine learning (ML)** is the part of AI in which the computer **learns patterns from examples** rather than following rules a person wrote.
- **Deep learning** is the part of ML that uses large **neural networks** (Chapter 7). It dominates images, speech and language. MarketPulse uses **no deep learning**: its models are statistical formulas, linear models and decision-tree ensembles. The one planned deep-learning component, the FinBERT language model, could not run on the workstation (D-050).

### 2.2 Traditional programming versus machine learning

In **traditional programming**, a person writes the rules:

```text
rules + input data  →  program  →  answers
```

For example: "if a stock's range today was more than 3%, warn the user tomorrow."

In **machine learning**, the person supplies examples of inputs *and* correct answers, and an algorithm finds the rules:

```text
input data + correct answers  →  learning algorithm  →  rules (a "model")
model + new input data        →  answers (predictions)
```

*Analogy:* teaching a child to recognise a ripe mango. You could list rules ("yellow-orange, slightly soft, sweet smell"), but it is easier to show twenty mangoes, say "ripe" or "not ripe" for each, and let the child work it out. ML is the second approach.

**Why use ML at all?** The rules may be too complex or too subtle to write by hand. How much should yesterday's range count compared with last month's average? Does high trading volume change that? An ML model can weigh dozens of such signals against each other using millions of past examples.

**Why not always use ML?** It needs lots of data, it can learn wrong patterns, and it can be hard to explain. A simple rule is often just as good. One of MarketPulse's findings is that a four-number linear formula (C4) beat the ML model on range size (Chapter 19).

### 2.3 Core vocabulary

Each term is illustrated with MarketPulse.

| Term | Plain meaning | In MarketPulse |
|---|---|---|
| **Algorithm** | A step-by-step recipe a computer follows | "Average the last 5 days' ranges"; "grow a decision tree"; "run gradient boosting" |
| **Model** | The thing an algorithm produces or uses to make predictions: a formula with its numbers filled in | The LightGBM model `M2_F2` with its 83 trees for range size |
| **Dataset** | A collection of examples | About 695,000 (stock, day) rows per task, 2010–2023 (universe v2) |
| **Sample, observation, row** | One example | "Apple on 2019-06-14": its features and what happened the next day |
| **Input** | What the model receives | The features of a (stock, day) row |
| **Feature** | One measurable input variable | `ewma_5`, the recency-weighted average of the last 5 ranges |
| **Label, target** | The correct answer the model should predict | `y_range_log`, the next session's $\ln(H/L)$ |
| **Output, prediction** | What the model returns | A predicted range of 0.021 (about 2.1%) |
| **Parameters** | Numbers inside the model, learned from data | Regression coefficients; the split points and leaf values of trees |
| **Hyperparameters** | Settings chosen *before* learning, which control how it learns | LightGBM `num_leaves = 53`, `learning_rate = 0.049` |
| **Training** | The process of learning parameters from examples | Fitting on 2010–2018 |
| **Inference** | Using a trained model to predict new cases | Forecasting 2022–2023 with the frozen model |

> **The single most important distinction:** parameters are learned *from the training data*; hyperparameters are chosen *by comparing performance on held-out data*. Neither may ever be chosen using the final test data.

### 2.4 Real-world examples

- **Spam filters:** inputs are an email's words; the label is spam or not spam.
- **Weather forecasting:** inputs are current pressure, temperature and wind; the target is tomorrow's rainfall. Weather forecasters invented two of the tools MarketPulse uses: the **Brier score** (Brier, 1950) and the **reliability diagram**.
- **Credit scoring:** inputs are income and repayment history; the target is the probability of default.
- **MarketPulse:** inputs are a stock's recent price ranges, gaps and volumes; targets are the size of tomorrow's range and gap, and the probability that either is unusually large.

---

## Chapter 3: Types of machine learning

### 3.1 Supervised learning

**What it is.** Learning from examples where the correct answer is known. "Supervised" means a teacher, the label, supervises each example.

**How it works.** The model makes a guess, the guess is compared with the label, and the model's parameters are adjusted to make similar guesses less wrong next time. This repeats over many examples (Chapter 6).

**Data required.** Pairs of (input, correct output), usually many thousands.

**Advantages.** Clear goal; performance is easy to measure; very powerful when labels are plentiful.

**Disadvantages.** Labels can be expensive. The model learns only what the labels capture, and it can learn accidental patterns in the training data.

**Common algorithms.** Linear and logistic regression, decision trees, random forests, gradient-boosted trees (e.g. LightGBM, XGBoost), neural networks.

**Applications.** Spam detection, medical diagnosis, price forecasting, **MarketPulse**. All four MarketPulse tasks are supervised: history provides the true next-session range and gap for every past day.

Supervised learning has two main forms.

#### Regression: predicting a number

**Regression** predicts a continuous quantity. Two MarketPulse tasks are regression:

- **RANGE_CONT:** next session's intraday range, $\ln(H/L)$.
- **GAP_CONT:** next session's absolute overnight gap, $\lvert\ln(O/C_{prev})\rvert$.

"CONT" stands for continuous.

#### Classification: predicting a category

**Classification** predicts a category. A **binary** classifier predicts one of two classes. The most useful classifiers output a **probability** for the class rather than a hard yes/no. Two MarketPulse tasks are probabilistic binary classification:

- **RANGE_EVENT:** probability that tomorrow's range is unusually large for this stock.
- **GAP_EVENT:** the same for the gap.

### 3.2 Unsupervised learning

**What it is.** Finding structure in data *without* labels.

**How it works.** The algorithm looks for groups, directions of variation or unusual points by itself.

**Common algorithms.** k-means clustering, hierarchical clustering, principal component analysis (PCA).

**Advantages.** No labels needed; good for exploration.

**Disadvantages.** There is no "right answer" to measure against, so results are harder to judge.

**Applications.** Customer segmentation; grouping stocks that move together.

**In MarketPulse:** not used for modelling. Something related appears in Phase 7's drift analysis, which compares data distributions over time without labels (§4.10).

#### Clustering

**Clustering** groups similar examples. *Analogy:* sorting a pile of photos into piles of "similar-looking" ones without being told the categories.

#### Anomaly detection

**Anomaly detection** flags examples that look unusual. It is often unsupervised: learn what "normal" looks like, then flag what doesn't fit. MarketPulse's **event** tasks sound similar ("unusually large range") but are **supervised**: the label "unusual" is defined by a fixed rule (above the stock's own 90th percentile), and the model learns to predict it in advance. The CUSUM change detector in Phase 7 (§16.20) is a classic anomaly-style monitor applied to the model's errors over time.

### 3.3 Semi-supervised learning

**What it is.** Learning from a few labelled examples plus many unlabelled ones. Unlabelled data help reveal the data's shape; labels anchor the meaning.

**Common algorithms.** Self-training (pseudo-labelling), label propagation.

**Advantages and disadvantages.** It saves labelling cost, but if the model's own guesses are wrong, it can reinforce its mistakes.

**Applications.** Medical imaging, where expert labels are scarce.

**In MarketPulse:** not used. Labels are free: every past day's outcome is known.

### 3.4 Self-supervised learning

**What it is.** The data supply their own labels. For example, hide a word in a sentence and train a model to predict it. This is how large language models like BERT are **pre-trained** on huge amounts of text.

**Advantages.** It uses vast unlabelled data.

**Disadvantages.** It needs enormous computation, and the learned representation must still be adapted to a real task.

**In MarketPulse:** only indirectly. **FinBERT**, the financial sentiment model the project planned to use for news features (research plan §6, the "N2" step), is a BERT model pre-trained by self-supervision and then fine-tuned on labelled sentiment. It was never run, because Windows Application Control blocked its runtime library (torch) on the workstation (D-050).

### 3.5 Reinforcement learning

**What it is.** An *agent* learns by acting in an environment and receiving rewards or penalties, like training a dog with treats.

**Common algorithms.** Q-learning, policy gradients.

**Advantages.** It can learn sequential decision strategies (games, robotics).

**Disadvantages.** It needs many trials, rewards can be sparse, and it is unstable to train.

**Applications.** Game playing, robotics, some trading research.

**In MarketPulse:** not used. MarketPulse makes **forecasts**, not decisions, and gives no trading advice.

### 3.6 Forecasting

**Forecasting** is supervised learning where the target lies **in the future** relative to the inputs. That one difference creates the strictest rule in the field:

> **No look-ahead.** The inputs for a forecast made at time $t$ may use only information that was actually available at time $t$.

MarketPulse writes this as `available_at_utc ≤ cutoff_utc(t)`: each piece of data carries the moment it became available, and it may be used only if that moment is no later than the forecast's cutoff (8 pm New York time on the origin day). Breaking this rule is called **leakage** (Chapter 4). A forecaster with leakage looks brilliant on historical data and fails in real life.

Forecasting also forbids shuffling data randomly into training and test sets. You must train on the past and test on the future (**chronological splits**, §4.4).

### 3.7 Where MarketPulse sits

| Dimension | MarketPulse |
|---|---|
| Learning type | Supervised |
| Task types | 2 regression tasks (range size, gap size) + 2 probabilistic classification tasks (range event, gap event) |
| Data type | Panel data: many stocks × many days (§4.1) |
| Horizon | One session ahead |
| Modelling unit | One pooled model per task across all stocks (D-018) |
| Model families | Simple statistical baselines, linear models, gradient-boosted trees |
| Not used | Deep learning, unsupervised clustering, reinforcement learning |

---

## Chapter 4: Data and datasets

### 4.1 What a dataset is

A **dataset** is a table of examples. Each **row** is one **observation** (also called a **sample** or **example**). Each **column** is a **variable**. Variables used as inputs are **features**; the variable to be predicted is the **target** or **label**.

MarketPulse data form a **panel**: the same set of units (stocks) observed repeatedly over time (trading days). One row is one (stock, origin day) pair.

[ILLUSTRATIVE] A tiny panel. Prices and values are invented.

| security | origin day $t$ | range today $R_t$ | 5-day mean range | volume z-score | **target: range tomorrow** $R_{t+1}$ | **event tomorrow?** |
|---|---|---:|---:|---:|---:|:---:|
| AAA | Mon | 0.021 | 0.019 | 0.4 | 0.024 | 0 |
| AAA | Tue | 0.024 | 0.020 | 1.1 | 0.041 | 1 |
| AAA | Wed | 0.041 | 0.024 | 2.3 | 0.030 | 0 |
| BBB | Mon | 0.012 | 0.013 | −0.2 | 0.011 | 0 |
| BBB | Tue | 0.011 | 0.012 | −0.5 | 0.014 | 0 |

Notice that Tuesday's *target* for AAA (0.041) reappears as Wednesday's *feature* "range today". The same number is an answer on one row and an input on the next. That is fine, as long as each row uses only values known by its own origin cutoff.

### 4.2 Kinds of variables

- **Numerical** variables are numbers where arithmetic makes sense: range 0.021, volume 1.2 million.
  - *Continuous* variables can take any value in an interval (range, gap).
  - *Discrete* variables are counts (number of news articles).
- **Categorical** variables are labels without arithmetic: ticker symbol, weekday, publisher.
  - *Binary* categorical variables have two values (event yes/no; `origin_split_event`).

MarketPulse's features are almost all numerical. Categorical information enters as binary flags (e.g. `origin_dividend_ex`, "the origin day is an ex-dividend date") or small integers (target weekday, in the news-only configuration B).

> **[PROJECT DESIGN] The stock's identity is never a feature** (D-018). The model must learn from a stock's *behaviour* (its recent ranges, volumes and thresholds), not from its name. A model that memorised "ticker X is volatile" would learn nothing that transfers to new stocks or new periods.

### 4.3 Training, validation and test sets

A model is always good at the data it learned from. The question is how it does on data it has **not** seen. So data are divided:

| Set | Purpose | Analogy |
|---|---|---|
| **Training set** | The model learns its parameters here. | Practice exercises with the answers at the back |
| **Validation set** | You compare models and pick hyperparameters here. | Mock exams |
| **Test set** | Measured **once**, at the end, to estimate real-world performance. | The final exam, sealed until exam day |

If you choose a model by its test score, the test is no longer a fair final exam: you have tuned to it. Its score becomes optimistically biased.

MarketPulse uses **four** partitions, by target session (D-015) [PROJECT DESIGN]. The fourth, **calibration**, is reserved for one job: fitting the probability calibrators and interval adjustments of Phase 7 (Chapter 8 §8.13).

| Partition | Target sessions | Range-task rows | Issues | Used for |
|---|---|---:|---:|---|
| Train | 2010-01-04 to 2018-12-28 | 451,315 | 326 | Fitting models |
| Validation | 2019-01-02 to 2020-06-29 (includes COVID) | 74,374 | 244 | Choosing models and references |
| Calibration | 2020-07-01 to 2021-12-30 | 68,993 | 235 | Fitting calibrators and conformal offsets only |
| **Test** | 2022-01-03 to 2023-12-28 | 99,881 | 242 | Opened once, jointly for Phases 5–7 |

Source: FINAL_REPORT §3, counted from `data/processed/phase5_v2/predictions/RANGE_CONT.parquet`.

```text
2010 ───────────── train ───────────── 2018 │e│ validation │e│ calibration │e│ ──── test ──── 2023
```

`e` is an **embargo**: one trading session left unassigned between partitions (2018-12-31, 2020-06-30, 2021-12-31). Each row's target is the *next* session, so without a gap the last training row's target could be the first validation day. The embargo makes the boundary clean.

### 4.4 Why splits must be chronological

In many ML tutorials, rows are shuffled randomly into train and test. **For forecasting this is wrong.** If a Wednesday is in the test set but the Tuesday and Thursday around it are in training, the model has seen the surrounding days. Markets have memory: volatile days cluster. The model would look better than it could be in reality. MarketPulse splits by date only, and all stocks on the same date fall in the same partition (research plan §3).

### 4.5 Preprocessing

**Preprocessing** turns raw data into model-ready data: cleaning errors, aligning dates, handling gaps, computing features. In MarketPulse this is most of the work. Phases 1–3 are almost entirely data preparation. Examples:

- **Calendar alignment:** sessions come from the official NYSE trading calendar (XNYS), so holidays and unscheduled closures (e.g. Hurricane Sandy, 2012-10-29 to 30) are handled correctly.
- **Validation of each daily bar:** a bar is rejected with a **reason code** if, for example, the high is below the low (`ohlc_inconsistent`), volume is zero (`zero_volume`) or a price is non-positive. Every exclusion is counted, never silently dropped.
- **Never overwrite raw fields:** cleaned values go into new columns, so the raw evidence stays inspectable.

### 4.6 Normalisation and standardisation

Features measured on different scales (volume in millions, range around 0.02) can confuse some algorithms. Two common rescalings:

**Min–max normalisation** maps values to $[0, 1]$:

$$x' = \frac{x - \min(x)}{\max(x) - \min(x)}$$

**Standardisation** (z-scoring) gives mean 0 and standard deviation 1:

$$z = \frac{x - \mu}{\sigma}$$

where $\mu$ ("mu") is the mean and $\sigma$ ("sigma") the standard deviation (§5.E).

[ILLUSTRATIVE] Values $10, 12, 14, 16, 18$. The mean is $\mu = 14$ and the standard deviation is $\sigma \approx 2.828$.

| $x$ | 10 | 12 | 14 | 16 | 18 |
|---|---:|---:|---:|---:|---:|
| min–max $x'$ | 0 | 0.25 | 0.5 | 0.75 | 1 |
| z-score $z$ | −1.414 | −0.707 | 0 | 0.707 | 1.414 |

**The leakage trap.** $\mu$, $\sigma$, min and max must be computed **on the training rows only**, then applied unchanged to validation and test rows. Computing them on all data lets test-period information seep into training. MarketPulse's linear models (E1, M1) standardise with training means and standard deviations (`scaling: training_mean_std` in `configs/baselines/baselines_v1.yaml`).

**Do tree models need scaling?** No. A decision tree asks "is feature > some value?", and such questions are unaffected by stretching the scale. LightGBM therefore receives unscaled features. (Chapter 8 §8.10 explains why.)

**Scale-free features by design.** MarketPulse also builds features that are already relative, which helps one model serve stocks of very different volatility:

- `volume_z_20` is today's log-volume as a z-score against the stock's own previous 20 sessions;
- `r_origin_rel` is today's range divided by the stock's own event threshold.

### 4.7 Missing values

Real data have holes. The common options are:

1. drop the row;
2. **impute**, i.e. fill in a value (mean, median, last value);
3. fill in a value **and** add an indicator column saying "this was missing", so the model can treat missingness as information.

MarketPulse's choices [PROJECT DESIGN]:

- A missing or invalid price bar is **never filled in**. The affected rows get reason codes (e.g. `target_bar_missing`, never forward-filled).
- Rolling features are null until enough valid history exists. A 20-day mean needs 20 valid days.
- The logistic baseline E1 uses option 3: the training median plus an indicator (`missing: training_median_plus_indicator`).
- LightGBM handles nulls natively: at each split it learns which side missing values should go.

### 4.8 Outliers and heavy tails

An **outlier** is a value far from the rest. Stock gaps are a classic **heavy-tailed** variable: most days the gap is tiny, but occasionally it is huge (earnings surprises, a crash). One extreme value can drag an average far from the typical value.

[ILLUSTRATIVE] Gaps of 0.001, 0.002, 0.002, 0.003 and 0.050. The mean is 0.0116. The median is 0.002.

The median ignores the one wild value; the mean does not. This is why the rolling **median** (C2) is the strongest simple gap baseline, and why MarketPulse uses **MAE** (absolute error, which the median minimises) as its primary loss instead of squared error (which the mean minimises and outliers dominate). Chapter 5 §E and Chapter 18 explain the maths.

### 4.9 Feature engineering

**Feature engineering** is designing input variables that make patterns easier for a model to learn. MarketPulse's 62 market features (Phase 3 data dictionary §4) are engineered from daily open, high, low, close and volume:

| Family | Examples | Idea |
|---|---|---|
| Today's values | `intraday_log_range`, `abs_overnight_gap`, `intraday_return` | The most recent observation |
| Rolling statistics | `range_log_mean_20`, `gap_abs_log_median_60`, `range_log_p90_252` | Typical level and spread over 5, 20, 60 or 252 sessions |
| Returns | `close_return_1`, `close_return_20` | Recent price moves |
| Volume | `log_volume`, `volume_z_20`, `volume_ratio_60` | Is trading unusually heavy? |
| Flags | `origin_split_event`, `origin_dividend_ex` | Special days |

Phase 5 adds two recency-weighted averages, `ewma_5` and `ewma_20`, and five event-specific ratios to the threshold. Phase 6 adds 13 news-activity features (§15.7).

### 4.10 Data leakage

**Data leakage** means information that would not be available at prediction time gets into the model. It is the most common way forecasting research goes wrong. It produces results that are too good to be true.

| Type | Example | MarketPulse defence |
|---|---|---|
| **Look-ahead** | A feature for Tuesday's forecast uses Wednesday's price | Every input has `available_at_utc`; usable only if ≤ the cutoff. **Truncation-invariance tests**: features computed on all data must equal features computed with everything after the cutoff deleted. |
| **Target leakage** | A feature that secretly encodes the answer | A schema test forbids any `y_*` column in a design matrix (Phase 5 spec §8). |
| **Fit leakage** | Scaling or thresholds computed using test rows | Every fit asserts its rows come from permitted partitions; tests fail if a validation or test label changes a fitted parameter. |
| **Selection leakage** | Picking models by their test score | Test labels blanked until the single logged unlock (the label firewall) |
| **Timestamp leakage** | News dated "2019-06-14" but published at 23:00, after the 20:00 cutoff, treated as available that evening | Date-only news is treated as available only from the *next* session's cutoff (`date_only_lagged`, D-039) |

[PROJECT RESULT] The real-data leakage audit (`reports/phase3_v2/real_leakage_check.json`) took 12 real stocks and 3 origin dates. For each, it compared the features from the full build with features from two altered datasets:

- one with all data after the origin removed ("truncated");
- one with the future multiplied by 9 and 200 fake articles added ("poisoned").

All 24 comparisons were identical. A deliberately injected one-day look-ahead *was* detected, which shows the check can fail when it should.

### 4.11 Class imbalance

**Class imbalance** means one class is much rarer than the other. MarketPulse events are defined to happen about **10%** of the time: above the 90th percentile. In the v2 training data the range-event prevalence is 10.5% (Phase 7 gate §6).

Why it matters:

- **Accuracy is misleading.** A model that always says "no event" is 89.5% accurate and useless.
- So MarketPulse scores probabilities with the **Brier score** and **log loss**, which reward good probabilities, and ranks with **PR-AUC**, which focuses on the rare class (Chapter 18).
- Prevalence also **changes over time**. In the calm 2020-07 to 2021-12 calibration period, only 4.5% of range rows were events; in 2022–2023 it was 10.6%. A model calibrated in calm times will under-predict in stormy ones (Chapter 19 §19.4).

### 4.12 Distribution shift

**Distribution shift** means the data the model meets later differ from the data it learned from. Three kinds:

| Kind | What changes | MarketPulse example |
|---|---|---|
| **Covariate shift** | The inputs | Long-window range features in the test period sit far above their training levels (mean PSI 1.39–1.55, §19.5) |
| **Prior (label) shift** | How common each outcome is | Event prevalence 4.5% in calibration vs 10.6% in test |
| **Concept shift** | The relationship between inputs and outputs | Suspected when calibration slopes drift within the test window (0.56–0.94 for range events) |

[PROJECT RESULT] The mean daily range was 0.0223 in training, 0.0267 in calibration and 0.0315 in test: **+41%** versus training (`reports/phase7/test/target_drift.csv`). The test window contains no low-volatility session at all. Every MarketPulse result must be read with this in mind: the test period was unusually turbulent.

### 4.13 Two dataset-specific hazards in finance

**Survivorship bias.** If you build a stock list from companies that exist *today*, you leave out the ones that went bankrupt or were acquired, and those are often the volatile ones. Results then look calmer and more stable than reality.

MarketPulse's universe (D-014v2) takes, for each year 2010–2023, the 200 most liquid US operating companies by median daily dollar volume over the prior 252 sessions. That is chosen point-in-time, using only information available at the start of each year. But candidates come from the FNSPID dataset's ticker list, so delisted firms remain under-represented. Version 2 restored about 61 renamed, acquired or delisted firms that version 1 had dropped, giving **413 issues** in total (FINAL_REPORT §3).

**Point-in-time correctness.** Every feature must be computable from the data as it existed at the time. Examples include universe membership, event thresholds (computed from the previous 252 sessions only) and regime cut-points (frozen on train).

---

## Chapter 5: Essential mathematics

This chapter teaches every piece of mathematics MarketPulse uses, and nothing it does not. Read it once, then return to it when a later chapter refers back.

### 5.0 What you need, and how much

| Topic | Status for MarketPulse | Used in |
|---|---|---|
| Logarithms and exponentials | **Essential** | Targets $\ln(H/L)$, display conversion, logistic function, log loss |
| Summation, indicator, absolute value, max/min, ceiling | **Essential** | Every formula |
| Quantiles and order statistics | **Essential** | Event thresholds, q90 forecasts, conformal offsets |
| Mean, median, variance, standard deviation | **Essential** | Features, baselines, standardisation |
| Why the median minimises absolute error | **Essential** | Why MAE, why medians, the `l1` objective |
| Probability, Bernoulli events, expectation | **Essential** | Event probabilities, Brier score |
| Hypothesis tests, p-values, confidence intervals | **Essential** | Every result verdict |
| Autocorrelation | **Essential** | Why the HAC variance and the block bootstrap are needed |
| Multiple testing | **Essential** | Holm correction |
| Likelihood and maximum likelihood | **Important** | Logistic regression, Platt scaling, log loss |
| Derivatives, gradients, gradient descent | **Important** | How models are trained (Chapter 6) |
| Vectors, matrices, dot products | **Important** | Linear models, ridge regression |
| Entropy, cross-entropy, KL divergence | **Useful** | Log loss is cross-entropy; PSI is a symmetric KL divergence |
| Matrix inverse, Newton's method | **Useful background** | How the logistic models are solved |
| Eigenvalues and eigenvectors | **Background only** | A "condition number" is reported for C4 (§8.6) |
| Mutual information | **Not needed** | — |
| Multivariable integrals, measure theory | **Not needed** | — |

---

### 5.A Basic mathematics

#### Variables, expressions and functions

A **variable** is a name standing for a number that can change, such as $x$ or $H_{i,t}$ (the high price of stock $i$ on day $t$). Subscripts like $i,t$ are labels saying *which* number we mean, not multiplication.

An **expression** combines variables with operations, e.g. $H - L$. An **equation** says two expressions are equal.

A **function** is a rule that turns an input into exactly one output, written $f(x)$. Think of a vending machine: put in $x$, get $f(x)$. A forecasting model is a function from features to a forecast: $\hat{y} = f(\text{features})$.

#### Exponents and the number $e$

$a^n$ means $a$ multiplied by itself $n$ times: $2^3 = 8$. Rules: $a^m a^n = a^{m+n}$, $a^0 = 1$, $a^{-n} = 1/a^n$.

The constant $e \approx 2.71828$ is the base of **natural** growth. The function $\exp(x) = e^x$ is called the exponential.

#### Logarithms: the most important tool in this guide

The **natural logarithm** $\ln(x)$ answers "$e$ to what power gives $x$?" So $\ln(e^x) = x$ and $e^{\ln x} = x$: $\ln$ and $\exp$ undo each other. Key rules:

$$\ln(ab) = \ln a + \ln b \qquad \ln\!\left(\frac{a}{b}\right) = \ln a - \ln b \qquad \ln(1) = 0$$

**Why finance uses logs of price ratios.** For a small change, $\ln(1 + r) \approx r$. So a log ratio is approximately a percentage change, but with nicer properties:

- **Symmetry.** Going from 100 to 110 is $\ln(1.1) = +0.0953$. Going back from 110 to 100 is $\ln(100/110) = -0.0953$: same size, opposite sign. Simple percentages give +10% and −9.09%, which are not symmetric.
- **Additivity.** Log changes over consecutive periods add up.
- **Scale-free.** A stock at \$10 and one at \$1,000 are comparable.

[ILLUSTRATIVE] A stock trades between a high of $H = 102$ and a low of $L = 99$:

$$R = \ln\!\left(\frac{102}{99}\right) = \ln(1.030303) = 0.029853$$

To show this to a person as a percentage, MarketPulse converts back with $100\cdot(e^{R} - 1)$:

$$100\cdot(e^{0.029853} - 1) = 100 \cdot (1.030303 - 1) = 3.03\%$$

The high was 3.03% above the low. This conversion is used by the dashboard (`units.py`; PRD audit §10).

#### Summation notation

The capital Greek sigma $\sum$ means "add up":

$$\sum_{k=1}^{n} x_k = x_1 + x_2 + \dots + x_n$$

Read it as: "for $k$ from 1 to $n$, add up $x_k$." The **mean** (average) is then

$$\bar{x} = \frac{1}{n}\sum_{k=1}^{n} x_k$$

[ILLUSTRATIVE] For $x = (0.020, 0.025, 0.030, 0.022, 0.028)$: the sum is 0.125, $n = 5$, and the mean is $\bar{x} = 0.025$.

#### Other notation you will meet

| Notation | Meaning | Example |
|---|---|---|
| $\lvert x \rvert$ | Absolute value: distance from zero, sign removed | $\lvert -0.012 \rvert = 0.012$ |
| $\max(a, b)$, $\min(a,b)$ | The larger or smaller of two values | $\max(0, -3) = 0$ |
| $\lceil x \rceil$ | Ceiling: round **up** to the next whole number | $\lceil 226.8 \rceil = 227$ |
| $\lfloor x \rfloor$ | Floor: round **down** | $\lfloor 5.72 \rfloor = 5$ |
| $\mathbb{1}[\text{condition}]$ | Indicator: 1 if true, 0 if false | $\mathbb{1}[0.04 > 0.03] = 1$ |
| $x_{(k)}$ | The $k$-th smallest value (an **order statistic**) | In $(5, 2, 9)$, $x_{(1)} = 2$, $x_{(3)} = 9$ |
| $\hat{y}$ | An estimate or prediction of $y$ | $\hat{R}_{t+1}$, a forecast of tomorrow's range |
| $\arg\min_c f(c)$ | The value of $c$ that makes $f(c)$ smallest | $\arg\min_c (c-3)^2 = 3$ |
| $\approx$ | Approximately equal | $\ln(1.03) \approx 0.03$ |
| $\in$ | "Is an element of" | $k \in \{2015, 2016, 2017, 2018\}$ |

#### Quantiles and percentiles (essential)

The **$\tau$-quantile** of a set of numbers is a value below which a fraction $\tau$ of them lie. The 0.9-quantile is the **90th percentile**: 90% of values are at or below it. The 0.5-quantile is the **median**.

MarketPulse's event threshold is an order statistic. Take the stock's last $n = 252$ valid daily ranges, sort them from smallest to largest, and pick the $k$-th smallest with

$$k = \lceil 0.9 \cdot 252 \rceil = \lceil 226.8 \rceil = 227.$$

Tomorrow is an "event" if its range is **strictly greater** than that value. On average, about 10% of days should qualify if behaviour is stable. Chapter 16 §16.3 works through this in full.

---

### 5.B Linear algebra

Linear algebra is the arithmetic of lists and tables of numbers. MarketPulse needs only the basics.

#### Scalars, vectors, matrices and tensors

- A **scalar** is a single number: $3.2$.
- A **vector** is an ordered list of numbers, e.g. one row's features: $\mathbf{x} = (0.021, 0.019, 0.4)$. Its **dimension** is its length, here 3. Geometrically, a vector is an arrow, or a point, in a space with that many axes.
- A **matrix** is a rectangular table of numbers. A **design matrix** $X$ has one row per observation and one column per feature. MarketPulse's range task has about 451,000 training rows and 64 features, so $X$ is a $451{,}315 \times 64$ matrix ("rows × columns").
- A **tensor** generalises this to more dimensions (a cube of numbers, and so on). Tensors are central to deep learning; MarketPulse does not need them.

#### Addition and multiplication by a scalar

Matrices of the same shape are added element by element. Multiplying by a scalar multiplies every element.

$$\begin{pmatrix}1&2\\3&4\end{pmatrix} + \begin{pmatrix}5&6\\7&8\end{pmatrix} = \begin{pmatrix}6&8\\10&12\end{pmatrix} \qquad 2\cdot\begin{pmatrix}1&2\\3&4\end{pmatrix} = \begin{pmatrix}2&4\\6&8\end{pmatrix}$$

#### The dot product

The **dot product** of two vectors of the same length multiplies matching entries and adds them up:

$$\mathbf{a}\cdot\mathbf{b} = \sum_{k} a_k b_k$$

[ILLUSTRATIVE] $(1,2,3)\cdot(4,5,6) = 4 + 10 + 18 = 32$.

**Why it matters.** A linear model's prediction *is* a dot product of the features with a weight vector, plus a constant:

$$\hat{y} = \beta_0 + \beta_1 x_1 + \beta_2 x_2 + \dots = \beta_0 + \boldsymbol{\beta}\cdot\mathbf{x}.$$

Each weight $\beta_k$ ("beta") says how much its feature pushes the prediction. *Analogy:* a shopping bill. The quantities are the features, the prices are the weights, and the bill total is the prediction.

#### Matrix multiplication

To multiply $A$ (size $m \times n$) by $B$ (size $n \times p$), each entry of the result is the dot product of a row of $A$ with a column of $B$. The inner sizes must match, and the result is $m \times p$.

$$\begin{pmatrix}1&2\\3&4\end{pmatrix}\begin{pmatrix}5&6\\7&8\end{pmatrix} = \begin{pmatrix}1\cdot5+2\cdot7 & 1\cdot6+2\cdot8\\ 3\cdot5+4\cdot7 & 3\cdot6+4\cdot8\end{pmatrix} = \begin{pmatrix}19&22\\43&50\end{pmatrix}$$

For a whole dataset, the predictions of a linear model are $\hat{\mathbf{y}} = X\boldsymbol{\beta}$: one matrix–vector product computes every row's dot product at once.

#### Transpose, identity and inverse

- The **transpose** $A^\top$ flips rows and columns: entry $(r, c)$ moves to $(c, r)$.
- The **identity matrix** $I$ has 1s on the diagonal and 0s elsewhere. $AI = A$, like multiplying a number by 1.
- The **inverse** $A^{-1}$ satisfies $AA^{-1} = I$, like $1/a$ for a number. Not every matrix has one.

These appear in the formula for **ridge regression** (§8.8): $\hat{\boldsymbol\beta} = (X^\top X + \lambda I)^{-1}X^\top \mathbf{y}$. Adding $\lambda I$ guarantees an inverse exists and keeps the solution stable.

#### Norms and distances

A **norm** measures the size of a vector:

- **L2 (Euclidean) norm:** $\lVert\mathbf{v}\rVert_2 = \sqrt{\sum_k v_k^2}$. For $(3,4)$: $\sqrt{9+16} = 5$, the straight-line length.
- **L1 norm:** $\lVert\mathbf{v}\rVert_1 = \sum_k \lvert v_k \rvert$. For $(3,4)$: 7, the "city-block" distance.

The distance between two points is the norm of their difference. Norms reappear as **penalties**:

- ridge penalises $\lVert\boldsymbol\beta\rVert_2^2$, discouraging large weights;
- LightGBM's `lambda_l2` penalises large leaf values;
- the loss names "L1" (absolute error) and "L2" (squared error) come from these norms.

#### Eigenvalues (background only)

An **eigenvector** of a square matrix is a direction the matrix only stretches, not rotates. The stretch factor is its **eigenvalue**. The ratio of the largest to the smallest stretch (more precisely, of singular values) is the **condition number**. A huge condition number means a linear model's solution is numerically fragile, because its features are nearly redundant. Phase 4 reports condition numbers of 76 (range) and 101 (gap) for C4, which are comfortably small. You need nothing more about eigenvalues for this study.

---

### 5.C Calculus

Calculus is the mathematics of change. Models learn by asking: "if I nudge this parameter, does the error go up or down, and how fast?"

#### Functions, graphs and limits

A function's **graph** plots its output against its input. A **limit** describes what a function approaches as its input approaches some value. Limits are the formal foundation of derivatives; you need only the intuition.

#### Derivatives: slope

The **derivative** $f'(x)$ is the slope of $f$ at $x$: how fast the output changes per unit change of input.

$$f'(x) = \lim_{h \to 0}\frac{f(x+h) - f(x)}{h}$$

Rules you will use:

| Function | Derivative |
|---|---|
| $c$ (constant) | 0 |
| $x^n$ | $n x^{n-1}$ |
| $e^x$ | $e^x$ |
| $\ln x$ | $1/x$ |
| $\lvert x \rvert$ | $-1$ for $x<0$, $+1$ for $x>0$ (undefined at 0) |

[ILLUSTRATIVE] $f(c) = (c-3)^2$ has $f'(c) = 2(c-3)$. At $c = 5$ the slope is $+4$: increasing $c$ raises $f$, so to reduce $f$ we should decrease $c$. At $c = 3$ the slope is 0: the bottom of the valley.

#### The minimum of a function

At a smooth minimum the derivative is zero. Many "best" estimates are found by setting a derivative to zero:

- **The mean minimises squared error.** $\frac{d}{dc}\sum_k (y_k - c)^2 = -2\sum_k (y_k - c) = 0$ gives $c = \bar y$.
- **The median minimises absolute error.** The slope of $\sum_k \lvert y_k - c\rvert$ is (number of $y_k$ below $c$) minus (number above $c$). It is zero when half the points are on each side, which is the median. **This is why MarketPulse forecasts medians when it scores by MAE.**
- **The $\tau$-quantile minimises pinball loss** at level $\tau$ (§16.10). The same argument with unequal weights $\tau$ and $1-\tau$ puts a fraction $\tau$ of points below $c$.

#### Partial derivatives and gradients

A model has many parameters. A **partial derivative** $\partial f / \partial \beta_k$ is the slope with respect to one parameter, holding the others fixed. The **gradient** $\nabla f$ ("nabla f") collects all partial derivatives into a vector. It points in the direction of steepest *increase*.

*Analogy:* standing on a foggy hillside. You can't see the valley, but you can feel which way the ground slopes under your feet. The gradient is that slope in every direction at once.

#### The chain rule

If $y = f(g(x))$, then $\frac{dy}{dx} = f'(g(x))\cdot g'(x)$: multiply the slopes along the chain. Example: $\frac{d}{dx}\ln(1 + e^x) = \frac{1}{1+e^x}\cdot e^x$. Training neural networks (backpropagation, Chapter 7) is the chain rule applied many times.

#### Gradient descent

**Gradient descent** finds a minimum by repeatedly stepping downhill:

$$\boldsymbol\beta \leftarrow \boldsymbol\beta - \eta\,\nabla L(\boldsymbol\beta)$$

Here $L$ is the loss and $\eta$ ("eta") is the **learning rate**, the step size. Too large a step overshoots; too small a step takes forever. Chapter 6 §6.4 works through three steps by hand. LightGBM's `learning_rate` hyperparameter plays a related role (§8.10).

#### Second derivatives and Newton's method (useful background)

The second derivative measures **curvature**. **Newton's method** uses slope and curvature together to jump almost directly to the minimum:

$$\beta \leftarrow \beta - \frac{L'(\beta)}{L''(\beta)}$$

With many parameters, the curvature is a matrix (the Hessian). MarketPulse fits its logistic models (E1, M1-logistic, Platt) this way. "IRLS converged in 7 iterations" in the Phase 4 gate means Newton's method needed 7 steps.

---

### 5.D Probability

#### Random variables and distributions

A **random variable** is a quantity whose value is uncertain before it is observed, such as tomorrow's range. Its **probability distribution** says how likely each value is.

- A **discrete** variable has a list of possible values with probabilities that sum to 1. A **Bernoulli** variable takes 1 with probability $p$ and 0 with probability $1-p$. Each MarketPulse event label is a Bernoulli variable, and the event models estimate $p$.
- A **continuous** variable is described by a density curve; probabilities are areas under it. Range and gap have **right-skewed, heavy-tailed** distributions: many small values and a long tail of large ones.

#### Conditional probability and Bayes' theorem

$P(A \mid B)$ is the probability of $A$ **given** that $B$ is known to have happened:

$$P(A \mid B) = \frac{P(A \text{ and } B)}{P(B)}$$

**Bayes' theorem** reverses a conditional:

$$P(A \mid B) = \frac{P(B \mid A)\,P(A)}{P(B)}$$

[ILLUSTRATIVE] Suppose 10% of days are range events, $P(E) = 0.10$. On event days, volume is unusually high 60% of the time, $P(V \mid E) = 0.6$. On other days it is high 20% of the time, $P(V \mid \text{not } E) = 0.2$. Given a high-volume day, the chance of an event is

$$P(E \mid V) = \frac{0.6 \times 0.10}{0.6\times0.10 + 0.2\times0.90} = \frac{0.06}{0.24} = 0.25.$$

Seeing high volume raised the event probability from 10% to 25%. A forecasting model does the same kind of updating, with many features at once.

#### Expectation, variance and standard deviation

- The **expectation** $E[X]$ is the long-run average value.
- The **variance** $\operatorname{Var}(X) = E[(X - E[X])^2]$ is the average squared distance from the mean.
- The **standard deviation** $\sigma = \sqrt{\operatorname{Var}(X)}$ is in the same units as $X$.

[ILLUSTRATIVE] Ranges $0.020, 0.030, 0.025, 0.040, 0.035$. The mean is $0.030$. The squared deviations are $0.0001, 0, 0.000025, 0.0001, 0.000025$; their mean is $0.00005$, the population variance. The standard deviation is $\sqrt{0.00005} \approx 0.00707$. The *sample* variance divides by $n-1$ instead of $n$ (giving $0.0000625$), which corrects a small bias when estimating from a sample.

For a Bernoulli event with probability $p$: $E[Y] = p$ and $\operatorname{Var}(Y) = p(1-p)$. The variance is largest at $p = 0.5$ and small for rare events. This "uncertainty" term reappears in the Brier decomposition (§16.15).

#### Independence and dependence

Two variables are **independent** if knowing one tells you nothing about the other. **Financial time series are not independent.** A volatile day tends to follow a volatile day (*volatility clustering*), and all stocks tend to be volatile on the same days (*cross-sectional correlation*). This one fact drives three MarketPulse design choices:

1. Losses are averaged across stocks **within each date** before testing, so correlated stocks don't count as independent evidence.
2. The variance in the Diebold–Mariano test is **HAC**, which allows for correlation between consecutive days.
3. Confidence intervals come from a **block** bootstrap, which keeps consecutive days together.

#### Joint distributions

A **joint distribution** describes two or more variables together, e.g. range and gap on the same day. Range and gap are related but distinct: an earnings release can cause a big gap with a modest range afterwards. MarketPulse insists they "stay separate in every dataset, model, metric and UI element" (project rule), so they are never blended into one score.

#### Likelihood and maximum likelihood estimation

Given a model with parameters, the **likelihood** is the probability the model assigns to the data actually observed. **Maximum likelihood estimation (MLE)** picks the parameters that make the observed data most probable.

For binary events with predicted probabilities $\hat p_k$, the likelihood is $\prod_k \hat p_k^{y_k}(1-\hat p_k)^{1-y_k}$ ($\prod$ means "multiply together"). Products of many small numbers are awkward, so we take logs. Maximising the log-likelihood is the same as minimising

$$-\frac{1}{n}\sum_k \big[y_k \ln \hat p_k + (1-y_k)\ln(1-\hat p_k)\big],$$

which is the **log loss** (§16.12). Logistic regression is MLE for this model, and Platt scaling is a one-feature logistic regression.

---

### 5.E Statistics

#### Mean, median and mode

- **Mean:** the sum divided by the count. Sensitive to outliers.
- **Median:** the middle value when sorted. Robust to outliers.
- **Mode:** the most frequent value. Rarely used for continuous data.

For right-skewed data like gaps, the mean is above the median.

#### Population versus sample; sampling

The **population** is everything you care about (all possible trading days for large US stocks). A **sample** is the part you observed (2010–2023, 413 issues). Statistics computed on a sample **estimate** population quantities and come with **uncertainty**: a different sample would give a slightly different number. A large part of MarketPulse's machinery exists to quantify that uncertainty honestly.

#### Covariance and correlation

**Covariance** measures whether two variables move together:

$$\operatorname{Cov}(X,Y) = \frac{1}{n-1}\sum_k (x_k - \bar x)(y_k - \bar y)$$

**Correlation** rescales it to lie between −1 and +1:

$$r = \frac{\operatorname{Cov}(X,Y)}{\sigma_X\sigma_Y}$$

[ILLUSTRATIVE] $x = (1,2,3,4,5)$ and $y = (2,4,5,4,5)$ give covariance 1.5 and correlation $r \approx 0.775$, a fairly strong positive relationship.

**Autocorrelation** is the correlation of a series with its own past (today with yesterday, lag 1; today with a week ago, lag 5). It is high for daily ranges, which is exactly why yesterday's range is a decent forecast of today's, and why naive statistical tests on daily data are overconfident.

> **Correlation is not causation.** MarketPulse forbids causal language about news (research plan §13). Even a predictive gain would show only that news is *associated* with future risk, not that it *causes* it.

#### Hypothesis testing

The logic of a test, step by step:

1. State a **null hypothesis** $H_0$. Example: "the ML model and the baseline have the same expected loss."
2. Choose a **test statistic** that would be large if $H_0$ were false. Example: the mean loss difference divided by its standard error.
3. Compute the **p-value**: the probability, *assuming $H_0$ is true*, of a statistic at least as extreme as the one observed.
4. If the p-value is at or below a pre-chosen **significance level** $\alpha$ (usually 0.05), **reject** $H_0$.

Common misreadings:

- The p-value is **not** the probability that $H_0$ is true.
- "Not significant" does **not** mean "no effect". It may mean the data were too noisy to tell. That is why MarketPulse uses separate **equivalence tests** (below).
- "Significant" does **not** mean "large" or "important". With 500 days of data, tiny differences can be significant. Phase 6's P1 is exactly this case: −0.26%, statistically detectable, practically negligible.

**Two kinds of errors:**

- A **Type I error** rejects a true null (a false alarm). Its rate is controlled at $\alpha$.
- A **Type II error** fails to reject a false null (a miss). **Power** is $1-$ the Type II error rate: the chance of detecting a real effect.

#### Confidence intervals

A **95% confidence interval (CI)** is a range produced by a procedure that captures the true value in 95% of repeated samples. MarketPulse reports one for every relative improvement, e.g. range size +3.58%, CI [+1.97%, +5.01%]. Reading it:

- the interval excludes 0, so the improvement is unlikely to be pure chance;
- the true improvement is plausibly anywhere from about 2% to 5%.

A CI is usually more informative than a p-value alone, because it shows the **size** of the effect and the **precision** of the estimate together.

#### Multiple testing

If you run 20 independent tests at $\alpha = 0.05$ on nulls that are all true, you expect about one false alarm. Testing four tasks at once raises the chance of at least one false "improvement" well above 5%. **Family-wise corrections** fix this. MarketPulse uses the **Holm** procedure across each family of four primary tests (§16.17, with a real worked example).

#### Equivalence testing

To claim "news makes **no meaningful** difference", it is not enough to fail to find a difference. You must show the difference is **small**. Declare a margin $\delta$ in advance (MarketPulse: 2% relative, D-017). Then test whether the true difference lies inside $(-\delta, +\delta)$. The standard method is **TOST** ("two one-sided tests", §16.18).

#### The bootstrap

The **bootstrap** estimates uncertainty by resampling: draw many fake datasets from your data, recompute the statistic each time, and look at the spread. Because daily data are dependent, MarketPulse resamples **blocks of consecutive days** (the stationary bootstrap, §16.16), not single days.

#### Statistical uncertainty in one sentence

Every number in a results table is an estimate. The question "how different would it be with another two years of data?" is answered by its CI, and MarketPulse reports one almost everywhere.

---

### 5.F Information theory (useful)

Information theory measures surprise. MarketPulse needs it for two things: understanding log loss and understanding PSI.

#### Entropy

The **entropy** of a distribution is its average surprise. For a binary event with probability $p$:

$$H(p) = -\big[p\ln p + (1-p)\ln(1-p)\big]$$

[ILLUSTRATIVE] With $p = 0.1$, $H = 0.325$ nats (0.469 bits, if base-2 logs are used). Entropy is highest at $p = 0.5$, the most uncertain case.

#### Cross-entropy = log loss

If the truth follows $y$ but you predict $\hat p$, the average surprise you experience is the **cross-entropy**. For binary outcomes, averaged over rows, this is exactly MarketPulse's **log loss**:

$$-\frac{1}{n}\sum_k\big[y_k\ln\hat p_k + (1-y_k)\ln(1-\hat p_k)\big].$$

#### KL divergence

The **Kullback–Leibler divergence** $D_{KL}(P\,\Vert\,Q) = \sum_j P_j \ln(P_j/Q_j)$ measures how different distribution $Q$ is from $P$. It is zero only if they are identical, and it is not symmetric.

The **population stability index (PSI)** used in Phase 7's drift analysis is exactly the symmetric sum $D_{KL}(P\Vert Q) + D_{KL}(Q\Vert P)$, computed over binned feature values:

$$\text{PSI} = \sum_j (c_j - r_j)\ln\frac{c_j}{r_j}.$$

You can check this by expanding the right side. Here $r_j$ is the share of reference (training) rows in bin $j$ and $c_j$ the share of current rows. §16.19 works an example.

#### Mutual information

**Mutual information** measures how much knowing one variable reduces uncertainty about another. It is not used in MarketPulse; you can skip it.

---

# Part II: How models work

## Chapter 6: How machine learning models learn

### 6.1 The four ingredients

Every supervised learner has four parts:

```mermaid
flowchart LR
    A["Architecture: the form of the function, e.g. a straight line or a set of trees"] --> B["Parameters: the numbers to be learned"]
    B --> C["Loss function: a score for how wrong the predictions are"]
    C --> D["Optimiser: the procedure that changes parameters to reduce the loss"]
    D --> B
```

1. **Model architecture:** the *shape* of the function. A linear model says the prediction is a weighted sum of features. A tree ensemble says it is a sum of many step functions. The architecture limits what patterns can be learned.
2. **Model parameters:** the numbers inside the architecture (weights, split points, leaf values). They start at some initial value and are learned.
3. **Loss function:** a formula scoring how wrong the predictions are on known examples. Choosing the loss is choosing what "good" means.
4. **Optimiser:** the algorithm that adjusts the parameters to reduce the loss: gradient descent, Newton's method, or greedy tree-growing.

### 6.2 Forward propagation: making a prediction

**Forward propagation** (the "forward pass") means feeding inputs through the model to get an output. For a linear model this is a single dot product. For a tree, it means following yes/no questions down to a leaf. For a neural network, it means passing values layer by layer.

### 6.3 Loss functions

The loss turns "how wrong" into one number. The choice matters because **different losses reward different forecasts**:

| Loss | Formula per row | Best constant forecast | Used in MarketPulse for |
|---|---|---|---|
| Squared error | $(y-\hat y)^2$ | the **mean** | RMSE (secondary metric); Brier score for events |
| Absolute error | $\lvert y-\hat y\rvert$ | the **median** | MAE, the primary loss for range and gap size |
| Pinball at $\tau$ | see §16.10 | the **$\tau$-quantile** | q90 forecasts |
| Log loss | $-[y\ln\hat p + (1-y)\ln(1-\hat p)]$ | the event **frequency** | Secondary event metric |

> **Consistency.** A loss is "consistent" for a quantity if the best possible forecast under that loss is that quantity. MarketPulse wants median forecasts (the PRD asks for a P50), so it scores with absolute error and trains LightGBM with the matching `l1` objective. Training on one loss and scoring on another is a common, silent mistake.

### 6.4 Gradient descent, worked by hand

[ILLUSTRATIVE] A one-parameter model $\hat y = w x$, three training examples $(x, y) = (1,2), (2,4), (3,6)$, mean squared error loss

$$L(w) = \frac{1}{3}\sum_k (w x_k - y_k)^2.$$

Its derivative (by the chain rule) is

$$L'(w) = \frac{1}{3}\sum_k 2(w x_k - y_k)\,x_k.$$

Start at $w = 0$ with learning rate $\eta = 0.1$:

| Step | $w$ | Loss $L(w)$ | Gradient $L'(w)$ | Update $w - 0.1\,L'(w)$ |
|---:|---:|---:|---:|---:|
| 0 | 0.0000 | 18.667 | −18.667 | 1.8667 |
| 1 | 1.8667 | 0.0830 | −1.2444 | 1.9911 |
| 2 | 1.9911 | 0.00037 | −0.0830 | 1.9994 |

The true relationship is $y = 2x$, and $w$ approaches 2. The negative gradient says "increase $w$", and the steps shrink as the slope flattens near the minimum.

**What the learning rate does:**

- With $\eta = 0.5$, the first step overshoots to $w = 9.33$ and the updates diverge.
- With $\eta = 0.01$, many more steps are needed.

### 6.5 Backpropagation

For a model built from many stacked pieces (a neural network), computing every parameter's gradient efficiently is done by **backpropagation**: run the chain rule backwards from the loss through each layer, reusing intermediate results. It is the chain rule organised for efficiency (Rumelhart, Hinton and Williams, 1986). MarketPulse's models do not need it: linear models have closed-form or Newton solutions, and gradient-boosted trees use gradients differently (§8.10).

### 6.6 Epochs, batches and iterations

These words come from training neural networks with gradient descent:

- **Batch:** the subset of training rows used to compute one gradient step.
- **Iteration:** one parameter update.
- **Epoch:** one full pass over the training data. With 1,000 rows and batch size 100, one epoch is 10 iterations.

Gradient boosting has its own unit, the **boosting round**: one round adds one tree. MarketPulse's selected range model uses 83 rounds; the gap model uses 322 (`reports/phase5/final_fit.json`).

### 6.7 Overfitting, underfitting and generalisation

- **Underfitting:** the model is too simple to capture the pattern. It does badly on training and new data alike.
- **Overfitting:** the model memorises noise in the training data. It does very well on training data and badly on new data.
- **Generalisation:** performing well on data the model has not seen. This is the only thing that counts.

*Analogy:* a student who memorises last year's exam answers (overfitting) versus one who learns the method (generalising). The first aces the practice paper and fails the real exam.

```text
error
  │\                               ╱ validation error
  │ \                            ╱
  │  \_______             ______╱
  │          ╲_____ _____╱
  │                ╲_____
  │                      ╲_______  training error
  └──────────────────────────────────────── model complexity
     underfitting   sweet spot   overfitting
```

Training error keeps falling as complexity grows; validation error falls, then rises. The best model sits at the bottom of the validation curve. That is why models are compared on held-out data.

### 6.8 Regularisation

**Regularisation** means deliberately restricting a model so it cannot fit noise. MarketPulse uses several forms:

| Technique | How it restrains the model | Where |
|---|---|---|
| L2 penalty (ridge) | Adds $\lambda\lVert\boldsymbol\beta\rVert^2$ to the loss, shrinking weights towards 0 | E1, M1; LightGBM `lambda_l2` (0–10) |
| Minimum leaf size | A tree leaf must contain at least `min_data_in_leaf` rows (100–5000), so it can't isolate a few odd rows | LightGBM |
| Maximum leaves | At most `num_leaves` (15–127) per tree | LightGBM |
| Feature subsampling | Each tree sees a random 50–100% of features (`feature_fraction`) | LightGBM |
| Small learning rate | Each tree contributes only a fraction (0.01–0.1) of its fit | LightGBM |
| **Early stopping** | Stop adding trees when the held-out loss stops improving for 100 rounds | LightGBM (`early_stopping_rounds: 100`) |

### 6.9 Choosing hyperparameters without touching the test set

The validation set picks hyperparameters. But one validation period can be unrepresentative (MarketPulse's contains the 2020 COVID crash), so MarketPulse uses **rolling-origin cross-validation** [PROJECT DESIGN, Phase 5 spec §6.1]:

| Fold | Fit on target sessions | Evaluate on |
|---|---|---|
| Y2015 | train, before 2015-01-01 | 2015 |
| Y2016 | train, before 2016-01-01 | 2016 |
| Y2017 | train, before 2017-01-01 | 2017 |
| Y2018 | train, before 2018-01-01 | 2018 |
| VAL | all of train (2010–2018) | validation partition (2019-01 to 2020-06) |

Each fold trains only on the past and tests on the following period, imitating real use. A model's **selection score** is its mean loss over the five folds, and the lowest score wins (`configs/ml/phase5_v1.yaml`: `score: mean_primary_loss_over_folds`).

```mermaid
gantt
    dateFormat YYYY
    axisFormat %Y
    title Rolling-origin folds (fit = past only, evaluate = next period)
    section Y2015
    fit      :2010, 2015
    evaluate :crit, 2015, 2016
    section Y2016
    fit      :2010, 2016
    evaluate :crit, 2016, 2017
    section Y2017
    fit      :2010, 2017
    evaluate :crit, 2017, 2018
    section Y2018
    fit      :2010, 2018
    evaluate :crit, 2018, 2019
    section VAL
    fit      :2010, 2019
    evaluate :crit, 2019, 2020
```

### 6.10 The whole training story for a simple model

[ILLUSTRATIVE] Suppose we want to predict tomorrow's range from today's range with $\hat R_{t+1} = \beta_0 + \beta_1 R_t$:

1. **Collect** training rows $(R_t, R_{t+1})$ from 2010–2018.
2. **Choose the loss:** absolute error.
3. **Initialise** $\beta_0 = 0$, $\beta_1 = 0$.
4. **Forward pass:** predict every training row.
5. **Compute** the loss and its gradient.
6. **Update** $\beta$ by gradient descent, and repeat steps 4–6 until the loss stops improving.
7. **Validate:** compute MAE on 2019–2020. Compare with persistence ($\hat R_{t+1} = R_t$) and with other models.
8. **Select** the best model and freeze it.
9. **Test once** on 2022–2023 and report.

MarketPulse follows exactly this outline, with better models and much stricter bookkeeping.

---

## Chapter 7: Neural networks and deep learning

> **Relevance.** MarketPulse uses **no neural network**. This chapter exists because neural networks dominate modern ML, because the planned FinBERT sentiment step would have used one, and because you will meet them in almost every other paper. If you are short of time, read §7.1, §7.4 and §7.7 and move on.

### 7.1 The artificial neuron

An **artificial neuron** computes a weighted sum of its inputs, adds a **bias**, and passes the result through an **activation function** $g$:

$$a = g\Big(\sum_k w_k x_k + b\Big) = g(\mathbf{w}\cdot\mathbf{x} + b)$$

- **Weights** $w_k$ say how strongly each input counts.
- The **bias** $b$ shifts the threshold at which the neuron responds.
- The **activation** $g$ bends the straight-line sum into a curve. Without it, stacking neurons would still give only a straight-line model.

[ILLUSTRATIVE] Inputs $\mathbf{x} = (0.02, 0.5)$, weights $\mathbf{w} = (10, -1)$, bias $b = 0.1$. The weighted sum is $z = 10(0.02) + (-1)(0.5) + 0.1 = -0.2$.

### 7.2 Activation functions

| Name | Formula | Output range | At $z = -0.2$ | Typical use |
|---|---|---|---:|---|
| **Sigmoid** | $\sigma(z) = \dfrac{1}{1+e^{-z}}$ | (0, 1) | 0.450 | Probability outputs; logistic regression |
| **Tanh** | $\tanh(z) = \dfrac{e^z - e^{-z}}{e^z + e^{-z}}$ | (−1, 1) | −0.197 | Older hidden layers; LSTM gates |
| **ReLU** | $\max(0, z)$ | [0, ∞) | 0 | Default hidden-layer activation |
| **Softmax** | $\dfrac{e^{z_j}}{\sum_m e^{z_m}}$ over a vector | probabilities summing to 1 | — | Multi-class outputs |

[ILLUSTRATIVE] Softmax of $(2.0, 1.0, 0.1)$ gives $(0.659, 0.242, 0.099)$: the largest score gets the largest share, and the shares sum to 1.

**The sigmoid matters directly for MarketPulse.** Logistic regression (E1, M1), Platt calibration and LightGBM's `binary` objective all turn a score into a probability with exactly this function.

### 7.3 Layers

Neurons are arranged in **layers**:

```mermaid
flowchart LR
    subgraph IN["Input layer"]
        x1((x1)); x2((x2)); x3((x3))
    end
    subgraph HID["Hidden layer"]
        h1((h1)); h2((h2)); h3((h3)); h4((h4))
    end
    subgraph OUT["Output layer"]
        o((y-hat))
    end
    x1 --> h1 & h2 & h3 & h4
    x2 --> h1 & h2 & h3 & h4
    x3 --> h1 & h2 & h3 & h4
    h1 & h2 & h3 & h4 --> o
```

- The **input layer** holds the features. It does no computation.
- **Hidden layers** compute intermediate features. "Deep" means many hidden layers.
- The **output layer** produces the prediction: one number for regression, a sigmoid probability for a binary event, softmax probabilities for several classes.

### 7.4 Training a network

Training uses the Chapter 6 loop:

1. a forward pass to get predictions;
2. a loss (e.g. log loss);
3. **backpropagation** to get every weight's gradient;
4. a gradient-descent update (often a variant called Adam);

repeated over many batches and epochs.

### 7.5 Sequential data, RNNs and LSTMs

**Sequential data** are ordered, like daily prices or words in a sentence. A plain network treats its inputs as an unordered bag and has no memory of earlier steps. A **recurrent neural network (RNN)** carries a *hidden state* from one step to the next, a running summary of the past. Simple RNNs struggle to keep information over long sequences, because gradients shrink as they pass back through many steps.

The **LSTM** (long short-term memory; Hochreiter and Schmidhuber, 1997) adds a memory cell controlled by three **gates**, each a sigmoid output between 0 and 1:

- a *forget* gate decides what to erase;
- an *input* gate decides what to write;
- an *output* gate decides what to reveal.

**MarketPulse does not need this.** It hand-builds summaries of the past (rolling means, medians, EWMAs over 5–252 sessions) and gives them to tabular models. Those features play the role an RNN's memory would.

### 7.6 Transformers, BERT and FinBERT

**Transformers** process sequences using *attention*: each word looks at every other word and weighs its relevance. **BERT** is a transformer pre-trained by self-supervision (filling in masked words) on large amounts of text. **FinBERT** (Araci, 2019) is BERT adapted to financial text and fine-tuned to classify sentiment as positive, negative or neutral.

MarketPulse planned FinBERT headline sentiment as its second news-feature step (N2, research plan §6). The `torch` library it needs was refused by Windows Application Control. All 23 installed packages were removed again, and the step was recorded as infeasible (D-050). **So the study never tested sentiment.** This is one of the most important limits on its news conclusion.

### 7.7 Why MarketPulse uses trees, not networks

[PROJECT DESIGN] The PRD prefers "strong tabular models rather than immediately introducing complex deep-learning architectures" (§8.3). Deep learning is out of scope "unless a pre-registered need is demonstrated" (research plan §5).

[ESTABLISHED] On tabular data (rows of hand-built numeric features), gradient-boosted trees are widely regarded as a strong default. They need little preprocessing, handle missing values and mixed scales, and train quickly on a workstation.

[GUIDE INTERPRETATION] With a 41% level shift between training and test, a more flexible model would have more room to overfit the training regime. Simplicity is a reasonable choice here, though the study did not test a network, so this remains an untested argument.

---

## Chapter 8: Every model used in MarketPulse

### 8.1 The map

MarketPulse uses three groups of models, plus two that were planned but never ran:

```mermaid
flowchart TB
    subgraph B["Phase 4: statistical baselines (no or little learning)"]
        C0["C0 persistence"]; C1["C1 trailing mean 5/20/60"]; C2["C2 trailing median 20/60"]
        C3["C3 EWMA span 5/20"]; C4["C4 HAR-inspired regression"]
        E0["E0 event base rate"]; E1["E1 logistic regression"]; Q0["Q0 trailing-252 q90"]
    end
    subgraph M["Phase 5-6: machine learning"]
        M1["M1 ridge / L2 logistic on F1 or F2"]; M2["M2 LightGBM on F2 (selected for all 4 tasks)"]
    end
    subgraph R["Phase 7: reliability layers on top of M2"]
        P["Platt scaling: static and online"]; I["Isotonic regression"]
        SC["Split-conformal offset"]; ACI["Adaptive conformal inference"]
    end
    subgraph X["Planned, not run"]
        G["GARCH (omitted, D-043)"]; F["FinBERT sentiment (blocked, D-050)"]
    end
    B --> M --> R
```

Which model serves which task:

| Task | Baselines | ML | Reliability layer |
|---|---|---|---|
| RANGE_CONT (size, median) | C0, C1, C2, C3, **C4** | M1, **M2** | — |
| GAP_CONT (size, median) | C0, C1, **C2**, C3, C4 | M1, **M2** | — |
| Range / gap q90 (upper bound) | **Q0** | M2 quantile | split conformal, **ACI** |
| RANGE_EVENT, GAP_EVENT (probability) | E0, **E1** | M1, **M2** | **Platt**, isotonic, online Platt |

All baselines are computed **per stock** from that stock's own past. Throughout this chapter, $x_t$ is the value of the series being forecast (range or gap) on origin day $t$, and $\hat{x}_{t+1}$ is the forecast of the next value.

---

### 8.2 C0: persistence

**What it is.** "Tomorrow will be like today": $\hat x_{t+1} = x_t$.

**Origin.** [ESTABLISHED] The oldest forecasting benchmark. For prices it is the "random walk" forecast.

**Problem it solves.** It gives a floor. Any model that can't beat "same as today" is useless.

**Information flow.** One input, today's value, copied to the output. No parameters, no training.

**Strengths.** Free; captures volatility clustering (big days follow big days).

**Weaknesses.** Very noisy, because one unusual day becomes tomorrow's forecast.

**Computation.** Trivial.

**Why MarketPulse uses it.** It is the required reference (PRD §8.2) and anchors every comparison. [PROJECT RESULT] On universe v1, every other Phase 4 baseline beats it by 12–29% on test MAE (Phase 4 gate §7; Phase 5 spec §1). On v2 there is one exception: C4 with the smearing retransform is worse than C0 on gap (Phase 4 v2 note §4).

---

### 8.3 C1: trailing mean

**What it is.** The average of the last $w$ valid values, $w \in \{5, 20, 60\}$:

$$\hat x_{t+1} = \frac{1}{w}\sum_{k=0}^{w-1} x_{t-k}$$

**Problem solved.** Averaging cancels day-to-day noise.

**Trade-off.** A short window reacts fast but stays noisy; a long window is smooth but slow to notice change. [PROJECT RESULT] On validation (which contains the 2020 crash), the 20- and 60-day windows were not significantly better than persistence, while the 5-day window was (Phase 4 gate §7).

**Weakness.** Outliers pull the mean (§4.8).

---

### 8.4 C2: trailing median

**What it is.** The median of the last $w$ valid values, $w \in \{20, 60\}$.

**Why it exists.** The median is robust to outliers, and it is the forecast that minimises absolute error (§5.C).

[PROJECT RESULT] **C2 median-20 is the strongest validation baseline for gap size** (validation MAE 0.00690 on universe v2) and became the Phase 5 reference for that task (Phase 4 v2 note §3). Gaps are mostly near zero with a heavy tail, exactly where medians shine.

---

### 8.5 C3: EWMA (exponentially weighted moving average)

**What it is.** A weighted average in which recent days count more, with weights decaying geometrically into the past:

$$s_0 = x_0, \qquad s_k = (1-\alpha)\,s_{k-1} + \alpha\,x_k, \qquad \alpha = \frac{2}{\text{span}+1}$$

The forecast is the latest $s$. With span 5, $\alpha = 2/6 = 1/3$: each new value gets one third of the weight and the old average keeps two thirds.

**Origin.** [ESTABLISHED] Exponential smoothing dates from the 1950s (Brown; Holt). J.P. Morgan's RiskMetrics (1996) popularised EWMA for volatility.

**Information flow.** One running number, updated each day.

[ILLUSTRATIVE] Ranges $0.020, 0.025, 0.030, 0.022, 0.028$ with span 5:

| Day | $x_k$ | $s_k = \tfrac{2}{3}s_{k-1} + \tfrac{1}{3}x_k$ |
|---:|---:|---:|
| 0 | 0.020 | 0.020000 |
| 1 | 0.025 | 0.021667 |
| 2 | 0.030 | 0.024444 |
| 3 | 0.022 | 0.023630 |
| 4 | 0.028 | 0.025086 |

The forecast for day 5 is 0.0251. The simple mean of the same five values is 0.0250. The EWMA leans slightly towards the recent 0.028.

**MarketPulse details** [PROJECT DESIGN] (`configs/baselines/baselines_v1.yaml`): invalid sessions are **skipped**, never filled with zero, and the forecast is null until `span` valid observations exist.

**Strengths.** Adapts quickly; one parameter; no outlier-free assumption.

**Weaknesses.** A single extreme day still moves it a lot when $\alpha$ is large.

[PROJECT RESULT] **C3 EWMA-5 had the lowest validation MAE for range** (0.00892 on v2), so it became the Phase 5 primary range reference. `ewma_5` is also the single most important feature of the LightGBM range model (permutation importance, Phase 5 gate §8).

---

### 8.6 C4: the HAR-inspired regression

**Origin.** [ESTABLISHED] The **HAR** (heterogeneous autoregressive) model of Corsi (2009) forecasts *realised volatility* from its daily, weekly (5-day) and monthly (22-day) averages. The idea is that traders with different horizons create volatility components at different speeds. It is a famously hard-to-beat volatility benchmark.

**What MarketPulse's C4 is.** [PROJECT DESIGN] It borrows the HAR *structure* but applies it to range and gap, not realised volatility. The config says so explicitly: `har_inspired_range_gap_regression # NOT HAR-RV`.

1. Transform: $z = \ln(y + \varepsilon)$, with $\varepsilon = 0.5 \times$ (smallest positive training value). Logs need a positive argument, and gaps can be exactly 0.
2. Regress tomorrow's $z$ on today's $z$, its 5-day mean and its 22-day mean:

$$z_{t+1} = \beta_0 + \beta_1 z_t + \beta_2 \bar z_{t}^{(5)} + \beta_3 \bar z_t^{(22)} + e_{t+1}$$

3. Fit by ordinary least squares (OLS), **pooled** over all stocks, on training rows only.
4. Transform back with the **median retransform** $\hat y = e^{\hat z} - \varepsilon$, clipped at 0.

**Why the median retransform?** If $\hat z$ estimates the median of $z$, then $e^{\hat z}$ estimates the median of $y + \varepsilon$, because medians survive any increasing transformation. That matches the MAE scoring. The alternative **smearing** retransform (Duan, 1983) multiplies by an average of exponentiated residuals to target the *mean*. MarketPulse runs it as a variant.

[ILLUSTRATIVE] Suppose $\varepsilon = 0.0001$, today's range is 0.025, the 5-day mean is 0.022 and the 22-day mean is 0.020. (Strictly, C4 averages the logs, not the raw values. This is simplified.) With invented coefficients $\beta = (-0.5, 0.3, 0.35, 0.25)$:

- $z_t = \ln 0.0251 = -3.685$, $\bar z^{(5)} = \ln 0.0221 = -3.812$, $\bar z^{(22)} = \ln 0.0201 = -3.907$;
- $\hat z = -0.5 + 0.3(-3.685) + 0.35(-3.812) + 0.25(-3.907) = -3.916$;
- $\hat y = e^{-3.916} - 0.0001 = 0.0198$.

**Fit diagnostics** [PROJECT RESULT] (Phase 4 gate §5): rank 4 (all four coefficients identifiable), condition number 76 (range) and 101 (gap), 0 negative clips.

**Weakness on gaps.** Exact-zero gaps make $\varepsilon$ tiny (2.5e-6 on v1), which stretches the log scale and gives a very heavy residual tail. On v2 the smearing variant was even *worse than persistence* on gap (Phase 4 v2 note §4).

[PROJECT RESULT] **C4 is the best range-size forecaster on test** (MAE 0.009112), better than the ML model (0.009281). It was not the pre-registered reference because C3 had a lower *validation* loss (0.00892 vs 0.00897). Chapter 19 §19.2 discusses this.

---

### 8.7 E0: the event base rate

**What it is.** The fraction of the stock's last 252 labelled days that were events: "how often has this happened lately?"

**Smoothed version.** [PROJECT DESIGN] With $k$ events among $n$ prior labels and a Beta(1, 9) prior:

$$\hat p = \frac{k + 1}{n + 10}.$$

The prior acts like 10 imaginary past days, one of which was an event: a starting guess of 10%, the nominal rate. With no history ($n = 0$), $\hat p = 0.10$. With $n = 252$ and $k = 30$, $\hat p = 31/262 = 0.118$. As data accumulate, the prior's influence fades.

**Why.** It gives a "climatology" benchmark that every event model must beat. The raw trailing frequency is undefined for stocks new to the universe (fewer than 252 prior labels); the smoothed version always exists.

[PROJECT RESULT] Weak discrimination: ROC-AUC about 0.53 on test (Phase 4 gate §7). It knows *how often* events happen, but not *when*.

---

### 8.8 Logistic regression and E1

**What it is.** [ESTABLISHED] The standard model for binary probabilities. It computes a linear score and squashes it through the sigmoid:

$$\hat p = \sigma(\beta_0 + \boldsymbol\beta\cdot\mathbf{x}) = \frac{1}{1 + e^{-(\beta_0 + \boldsymbol\beta\cdot\mathbf{x})}}$$

The linear score is the **log-odds**, $\ln\frac{\hat p}{1-\hat p}$. Each coefficient says how much a one-unit change of its feature shifts the log-odds.

**Training.** Maximum likelihood (§5.D), i.e. minimising log loss, plus an **L2 penalty** $\frac{1}{2C}\lVert\boldsymbol\beta\rVert^2$ (intercept excluded) with $C = 1$. It is solved by **IRLS** (iteratively reweighted least squares), which is Newton's method for this problem.

**E1's four features** [PROJECT DESIGN] for range events (gap events use the gap analogues):

| Feature | Definition | Idea |
|---|---|---|
| `r_origin_rel` | today's range ÷ the event threshold | How close today already is to "unusual" |
| `r_mean5_rel` | 5-day mean range ÷ threshold | Recent level relative to the stock's own norm |
| `r_mean20_rel` | 20-day mean range ÷ threshold | Monthly level relative to norm |
| `volume_z_20` | today's log-volume z-score vs the prior 20 days | Unusual trading activity |

Dividing by the threshold makes the features comparable across calm and volatile stocks. Features are standardised with training means and SDs; missing values get the training median plus an indicator.

[ILLUSTRATIVE] With intercept $\beta_0 = -2.0$ and a single feature $x = 1.2$ (today's range at 120% of the threshold) with weight 1.5, the score is $z = -2.0 + 1.8 = -0.2$, so $\hat p = \sigma(-0.2) = 0.450$.

[PROJECT RESULT] E1 improves the range-event Brier score by 12.5% over E0 on test (v2), with ROC-AUC 0.763. It converged in 7 Newton iterations, with no separation problem (Phase 4 gate §5; v2 note §4). It was the validation-best event baseline for both events and became their Phase 5 reference.

**Strengths.** Interpretable, fast, well-understood, naturally produces probabilities.

**Weaknesses.** It can only draw straight-line boundaries in log-odds space, unless the features already encode the curves.

---

### 8.9 M1: regularised linear models on many features

**What it is.** [PROJECT DESIGN] The "simple ML" candidate (Phase 5 spec §14, amendment 7):

- **Continuous tasks:** **ridge regression** on $z = \ln(y + \varepsilon)$, with $\varepsilon$ the 1st percentile of positive training targets, then the median retransform. Penalty $\lambda \in \{10^{-4}, \dots, 1\}$.
- **Event tasks:** L2 logistic regression, $\lambda \in \{10^{-5}, \dots, 10^{-2}\}$.
- Each fitted on F1 (17 compact features) and on F2 (64 features, or 69 for events). Features are standardised.

**Ridge regression** [ESTABLISHED] (Hoerl and Kennard, 1970) minimises squared error plus $\lambda\lVert\boldsymbol\beta\rVert^2$:

$$\hat{\boldsymbol\beta} = (X^\top X + \lambda I)^{-1}X^\top\mathbf{z}$$

The penalty shrinks weights, which stabilises the fit when features are correlated. MarketPulse's features are heavily correlated (mean-5, mean-20, median-20 of the same series).

[PROJECT RESULT] M1 was not selected for any task, for two reasons:

- **Gap size:** every M1 configuration "blew up" on fold Y2017, with losses of 1e82 to 1e291. Standardised features fell far outside their fitted range, and $e^{\hat z}$ exploded (D-056).
- **Range size:** M1 was about 32% worse than C3 on test.

But for **range events**, the plain M1 logistic models achieved a *lower* test Brier (0.0841) than the selected LightGBM (0.0860). Simple is sometimes better (Chapter 19).

---

### 8.10 Decision trees, gradient boosting and LightGBM (M2)

This is the main ML model of the study. It is built up in three steps.

#### Step 1: the decision tree

A **decision tree** predicts by asking a sequence of yes/no questions about features:

```mermaid
flowchart TB
    A{"ewma_5 > 0.024 ?"} -->|no| B{"volume_z_20 > 1.5 ?"}
    A -->|yes| C{"range_log_max_20 > 0.06 ?"}
    B -->|no| L1["leaf: predict 0.014"]
    B -->|yes| L2["leaf: predict 0.019"]
    C -->|no| L3["leaf: predict 0.027"]
    C -->|yes| L4["leaf: predict 0.038"]
```

[ILLUSTRATIVE] The tree, thresholds and leaf values are invented.

Each **leaf** holds a prediction. The tree is grown **greedily**: at each node, try every feature and threshold, and keep the split that most reduces the loss. Trees capture **interactions** (high volume matters only when the recent range is low, say) and **nonlinearity** automatically, and they don't care about feature scale. A single tree, though, is either too crude (shallow) or overfits (deep).

#### Step 2: gradient boosting

**Boosting** [ESTABLISHED] (Friedman, 2001) builds an ensemble of many small trees **sequentially**, each correcting the mistakes of those before it:

$$F_0(\mathbf x) = \text{constant}, \qquad F_m(\mathbf x) = F_{m-1}(\mathbf x) + \eta\, f_m(\mathbf x)$$

Here $f_m$ is the $m$-th tree and $\eta$ the learning rate. The "gradient" part says *what* each new tree should fit: the **negative gradient** of the loss with respect to the current predictions, called the pseudo-residuals.

- For squared error, the negative gradient is the ordinary residual $y - F_{m-1}$.
- For **absolute error** (`objective = l1`), it is the *sign* of the residual: +1 or −1. Each tree learns which direction to move. LightGBM then re-estimates each leaf's value as the median of the residuals in that leaf.
- For the **quantile** objective at $\alpha = 0.9$, the negative gradient is $+0.9$ for under-predictions and $-0.1$ for over-predictions, and leaves use the 90th percentile of residuals.
- For **binary** events, the model output is a log-odds score; the gradient of log loss is $\hat p - y$, and the probability is $\sigma(F_m)$.

*Analogy:* a team of editors improving a draft. Each reads the current version, fixes the most glaring remaining errors a little, and passes it on. The learning rate is how bold each editor's changes are.

**How a split is scored.** [ESTABLISHED] LightGBM and XGBoost use first and second derivatives of the loss: the gradients $g$ and curvatures $h$, summed over the rows in a node as $G$ and $H$. With L2 penalty $\lambda$, the best value for a leaf and the gain of a split are

$$w^{\star} = -\frac{G}{H + \lambda}, \qquad \text{gain} = \frac{G_L^2}{H_L+\lambda} + \frac{G_R^2}{H_R+\lambda} - \frac{(G_L+G_R)^2}{H_L+H_R+\lambda}$$

where $L$ and $R$ are the two children. A larger $\lambda$ (MarketPulse's `lambda_l2`) shrinks leaf values and makes splits harder to justify: regularisation again.

#### Step 3: LightGBM

**LightGBM** [ESTABLISHED] (Ke et al., 2017) is a fast implementation of gradient-boosted trees. Its main ideas:

- **Histogram binning:** each feature is bucketed into at most `max_bin` (MarketPulse: 255) bins, so split search scans bins rather than every value.
- **Leaf-wise growth:** it splits the leaf with the largest gain anywhere in the tree, rather than growing level by level. `num_leaves` caps the size.
- Two speed tricks from the paper, gradient-based one-side sampling (GOSS) and exclusive feature bundling (EFB). Nothing in MarketPulse relies on them.

#### M2 as configured in MarketPulse

[PROJECT DESIGN] (Phase 5 spec §6.1 and §14; `configs/ml/phase5_v1.yaml`; `src/marketpulse/ml/gbm.py`):

| Setting | Value |
|---|---|
| Objectives | `l1` (range, gap size), `binary` (events, early-stopped on Brier), `quantile` α = 0.9 (q90) |
| Search | 12 random configurations per task (seed 20261217) over `num_leaves` 15–127, `learning_rate` 0.01–0.1, `min_data_in_leaf` 100–5000, `feature_fraction` 0.5–1.0, `lambda_l2` 0–10 |
| Rounds | Up to 2,000; early stopping after 100 rounds without improvement on the fold's evaluation window; final rounds = the median of the 5 folds' best iterations |
| Determinism | `deterministic=true`, `force_row_wise=true`, fixed seeds, 10 threads, no row bagging |
| Features | F2: the 62 Phase 3 market features plus `ewma_5`, `ewma_20` = 64. Events add 5 threshold-relative features = 69. |

[PROJECT RESULT] The selected configurations (`reports/phase5/final_fit.json`):

| Task | Config | Leaves | Learning rate | Min rows per leaf | Feature fraction | λ L2 | Rounds |
|---|---|---:|---:|---:|---:|---:|---:|
| RANGE_CONT | g02 | 53 | 0.0493 | 1,898 | 0.865 | 9.67 | 83 (q90: 68) |
| GAP_CONT | g07 | 30 | 0.0185 | 1,355 | 0.629 | 5.40 | 322 (q90: 206) |
| RANGE_EVENT | g00 | 19 | 0.0263 | 3,533 | 0.571 | 4.52 | 177 |
| GAP_EVENT | g06 | 49 | 0.0269 | 3,127 | 0.573 | 3.36 | 256 |

[GUIDE INTERPRETATION] Note how conservative these are: thousands of rows per leaf and fewer than 350 trees. With 450,000 noisy training rows, early stopping chose short ensembles. This is consistent with a signal that is real but not complex.

**Strengths.** Captures nonlinearity and interactions; robust to scale and missing values; strong on tabular data; fast.

**Weaknesses.**

- Less interpretable than a linear model, which is why the study uses permutation importance (§19.2).
- Can't extrapolate: a tree's prediction is bounded by the leaf values it saw in training. That matters when test-period ranges sit 41% above training levels.
- Raw probabilities may be miscalibrated (Phase 7).

---

### 8.11 Q0: the trailing empirical 90th percentile

**What it is.** The upper-bound reference for q90 forecasts: the 227th smallest of the stock's last 252 values. **It is identical to the event threshold** (Phase 5 spec §14, amendment 4).

**Why.** It answers "what range is unusually high *for this stock*, judged by its last year?" It is a natural, model-free 90% bound: if the future resembles the last year, about 90% of days fall at or below it.

[PROJECT RESULT] Q0 reacts slowly. It under-covered in volatile 2022 (0.840 range coverage) and over-covered in calmer 2023 (0.949), against a 0.90 target (Phase 7 gate §5).

---

### 8.12 Planned but not run

- **GARCH** [ESTABLISHED] (Engle, 1982; Bollerslev, 1986; the GJR variant by Glosten, Jagannathan and Runkle, 1993) models time-varying return volatility. The research plan proposed it as an optional range reference, mapping volatility to expected range via a Brownian-motion approximation $E[R] \approx \sqrt{8/\pi}\,\sigma$. It was **omitted** (D-043).
- **FinBERT** sentiment (§7.6) was **blocked** by Application Control (D-050).

Neither appears in any result. Do not assume the study says anything about them.

---

### 8.13 The reliability layers (Phase 7)

These are not forecasting models on their own. They **post-process** M2's outputs so that probabilities mean what they say and upper bounds cover what they promise. All static versions are fitted **only on the calibration partition** (2020-07 to 2021-12) and then frozen (D-028).

#### Platt scaling

**What it is.** [ESTABLISHED] (Platt, 1999) A one-feature logistic regression on the model's own log-odds:

$$\hat p_{\text{cal}} = \sigma\big(a + b\cdot\operatorname{logit}(\hat p)\big), \qquad \operatorname{logit}(p) = \ln\frac{p}{1-p}$$

If the raw model is perfectly calibrated, the fit gives $a = 0$ and $b = 1$ and changes nothing. $a$ shifts all probabilities up or down. $b < 1$ pulls over-confident probabilities towards the middle; $b > 1$ spreads them out.

[ILLUSTRATIVE] Raw $\hat p = 0.08$, so $\operatorname{logit} = \ln(0.08/0.92) = -2.442$. With $a = 0.3$ and $b = 0.9$: $\sigma(0.3 + 0.9\times(-2.442)) = \sigma(-1.898) = 0.130$. Platt raises this probability from 8% to 13%.

#### Isotonic regression

**What it is.** [ESTABLISHED] (Zadrozny and Elkan, 2002) A flexible calibrator: the best-fitting **non-decreasing step function** from raw to calibrated probability. It is fitted by the **pool-adjacent-violators** algorithm:

1. Sort rows by raw probability.
2. Whenever a block's observed event rate is higher than the next block's, merge ("pool") them and average.
3. Repeat until the rates never decrease.

It needs no assumption about shape, but it can overfit with few events. MarketPulse treats it as secondary.

#### Online Platt

[PROJECT DESIGN] (Phase 7 spec §4) Start from the calibration-partition fit, then refit every 21 trading days during the test window. Each refit uses all calibration rows plus every test row whose outcome is already known at that origin. That is 24 refits per task. It tests H5: does adapting help?

#### Split-conformal offset

**What it is.** [ESTABLISHED] (Vovk, Gammerman and Shafer, 2005) A way to correct an upper bound so it covers the right share of outcomes:

1. On the calibration rows, compute **scores** $s = y - \hat q_{90}$: how far each outcome landed above (positive) or below (negative) the raw bound.
2. Take the $k$-th smallest score, with $k = \lceil (n+1)(1-\alpha)\rceil$ and $\alpha = 0.10$. Call it $c$.
3. The adjusted bound is $\hat q_{90} + c$.

If outcomes are **exchangeable** (roughly: their order doesn't matter, so the future looks like the calibration period), this gives at least 90% coverage. [PROJECT RESULT] The offsets were $c = -0.00328$ (range) and $-0.00063$ (gap). Both are negative: in calm 2020–21 the raw bounds had covered *too much*, so conformal **lowered** them. In stormier 2022–23 that made them under-cover (0.888 and 0.878). This is the classic failure under distribution shift.

#### Adaptive conformal inference (ACI)

**What it is.** [ESTABLISHED] (Gibbs and Candès, 2021) Conformal prediction that **keeps adjusting** its target miss-rate according to recent mistakes:

$$\alpha_{t+1} = \alpha_t + \gamma\,(\alpha - \text{err}_t)$$

Here $\text{err}_t$ is the share of origin $t$'s outcomes that landed above the bound. If the bound missed too often ($\text{err}_t > \alpha$), $\alpha_t$ falls, so the quantile level $1-\alpha_t$ rises and the next bound is wider. If it missed too rarely, the bound narrows. The bound uses the $(1-\alpha_t)$-quantile of scores from the last 252 sessions.

[PROJECT DESIGN] $\alpha = 0.10$, $\gamma = 0.005$, a 252-session score window that starts with calibration scores, updated only with outcomes known at each origin.

[PROJECT RESULT] ACI coverage was 0.902 (range) and 0.904 (gap), the closest of all methods to 0.90, and steady across both test years (Phase 7 gate §5).

> **The exchangeability caveat** (required in every report, research plan §8). Conformal guarantees assume exchangeable data. Daily panels are serially dependent and cross-sectionally correlated, so ACI offers only *long-run average* coverage bounds, not a per-day guarantee.

---

### 8.14 All models side by side

| Model | Learns from data? | Parameters | Captures nonlinearity? | Interpretability | Compute | Role |
|---|---|---|---|---|---|---|
| C0 | No | 0 | No | Total | Trivial | Floor reference |
| C1 / C2 | No | 0 (window fixed) | No | Total | Trivial | Smoothing references |
| C3 | No | 0 (span fixed) | No | Total | Trivial | **Range reference** |
| C4 | Yes (OLS, pooled) | 4 | Only via logs | High | Seconds | Range co-reference, **best on range test** |
| E0 | No | 0 (prior fixed) | No | Total | Trivial | Event floor |
| E1 | Yes (logistic) | 5, plus missing-value indicators | No | High | Seconds | **Event reference** |
| Q0 | No | 0 | No | Total | Trivial | **q90 reference** |
| M1 | Yes (ridge / logistic) | 18–70 | Only via features | High | Seconds | Simple ML candidate |
| **M2** | Yes (boosting) | Thousands of split and leaf values | **Yes** | Medium-low | Minutes | **Selected ML model** |
| Platt / isotonic / conformal / ACI | Yes, a little | 1–2, or a step function | — | High | Trivial | Reliability layers |

---

# Part III: How to read research

## Chapter 9: Anatomy of a research report

Almost every empirical research paper, in ML or elsewhere, has the same skeleton. Below, each part is described in general, with where to find it for MarketPulse.

### 9.1 Title

- **Contains:** the topic in one line, often hinting at the main claim.
- **Why:** so the right readers find it.
- **Ask:** what task, what data, what kind of claim (new method, new result, new dataset)?
- **Beginner mistake:** treating a confident title as evidence. Titles are advertisements.
- **MarketPulse:** "MarketPulse final research report". The real claim is in the summary table.

### 9.2 Abstract

- **Contains:** a single-paragraph version of the whole paper: problem, method, main result, implication.
- **Why:** most readers read only this, so authors put their headline here.
- **Ask:** what exactly was measured, against what, and by how much? Is a number given, or only adjectives?
- **Extract:** the one-sentence claim and its size.
- **Mistake:** quoting the abstract's claim without checking its conditions in the results.
- **MarketPulse:** FINAL_REPORT §1, a five-row summary table plus one sentence: "a well-bounded negative result".

### 9.3 Introduction

- **Contains:** why the problem matters, what is missing in existing work, and a bulleted list of **contributions**.
- **Why:** to persuade the reader the work is worth reading.
- **Ask:** is the gap real? Are the contributions new, or a re-application of known methods?
- **Mistake:** accepting the authors' framing of what is "novel".
- **MarketPulse:** the PRD §1–2 (motivation) and FINAL_REPORT §2 (question and scope).

### 9.4 Related work

- **Contains:** prior approaches and how this work differs.
- **Why:** to position the contribution and give credit.
- **Ask:** are the strongest competitors discussed and compared against, or only weak ones?
- **Mistake:** skipping it. It is where you learn the field.
- **MarketPulse:** there is no literature-review section. Chapter 14 of this guide supplies one [GUIDE INTERPRETATION].

### 9.5 Background and preliminaries

- **Contains:** notation, definitions, and known methods the paper builds on.
- **Why:** so the method section can be precise.
- **Ask:** where does each symbol come from? Write them down.
- **MarketPulse:** `docs/planning/01_PRD_AUDIT.md §10` (target formulas), the Phase 3 data dictionary (features), research plan §1–2.

### 9.6 Methodology and proposed method

- **Contains:** exactly what was done: model, features, training, and in good papers enough detail to reproduce.
- **Why:** this is the claim's foundation.
- **Ask:** could I re-implement this from the text? Which choices look arbitrary? Was anything chosen using test data?
- **Mistake:** skimming equations. Every equation is a precise claim.
- **MarketPulse:** the Phase 5, 6 and 7 specifications; the configs in `configs/`.

### 9.7 Experiments and experimental setup

- **Contains:** datasets, splits, baselines, hyperparameters, metrics, hardware.
- **Why:** to show the comparison is fair.
- **Ask:**
  - Are baselines tuned as carefully as the proposed method?
  - Are all models scored on the **same rows**?
  - Is the split chronological for time series?
- **MarketPulse:** gate documents §2–3; pre-registrations.

### 9.8 Results

- **Contains:** tables and figures of performance.
- **Why:** the evidence.
- **Ask:**
  - What is the effect size, with what uncertainty (CI)?
  - Was multiplicity corrected?
  - Is the improvement over the *strongest* baseline, or only over a weak one?
- **Mistake:** looking only at which number is bold.
- **MarketPulse:** gate documents §4–5; every number cites a CSV in `reports/`.

### 9.9 Discussion

- **Contains:** interpretation, explanations of surprises, implications.
- **Why:** to tell you what the authors think the results mean.
- **Ask:** is each interpretation backed by a result, or is it speculation? MarketPulse marks speculation explicitly. For example, the H4 range-event pattern is "a descriptive observation" because it did not survive Holm.

### 9.10 Ablation studies

- **Contains:** experiments that remove or change one component at a time.
- **Why:** to show which parts of the method matter.
- **MarketPulse:** Phase 6 *is* an ablation: news added or not, everything else fixed. Chapter 20 covers the others.

### 9.11 Limitations

- **Contains:** where the result may not hold.
- **Why:** honesty, and because reviewers demand it.
- **Ask:** which limitation would most change the conclusion if it were removed?
- **Mistake:** reading the limitations as a formality. They are often the most important section.
- **MarketPulse:** FINAL_REPORT §8, eight items. For the news question, limitation 2 (date-only news) is decisive.

### 9.12 Conclusion

- **Contains:** the main finding restated, plus future work.
- **Mistake:** treating the conclusion as stronger than the results. Check that every conclusion sentence matches a result.
- **MarketPulse:** FINAL_REPORT §1's last sentence, §10 ("what would change the conclusions"), and §8 "Decision" in each gate document.

### 9.13 References

- **Contains:** the cited prior work.
- **Why:** credit, and a trail for readers.
- **Use:** a reading list. Follow the 2–3 references the method depends on most.

### 9.14 Appendices and supplementary materials

- **Contains:** proofs, full tables, extra experiments, code and data links.
- **Why:** detail that doesn't fit the page limit.
- **Ask:** do the full tables tell the same story as the summary tables?
- **MarketPulse:** everything under `reports/`: CSV and JSON files with SHA-256 fingerprints, run manifests and the test access log. The offline HTML dashboard `reports/dashboard/marketpulse_results.html` presents these as charts.

### 9.15 MarketPulse-specific document types

**Gate decisions.** Each phase ends with a document stating whether the next phase may proceed:

| Verdict | Meaning |
|---|---|
| **GO** | Everything required is satisfied. |
| **CONDITIONAL GO** | Proceed, but the result depends on stated conditions (e.g. "inputs remain conditional: survivorship, unverified bar finalisation"). |
| **NO-GO** | Stop. The question cannot be answered as posed (e.g. verified-time news, Phase 3). |

**Evidence tags** (CLAUDE.md "Hard rules"):

| Tag | Meaning |
|---|---|
| **REQ** | Required by the product requirements document (PRD) |
| **VERIFIED** | Checked against evidence (data, a source document, a test) |
| **ACCEPTED** | A decision that is binding |
| **PROPOSED** | Suggested, not yet binding |
| **PROVISIONAL** | Used for now, expected to be revisited (e.g. the 20:00 ET cutoff) |
| **UNRESOLVED** | Open. May not become a code default. |

**Decision-log entries** (`D-nnn`). Each design decision has an ID, a status and a rationale. When a gate document says "(D-046)", look it up in `docs/decisions/DECISION_LOG.md`. Entries marked "by delegation" were decided by the AI assistant on the owner's instruction.

---

## Chapter 10: Reading a research report step by step

The method is **several passes, each deeper than the last** (a widely taught approach; Keshav, 2007, "How to Read a Paper"). Below, each pass is applied to MarketPulse.

### 10.1 First pass: the big picture (15–30 minutes)

1. **Title and abstract.** Read FINAL_REPORT §1. Write one sentence: *"Lagged news-activity counts don't improve next-day range or gap forecasts once market history is used."*
2. **Introduction.** Read FINAL_REPORT §2. Note the five hypotheses and what is **out of scope**: live forecasting, direction, sentiment, verified-time news.
3. **Figures and tables.** Look at every table's title and the columns that hold the verdicts.
4. **Conclusion.** Read FINAL_REPORT §10.

**Output of pass 1:** you can say what was asked, roughly what was found, and whether you need to read further.

### 10.2 Second pass: the method (1–3 hours)

1. **Identify the research problem precisely:** four tasks, one-day horizon, issue-level panel, 2022–2023 test.
2. **Understand the approach:** baselines (Phase 4) → ML (Phase 5) → add news (Phase 6) → calibrate (Phase 7).
3. **Identify the models:** Chapter 8 of this guide is your map.
4. **Understand the maths:** list every formula and mark which you can't yet follow. Chapter 16 covers each.
5. **Examine diagrams:** draw the pipeline yourself (cf. §15.1).
6. **Identify assumptions.** Write them down, for example:
   - news usable from the next session's cutoff (`date_only_lagged`);
   - the 20:00 ET cutoff is achievable;
   - FNSPID news coverage is complete within the source;
   - exchangeability, for conformal methods.

### 10.3 Third pass: the experiments (2–4 hours)

1. **Datasets:** the FNSPID prices and headlines; universe v2; partitions (§17.1).
2. **Baselines:** which one is the *reference* for each task, and **how was it chosen?** On validation, never on test.
3. **Metrics:** MAE, Brier, pinball, ECE, coverage (Chapter 18).
4. **Results:** read each row of `primary_comparisons.csv` (§11.3 shows how).
5. **Ablations:** Phase 6 A vs B vs C; F1 vs F2; M1 vs M2; calibration variants.
6. **Limitations:** for each, ask "what result would I expect if this were fixed?"

### 10.4 Fourth pass: deep technical reading (days)

1. **Derive the equations.** For example, check that pinball loss at $\tau = 0.5$ is half the absolute error (§16.10).
2. **Follow the maths of the method.** Recompute a Holm adjustment from the raw p-values in `primary_H4_H5.csv` (§16.17 does this).
3. **Examine implementation details.** Read `src/marketpulse/evaluation/inference.py` next to §16.13–16.18.
4. **Read the key references:** Diebold and Mariano (1995); Gibbs and Candès (2021); Ke et al. (2017).
5. **Examine supplementary material:** `reports/phase*/test/*.csv`; the decision log.

### 10.5 When you hit something unfamiliar

| You meet… | Do this |
|---|---|
| **An unfamiliar term** | Check this guide's glossary (Chapter 26). Write a one-line definition in your own words before moving on. |
| **An unfamiliar equation** | (1) List every symbol and what it stands for. (2) Identify the type: a definition, a model, a loss, a test statistic? (3) Plug in tiny numbers by hand. (4) Ask what happens at extremes (zero, very large). |
| **An unfamiliar model** | Find (a) its inputs and outputs, (b) what it is trained to minimise, (c) which simpler model it extends. Chapter 8 does this for every MarketPulse model. |
| **An unfamiliar reference** | Read its abstract and its main figure only. Go deeper only if the current paper depends on it heavily. |
| **A number you can't trace** | In MarketPulse, every number should cite a file. If one doesn't, treat it as unverified. |

---

## Chapter 11: Interpreting figures, tables and equations

### 11.1 Architecture diagrams and flowcharts

Boxes are components; arrows are data flowing between them. Ask:

1. Where does data enter?
2. What does each box output?
3. Which arrows cross a time boundary?

In a forecasting pipeline, the third question is the leakage question: nothing may flow from the future into a feature. MarketPulse's pipeline diagram is in §15.1.

### 11.2 Pseudocode

**Pseudocode** is code-like text meant for humans. Read it line by line, and track the value of each variable with a small example. Pay special attention to loops over time: what is known at each step? §15.10 gives MarketPulse's online-calibration loop in pseudocode.

### 11.3 Reading a results table, row by row

Here is the real first row of `reports/phase5/test/primary_comparisons.csv`, transposed, with an explanation of each column:

| Column | Value | What it means |
|---|---|---|
| `task` | RANGE_CONT | Forecasting next-session range size |
| `model` / `reference` | M2_F2 / C3_ewma_5 | LightGBM on all market features, versus the EWMA-5 baseline |
| `rows` / `dates` | 99,881 / 500 | Both scored on the same 99,881 rows from 500 test days |
| `loss_model` / `loss_reference` | 0.009281 / 0.009625 | Mean absolute error of each (lower is better) |
| `mean_daily_diff_ref_minus_model` | 0.000344 | Average over days of (reference loss − model loss). Positive means the model is better. |
| `rel_improvement` | 0.0358 | 0.000344 ÷ 0.009625 = **3.58%** lower error |
| `rel_ci95_lo` / `rel_ci95_hi` | 0.0197 / 0.0501 | 95% bootstrap CI: **[1.97%, 5.01%]** |
| `dm_lag` | 5 | Newey–West lag, from the pre-declared rule (§16.14) |
| `dm_dm_stat` | 4.62 | Diebold–Mariano statistic: how many standard errors the mean difference is from zero |
| `dm_p_two_sided` | 4.8e-6 | Raw p-value |
| `p_holm` | 1.4e-5 | After Holm correction for the four tasks |
| `equivalence_attainable` | false | Under D-046, validation precision was too low to ever claim equivalence |
| `verdict` | improvement | Holm p ≤ 0.05 and the mean difference > 0 |

**Habit to build:** for every row, find (1) the effect size, (2) its interval, (3) the corrected p-value, (4) what it is compared against, and (5) whether the rows are common to both models.

### 11.4 Line graphs

Check the axes first: what is on each axis, the units, and whether the y-axis starts at zero. For a time series, ask:

- Are training and test periods marked?
- Is the line a raw value or a rolling average?
- How long is the window?

The MarketPulse dashboard's drift charts shade the test window and show monthly values from `target_drift.csv`. A rolling-63-session error line (`error_drift.csv`) is smooth by construction: one bad day is diluted over about three months.

### 11.5 Bar charts

Compare bar lengths only when the axis starts at zero. Watch for bars with no error bars. A bar chart of relative improvements without CIs hides whether the differences are real.

### 11.6 Interval ("forest") plots

The dashboard shows each comparison as a dot (the estimate) with a horizontal line (its 95% CI), plus a vertical line at zero and sometimes a shaded ±2% band (the equivalence margin). How to read one:

| Picture | Reading |
|---|---|
| CI entirely right of 0 | Significant improvement (before multiplicity correction) |
| CI crosses 0 | Not significant |
| CI entirely inside the ±2% band | Practically equivalent: any true difference is small |
| CI crosses 0 **and** extends beyond the band | **Inconclusive**: the data can't tell |

Phase 5's range-event CI, [−4.40%, +1.40%], is the last kind. Phase 6's P2, [−0.039%, +0.036%], is the third kind.

### 11.7 Reliability diagrams

A **reliability diagram** sorts forecasts into bins by predicted probability, then plots each bin's average prediction ($x$) against the share of events that actually happened ($y$). Perfect calibration lies on the diagonal $y = x$:

- points **below** the diagonal mean the model **over-predicts** (says 20%, sees 15%);
- points **above** mean it **under-predicts**.

MarketPulse uses **equal-mass bins**: 10 bins, each holding 10% of rows. Each point then carries the same amount of evidence (`reports/phase7/test/reliability.csv`).

### 11.8 Equations

A five-step routine for any equation:

1. **Name it:** a definition, a model, a loss, a test statistic, or an update rule?
2. **List symbols:** what each is, its units, its typical size.
3. **Read the structure:** what is added to what, divided by what, inside which function?
4. **Compute a toy case** with two or three numbers.
5. **Push the extremes:** if this goes to zero or infinity, does the output behave sensibly?

Chapter 16 applies this routine to every MarketPulse equation.

### 11.9 Performance comparisons: six traps

1. **Relative versus absolute.** "+3.58%" is a relative reduction of an error of about 0.0096. In absolute terms, the forecast improves by 0.000344 in log-range, about 0.03 percentage points of daily range. Whether that matters depends on use.
2. **Different rows.** A comparison is valid only on common rows. MarketPulse enforces common rows everywhere.
3. **The wrong baseline.** Beating persistence is easy (+20.9% for range). Beating the strongest baseline is the real test. ML does not beat C4 on range (−1.86%).
4. **No uncertainty.** A difference without a CI can't be judged.
5. **Multiple comparisons.** Out of many slices, some will look good by chance. MarketPulse labels slice results "descriptive".
6. **Validation versus test disagreement.** If the ranking flips between validation and test, be cautious. Phase 5's range-event and range-size validation results pointed against ML (−4.68%, −0.68%); test gave +3.58% for range size and stayed negative for range events.

---

# Part IV: The MarketPulse study in depth

## Chapter 12: Overview of the study

### 12.1 In plain language

Every trading day a stock's price wanders between a high and a low. Overnight, while the exchange is shut, news can arrive, so the next morning's opening price may jump away from the previous close. People who manage risk want to know, the evening before, **how wide tomorrow's swing is likely to be**, and **how big the overnight jump might be**. They don't need to know which direction.

MarketPulse asks two questions:

1. **Can a machine-learning model, using only past prices and volumes, forecast those swings better than simple rules of thumb?** Rules of thumb include "same as today" and "the average of the last week".
2. **Does adding information about the news make those forecasts better?**

The answers on 2022–2023 data:

1. **Yes, a little**, for three of four tasks: about 3–4% smaller errors than the best simple rule chosen in advance. But one simple formula (C4) still beat the ML model on daily range.
2. **No**, for the only kind of news the data allowed: counts of headlines, which can be used only from the following evening because the data carry no time of day. Adding them changed the error by less than half a percent, inside a pre-declared "doesn't matter" margin of 2%.

The study also checked whether its probability forecasts are trustworthy (do "20% chance" days have events 20% of the time?), and how its upper bounds held up when 2022–2023 turned out much more volatile than earlier years.

### 12.2 The same story in technical terms

| Element | Content |
|---|---|
| **Problem** | Next-session forecasting of intraday range $\ln(H/L)$ and absolute overnight gap $\lvert\ln(O/C_{prev})\rvert$, as medians (q50), upper quantiles (q90) and exceedance probabilities, for large, liquid US equities |
| **Why it matters** | Range and gap are direct, interpretable measures of short-horizon price risk. A gap cannot be traded around, because the market is closed when it happens. |
| **What existing practice struggles with** | Simple volatility baselines (EWMA, HAR) are hard to beat. Claims that news improves forecasts often rest on timestamp leakage, weak baselines, or the absence of equivalence tests. (This is the motivation in the PRD and its audit; §14 gives the guide's synthesis.) |
| **Gap addressed** | A leakage-audited, pre-registered, equivalence-aware test of news value on a public dataset (FNSPID), with honest timestamp handling |
| **Proposal** | A phased protocol: point-in-time dataset → statistical baselines → market-only ML → market + news ablation → calibration and interval reliability under shift, with a single joint test unlock |
| **Demonstrates** | (i) Modest ML gains over validation-chosen baselines; (ii) no incremental value from date-lagged headline activity, bounded within ±2% for 3 of 4 tasks; (iii) adaptive conformal intervals stay near nominal coverage under a volatility shift, though not significantly better than static ones |

### 12.3 What is new, and what is not

[GUIDE INTERPRETATION] The project documents do not have a "contributions" list. Read against the field, the contributions are:

1. **An empirical answer, bounded in size.** Date-only, one-session-lagged FNSPID headline activity adds no meaningful predictive value for next-session range or gap risk. Gap size and both event tasks are equivalent within ±2%, and range size is 0.26% worse (Phase 6 gate §4). An equivalence test is what turns "no significant gain" into "no meaningful gain".
2. **A timestamp audit of FNSPID news.** 98.56% of ticker-tagged records carry a midnight placeholder rather than a time. The "UTC" label behaves inconsistently across publishers, so no record could be verified as precisely timed (`reports/NEWS_TIMESTAMP_AUDIT.md`). The audit also proves a lag rule that is safe for any timezone interpretation of the dates (§16.4).
3. **A strong-baseline ML benchmark** with dependence-aware inference. ML gains of 3.0–3.8% on three tasks, *and* the reported negative findings: C4 beats ML on range size; the simpler logistic model beats ML on range events.
4. **A reliability study under a real regime shift.** Platt helps range events and hurts gap events. Static conformal under-covers after a calm calibration period. ACI stays near 90%.
5. **Process transparency:** pre-registration, a single logged joint unlock, hash-verified predictions, and a labelled post-unlock correction (D-057) instead of a silent fix.

**What is *not* new** [ESTABLISHED]:

- every model: persistence, EWMA, HAR-type regression, logistic regression, LightGBM;
- every calibration and interval method: Platt, isotonic, split conformal, ACI;
- every statistical test: Diebold–Mariano, HAC, HLN, stationary bootstrap, Holm, TOST;
- the dataset itself (FNSPID, Dong, Fan and Peng, 2024).

The study's value lies in the *careful combination*, the *protocol*, and the *answer*.

---

## Chapter 13: Problem formulation

### 13.1 Objective

For each issue $i$ and each origin session $t$, using only information available by the cutoff, produce four **separate** forecasts about session $t+1$:

| Task | Target | Output | Primary score |
|---|---|---|---|
| T1 RANGE_CONT | $R_{i,t+1} = \ln(H_{i,t+1}/L_{i,t+1})$ | median forecast $\hat R$ (plus q90 as secondary) | MAE |
| T2 GAP_CONT | $G_{i,t+1} = \lvert\ln(O_{i,t+1}/C_{i,t})\rvert$ | median forecast $\hat G$ (plus q90) | MAE |
| T3 RANGE_EVENT | $Y^R_{i,t+1} = \mathbb{1}[R_{i,t+1} > Q^R_{i,t}]$ | probability $\hat p^R$ | Brier |
| T4 GAP_EVENT | $Y^G_{i,t+1} = \mathbb{1}[G_{i,t+1} > Q^G_{i,t}]$ | probability $\hat p^G$ | Brier |

### 13.2 Time: origin, cutoff and target

```text
         session t (origin)                       session t+1 (target)
  09:30 ───────────── 16:00     20:00 ET      09:30 ─────────────── 16:00
  open                close     CUTOFF        open                  close
                                   │            │◄─ gap: O(t+1) vs C(t)
                                   │            ◄──── range: H(t+1) / L(t+1) ────►
                      forecast made here, using only data with available_at ≤ cutoff
```

- **Origin $t$:** the last completed regular session at the cutoff.
- **Cutoff:** 20:00 America/New_York on the origin day. It is **PROVISIONAL**: PRD §5.1 proposes it, but it has never been validated against a live data feed. In UTC it is 00:00 the next day under daylight saving time, and 01:00 otherwise.
- **Target $t+1$:** the next *scheduled regular* NYSE session. Weekends, holidays and unscheduled closures are skipped by the XNYS calendar.

### 13.3 Inputs

- **Market features** at origin $t$: the 62 Phase 3 features plus `ewma_5` and `ewma_20` (§4.9).
- **Event features**, for T3 and T4 only: today's value, mean-5, mean-20 and EWMA-5 of the target series, each divided by the threshold; plus the threshold itself.
- **News features** in Phase 6 only: 13 N1 activity features (§15.7).

### 13.4 Eligibility (which rows exist)

An $(i, t)$ row is eligible when all of these hold (research plan §2; D-009):

- the issue is in the universe at $t$, by point-in-time membership;
- at least 252 valid sessions exist up to $t$, so thresholds are defined. This is applied to all four tasks, so they share one sample;
- the features are computable;
- the target session's bar is valid. A gap target is voided at the FNSPID price-vintage seams (D-033).

All models within a task are scored on **identical rows**.

### 13.5 Assumptions

| Assumption | Status | Consequence if false |
|---|---|---|
| FNSPID bars are final and correctly split-adjusted | Unverified (Phase 2 §6, §8) | Noise or bias in targets |
| The 20:00 ET cutoff is achievable in practice | PROVISIONAL | The live system could not use some inputs |
| Date-only news is safe to use from the next session's cutoff | Proven for any timezone of the date (§16.4). Unverifiable if the recorded date is *earlier* than publication. | Possible leakage, which would bias *towards* finding news value |
| FNSPID news coverage is complete within the source | Assumed (Phase 2 §8) | Missing news looks like "no news" |
| Universe drawn from FNSPID tickers is representative | Partly false: survivorship (D-014v2) | Results describe surviving, liquid firms |

### 13.6 Constraints

- **No look-ahead** (`available_at_utc ≤ cutoff_utc(t)`).
- **Range and gap separate** everywhere, including in the UI.
- **Chronological splits; the test is opened once.**
- No `security_id` feature; no news in Phase 5; the calibration partition is untouched until Phase 7.
- No new dependency without a decision-log entry, and no circumventing Application Control. This rule is why sentiment was dropped.

### 13.7 Optimisation objective

For each task and model family, choose parameters $\theta$ ("theta") to minimise expected loss on future data:

$$\min_\theta\; E\big[\,L\big(y_{i,t+1},\, f_\theta(\mathbf{x}_{i,t})\big)\big]$$

In practice this means the average loss on the training rows, with regularisation, and hyperparameters chosen by mean loss over the rolling-origin folds. $L$ is absolute error (T1, T2), squared probability error (Brier; T3, T4) or pinball at $\tau = 0.9$ (q90).

### 13.8 A worked toy example

[ILLUSTRATIVE] Prices are invented. To keep it small, the threshold here uses the last $n = 10$ sessions (so $k = \lceil 0.9 \times 10\rceil = 9$) instead of 252.

**Step 1: targets for one day.** Origin close $C_t = 50.00$. Next day: open $O_{t+1} = 50.60$, high $H_{t+1} = 51.20$, low $L_{t+1} = 49.90$.

$$R_{t+1} = \ln(51.20 / 49.90) = 0.02572 \quad (\text{display } 2.61\%)$$

$$G_{t+1} = \lvert \ln(50.60/50.00) \rvert = 0.01193 \quad (\text{display } 1.20\%)$$

If instead it had opened at 49.40, then $\ln(49.40/50.00) = -0.01207$ and $G = 0.01207$. The absolute value discards direction, by design.

**Step 2: the threshold at origin $t$.** The last 10 daily ranges up to and including $t$ were

$$0.018,\; 0.022,\; 0.015,\; 0.030,\; 0.020,\; 0.025,\; 0.019,\; 0.041,\; 0.023,\; 0.021.$$

Sorted: $0.015, 0.018, 0.019, 0.020, 0.021, 0.022, 0.023, 0.025, \mathbf{0.030}, 0.041$. The 9th smallest is $Q^R_t = 0.030$.

**Step 3: the event label.** $Y^R_{t+1} = \mathbb{1}[0.02572 > 0.030] = 0$: not an event. If the range had been 0.034, the label would be 1. If it were exactly 0.030, the label is still 0, because exceedance is **strict** and ties count as no event.

**Step 4: forecasts and scores.** Suppose a model forecast $\hat R = 0.0240$ and $\hat p^R = 0.12$:

- absolute error $= \lvert 0.02572 - 0.0240\rvert = 0.00172$;
- Brier score $= (0.12 - 0)^2 = 0.0144$.

Scores like these, averaged over about 100,000 test rows, fill the results tables.

---

## Chapter 14: Related work and existing approaches

> **Scope.** The MarketPulse documents contain no literature review. The PRD cites only three references: FNSPID, its GitHub repository, and Takham et al. (2026). This chapter is the guide's synthesis [GUIDE INTERPRETATION] of the established work the methods come from, so you can place the study. Citations are to well-known sources; Chapter 27 and the References say where to read them.

### 14.1 Forecasting volatility from price ranges

**Original purpose.** Volatility, how much a price fluctuates, is central to risk management and option pricing.

**Range-based estimators** [ESTABLISHED]. Parkinson (1980) showed that the daily high–low range carries much more information about volatility than the close-to-close return alone. Under a random-walk model, the expected squared log range is proportional to the variance. This is why $\ln(H/L)$ is a natural risk target.

**Volatility clustering** [ESTABLISHED]. Large moves follow large moves. Engle's (1982) ARCH model and Bollerslev's (1986) GARCH model formalised this: today's variance depends on yesterday's squared shock and yesterday's variance. EWMA (RiskMetrics) is a special case of this idea with fixed weights.

**HAR** [ESTABLISHED]. Corsi (2009) showed that a simple linear regression of tomorrow's (realised) volatility on its daily, weekly and monthly averages captures long memory well. It is a stubborn benchmark.

**Strengths.** Simple, robust, interpretable, hard to beat.

**Weaknesses.** Linear structure; they use only the series' own history.

**Relevance.** MarketPulse's C3 (EWMA) and C4 (HAR-inspired) baselines come from here. That C4 beats the ML model on range size fits this literature's experience that HAR-type models are hard to beat.

### 14.2 Overnight gaps

[ESTABLISHED, general] The overnight return reflects information that arrives while the exchange is closed. Many companies release earnings and other announcements outside regular hours, so gaps are where news *should* matter most.

[PROJECT DESIGN] MarketPulse treats the gap as its own target, never merged with range. Its gap event threshold and models mirror those for range.

### 14.3 News and markets

[ESTABLISHED, general] A large finance literature relates news coverage and text to subsequent returns, volume and volatility. A widely cited example is Tetlock (2007), which linked the tone of a daily *Wall Street Journal* column to subsequent market prices and trading volume. Later work used dictionaries, machine learning and language models such as FinBERT (Araci, 2019) to extract sentiment.

**Weaknesses this project worries about** (PRD; research plan §13; the FNSPID audit):

- **timestamp precision:** a date is not a time;
- **look-ahead:** using a story that appeared after the forecast moment;
- **weak baselines:** beating persistence is easy;
- **reading "no significant difference" as "no effect".**

**Relevance.** These motivate the date-lag rule, the strong-baseline rule, and the equivalence test.

### 14.4 FNSPID

Dong, Fan and Peng (2024) released **FNSPID** (Financial News and Stock Price Integration Dataset), combining stock prices with millions of news records.

[PROJECT RESULT] MarketPulse's audit checked the documentation against the files (`reports/FNSPID_AUDIT_REPORT.md` §2):

- The "15.7 million" news-record claim matches the nasdaq file (15,549,299 rows). That file contains every row of the other news file, so **the two must never be combined**.
- 98.6% of ticker-tagged records are date-only.
- The symbol count is 8,553 in news, not the documented 4,775.

**Relevance.** FNSPID is free and large, but it is not time-aligned in the sense a same-evening forecaster needs. This single fact shapes the whole news experiment.

### 14.5 Takham et al. (2026)

Cited by the PRD and the audit (`docs/planning/01_PRD_AUDIT.md` §0). Its relevance, as the audit records it, is that **a negative result needs a separate equivalence assessment, not only a non-significant difference**. MarketPulse adopts this through D-017 and TOST.

### 14.6 Gradient boosting for tabular prediction

[ESTABLISHED] Friedman (2001) introduced gradient boosting. XGBoost (Chen and Guestrin, 2016) and LightGBM (Ke et al., 2017) made it fast and popular, and boosted trees are a common strong choice for tabular data.

- **Strengths:** nonlinearity, interactions, robustness.
- **Weaknesses:** limited extrapolation; raw probabilities may need calibration.
- **Relevance:** M2.

### 14.7 Comparing forecasts statistically

[ESTABLISHED] Diebold and Mariano (1995) proposed testing whether two forecasts have equal expected loss, using the time series of loss differences with an autocorrelation-robust variance (Newey and West, 1987). Harvey, Leybourne and Newbold (1997) added a small-sample correction. The stationary bootstrap (Politis and Romano, 1994) gives dependence-aware confidence intervals. Holm (1979) controls the family-wise error across several tests. Schuirmann (1987) formalised TOST equivalence testing.

**Relevance.** This is MarketPulse's entire inference stack (D-016).

### 14.8 Calibration and conformal prediction

[ESTABLISHED]

- Platt (1999) and Zadrozny and Elkan (2002) introduced the two standard post-hoc calibrators.
- Niculescu-Mizil and Caruana (2005) showed that boosted trees often need calibration.
- Vovk, Gammerman and Shafer (2005) developed conformal prediction.
- Gibbs and Candès (2021) adapted it to distribution shift (ACI).
- Brier (1950) and Murphy (1973) gave the probability score and its decomposition.

**Relevance:** Phase 7.

### 14.9 How MarketPulse differs from typical practice

[GUIDE INTERPRETATION]

| Typical practice in news-and-forecasting studies | MarketPulse |
|---|---|
| Random or loosely chronological splits | Strict chronological partitions with embargo; one sealed test window |
| News timestamps taken at face value | A timestamp audit; date-only news lagged one session; verified-time news declared NO-GO rather than assumed |
| Compared with weak baselines | Compared with the strongest *validation-selected* baseline. The test-best baseline (C4) is reported too. |
| "Not significant" read as "no effect" | Equivalence margin and TOST, with a pre-declared precision rule (D-046) on when equivalence is even attainable |
| i.i.d. standard errors | Per-date averaging, HAC variance, HLN correction, block bootstrap, Holm |
| Tuning until results look good | Pre-registration; single joint unlock; post-unlock changes labelled |

---

## Chapter 15: The methodology, end to end

### 15.1 The whole pipeline

```mermaid
flowchart TB
    P1["Phase 1: data feasibility<br/>FNSPID audit, timestamp audit, licence review"] --> P2
    P2["Phase 2: canonical tables<br/>validated daily bars, reason codes, universe v2 (413 issues)"] --> P3
    P3["Phase 3: point-in-time dataset<br/>62 market features, targets, thresholds, event labels,<br/>news assigned by available_at; leakage audit 24/24"] --> P4
    P4["Phase 4: statistical baselines<br/>C0-C4, E0, E1; reference = lowest VALIDATION loss"] --> P5
    P5["Phase 5: market-only ML<br/>M1, M2 on F1/F2; rolling-origin selection; freeze"] --> P6
    P6["Phase 6: news ablation<br/>A market-only vs B news-only vs C market+news; freeze"] --> P7
    P7["Phase 7: reliability layers<br/>Platt, isotonic, conformal fitted on calibration partition; freeze"] --> U
    U{{"Joint test unlock, once<br/>2026-12-25 10:56:13Z (D-052)"}} --> E["Evaluate Phases 5, 6, 7 on 2022-2023"]
    E --> R["Gate decisions and final report"]
```

The sections below take each component in order. For each, they answer: what it is, why it is necessary, how it works, the maths it uses, how it interacts with the rest, and what would happen without it.

### 15.2 Data feasibility (Phase 1)

**What.** Before building anything, check whether the data can answer the question at all.

**Why.** Many news-and-markets studies silently assume precise timestamps. If they are wrong, every downstream result is contaminated.

**How.**

- Each news record is classified by timestamp quality (`docs/planning/04_DATA_FEASIBILITY_PLAN.md`):
  - **Class A**, verified point-in-time;
  - **Class B**, date-level, usable only with a lag;
  - **Class C**, unverified, audit only.
- Clock times were tested against daylight-saving behaviour (the "DST signature").
- External verification was attempted. Publisher pages returned HTTP 403, and the block was respected, not circumvented.

**Result.**

- [PROJECT RESULT] 98.56% of ticker-tagged records are midnight placeholders, so **0 records qualify as Class A**.
- The "UTC" label behaves like local time for the bulk of records and like true UTC for some Benzinga strata.
- The date-only lag rule was proven safe (§16.4).

**Without it.** Researchers might have treated midnight timestamps as real times. At a 20:00 ET cutoff during daylight saving time, "00:00 UTC" falls *exactly* on the cutoff boundary, so a day's news could have slipped into that evening's forecast: a leak in favour of news.

### 15.3 Canonical tables (Phase 2)

**What.** Clean, validated, point-in-time tables of daily bars and news, and the universe.

**How.**

- Each bar is checked: on-calendar, no conflicting duplicates, positive prices, OHLC consistent, volume above zero, not a stale repeat, adjustment verified.
- A failure gets a **reason code**; nothing is silently dropped or overwritten.
- FNSPID's two price download vintages are spliced. The gap target is voided across the three seam dates where the adjustment basis changes (D-033).
- **Universe v2** (D-014v2): for each year 2010–2023, the 200 issues with the highest median daily dollar volume (close × volume) over the prior 252 valid sessions. US operating companies only, using an SEC-based deny-list. That gives 413 distinct issues.

**Without it.** Bad bars (high below low, zero volume) would create absurd targets. A universe chosen with hindsight would add survivorship bias.

### 15.4 The point-in-time dataset (Phase 3)

**What.** For every (issue, origin) pair: features, targets, thresholds and event labels, plus news features per timestamp variant.

**How.**

1. **Market features** (§4.9) use only sessions up to and including $t$.
2. **Targets** follow Eqs. 1–2 (§16.1–16.2).
3. **Thresholds** follow Eq. 4: the previous 252 valid sessions, ending at $t$.
4. **News assignment:** each article gets `available_at`. For date-only records this is the cutoff of the first session strictly after its date. Its `eligible_origin_session` is the first origin whose cutoff is at or after `available_at`.
5. **Views:** one dataset per task × configuration, e.g. `range_continuous/market_only.parquet`.
6. **Leakage audit:** truncation and poisoning tests on synthetic fixtures and on 12 real issues (§4.10).

**Interaction.** Every later phase reads these views. No later phase recomputes a feature from raw data.

**Without it.** Each model would compute features its own way, and a single look-ahead bug would invalidate everything.

### 15.5 Statistical baselines and the reference rule (Phase 4)

**What.** Compute C0–C4, E0 and E1 for all tasks, then pick each task's **primary reference** by the **lowest validation loss**.

**Why.** "ML is better" means nothing without a strong comparison. Picking the reference on validation, not test, keeps the comparison fair.

**Result** [PROJECT RESULT] (v2 note §3):

| Task | Reference | Validation loss |
|---|---|---|
| RANGE_CONT | C3 EWMA-5 | MAE 0.00892 (C4: 0.00897) |
| GAP_CONT | C2 median-20 | MAE 0.00690 |
| RANGE_EVENT | E1 logistic | Brier 0.0687 |
| GAP_EVENT | E1 logistic | Brier 0.1220 |

**Without it.** Comparing ML only with persistence would make ML look about 20–30% better (Phase 5 gate §5), a misleading headline.

### 15.6 Market-only ML (Phase 5)

**Steps.**

1. **Feature sets.** F1: 17 HAR-style features. F2: 64 market features. Events add 5 threshold-relative features.
2. **Candidates.** M1 (ridge or L2 logistic, on F1 and F2) and M2 (LightGBM on F2, 12 random configurations per task).
3. **Selection.** Rolling-origin folds Y2015–Y2018 plus the VAL fold (§6.9). The lowest mean loss wins; ties are broken by VAL-fold loss. **Result: M2_F2 for all four tasks.**
4. **Final fit.** Refit the selected configuration on all of train. The number of rounds is the median of the folds' early-stopped best iterations.
5. **q90.** The same M2 configuration with the quantile objective at α = 0.9; rounds by early stopping on validation.
6. **Freeze.** Predict validation and test. Store the prediction hashes in `reports/phase5/freeze.json`. Test labels stay blanked by `load_view(reveal_test=False)`.

**Without the rolling folds.** Selection would rest on the validation period alone, which is dominated by the 2020 crash.

**Without the freeze.** Nothing would stop predictions from being regenerated after seeing test results.

### 15.7 The news ablation (Phase 6)

**What.** Three configurations, identical except for their features:

| Configuration | Features | Learner |
|---|---|---|
| **A** market-only | The frozen Phase 5 model's features | The frozen Phase 5 model, refitted. It reproduced Phase 5 exactly (max difference 0.0). |
| **B** news + calendar | 13 N1 features + target weekday, target month, early-close flag, hours from cutoff to the next open. No price history, no `security_id`. | A's family, hyperparameters and rounds |
| **C** market + news | A's features ∪ N1 | A's family, hyperparameters and rounds |

**The 13 N1 features** (`date_only_lagged` variant, `news_dlag_*`):

- for windows of 1, 5 and 20 sessions: article count, distinct duplicate groups and distinct publishers (9 features);
- hours since the last article (20-session window);
- the activity ratio: 1-session count ÷ its mean over the previous 20 origins;
- has-news indicators for the 1- and 5-session windows.

**Why reuse A's hyperparameters?** So the *only* difference between A and C is the news columns (ceteris paribus). The cost: C is not tuned for news. A news-specific tuning is listed as a future experiment (`phase6_v2`).

**Primary tests.** P1–P4 compare C with A on the four tasks, Holm-corrected, with TOST at δ = 2%.

**Without B.** We would not know whether news carries any signal at all on its own. (It carries little: B is 7–73% worse than A.)

### 15.8 Reliability layers (Phase 7)

**What.** Post-processing fitted on the calibration partition only:

- for event probabilities: static Platt (primary), static isotonic, and online Platt;
- for q90 bounds: a static split-conformal offset, and ACI.

**Hypotheses.**

- **H5:** online vs static. Brier for events; absolute coverage error for q90.
- **H4:** calibration slope and intercept in the high-volatility regime vs the others.

Each family has 4 tests with Holm correction and no equivalence claims.

**Regimes** (D-027). For each origin date, take the cross-sectional median across stocks of `range_log_mean_20`. Split it into terciles with cut-points computed on **train dates only** and frozen: 0.01737 and 0.02069.

**Shift analysis.** Feature PSI and Wasserstein distance; monthly target drift; rolling error drift; calibration drift; news-coverage drift; CUSUM change detection.

**Without it.** You would not know whether "20% chance" means 20%, or whether a "90% bound" covers 90% in a volatile year.

### 15.9 The test lock and the single joint unlock

```mermaid
sequenceDiagram
    participant Dev as Modelling code
    participant FW as Label firewall
    participant Log as test_access_log.jsonl
    participant Ev as Evaluators (P5, P6, P7)
    Dev->>FW: load_view(reveal_test=False)
    FW-->>Dev: test labels = null
    Note over Dev: select, fit, freeze P5, P6, P7<br/>(pre-registrations + freeze files committed)
    Dev->>Log: unlock_test.py: clean tree? all frozen? no prior unlock?
    Log-->>Log: append 3 entries (one per phase), 2026-12-25T10:56:13Z
    Ev->>Log: entry exists?
    Ev->>Ev: verify predictions match frozen hashes
    Ev->>FW: reveal test labels
    Ev-->>Dev: metrics, tests, verdicts (committed)
```

**Why jointly?** If Phase 5's test results were visible before Phase 6 was frozen, Phase 6's design could be nudged by them. One joint unlock prevents any phase from reacting to another phase's test results (D-052).

### 15.10 Pseudocode for the strictly online evaluation

This is how online Platt and ACI walk through the test period without seeing the future. It is simplified from `src/marketpulse/evaluation/calibration.py` and `intervals.py`.

```text
# ---- Online Platt (H5, events) ----
fit ← Platt fitted on calibration rows
for each test origin t, in date order (index j = 0, 1, 2, ...):
    if j is a multiple of 21:
        known ← test rows whose TARGET session ≤ t      # outcomes already observed at cutoff(t)
        fit   ← Platt fitted on (calibration rows ∪ known)
    p_cal[rows with origin t] ← σ(fit.a + fit.b · logit(p_raw))

# ---- ACI (H5, q90 bounds) ----
α_t ← 0.10
for each test origin t, in date order:
    S   ← scores (y − q90_raw) with target session ≤ t, from the last 252 target sessions
          (calibration scores first, test scores as they become known)
    adj ← quantile of S at level clip(1 − α_t, 0, 1)
    bound[rows with origin t] ← q90_raw + adj
    err ← share of origin-t rows with y > bound          # revealed after session t+1
    α_t ← α_t + 0.005 · (0.10 − err)
```

The key line in both loops is "target session ≤ t". At the cutoff of origin $t$, only outcomes of sessions up to $t$ are known.

### 15.11 Component summary: what if it were removed?

| Component | If removed or changed |
|---|---|
| Date-only lag rule | Likely leakage in favour of news. The null result could not be trusted, and a positive result even less. |
| Strict ">" for events | Ties would count as events. Ties occur because prices move in discrete ticks, so the prevalence could creep above the ~10% design rate. |
| 252-session minimum history | Thresholds would be noisy for new listings; rows would differ across tasks. |
| Chronological partitions + embargo | Inflated scores from neighbouring-day information |
| Validation-chosen reference | Test-informed choice of competitor (choosing C4 *after* seeing test would be cheating) |
| Per-date averaging before tests | Thousands of correlated rows treated as independent, so p-values far too small |
| HAC variance + HLN | Over-confident p-values under autocorrelation |
| Holm | Inflated chance of at least one false "improvement" across 4 tasks |
| TOST + D-046 | "Not significant" would be misread as "no effect"; or equivalence claimed with too little precision |
| Calibration partition | Calibrators fitted on train (in-sample, overconfident) or on test (leakage) |
| Single joint unlock | Results could be tuned to the test window, consciously or not |

---

## Chapter 16: Mathematical deep dive

> **About equation numbers.** The MarketPulse documents do not number their equations. The numbers (Eq. 1, Eq. 2, …) are this guide's own; each equation cites where it is defined. Derivations marked **[GUIDE DERIVATION]** are the guide's, not the project's. They explain why a formula works; they do not change what was computed.

---

### 16.1 Eq. 1: the intraday range target

$$R_{i,t} = \ln\!\left(\frac{H_{i,t}}{L_{i,t}}\right) \tag{1}$$

**Source.** PRD audit §10; Phase 3 data dictionary §2 (`y_range_log`; at the origin, `intraday_log_range`).

**Symbols.** $H_{i,t}$ and $L_{i,t}$ are the highest and lowest traded prices of issue $i$ in regular session $t$. They are split-adjusted, but the ratio is unaffected by any adjustment factor (D-006).

**Prerequisites.** Logarithms (§5.A).

**Intuition.** How far apart the day's extremes were, in proportional terms. Because $H \ge L$, $R \ge 0$. $R = 0$ only if the price never moved (MarketPulse flags such bars as `origin_high_eq_low`).

**Why this form.**

- A ratio removes the price level.
- The log makes it symmetric and roughly equal to a percentage for small moves.
- It is closely tied to volatility (Parkinson, 1980; §14.1).

**Example.** $H = 102$, $L = 99$ gives $R = 0.02985$ (§5.A).

**Changing the variables.** If both $H$ and $L$ double (a 2:1 split adjustment), $R$ is unchanged. If $H$ rises while $L$ stays fixed, $R$ grows like $\ln H$: quickly at first, then more slowly.

**Role.** The target of T1; its threshold version defines T3. Its trailing statistics are the most important features.

---

### 16.2 Eqs. 2–3: the overnight gap target and the display transform

$$G_{i,t} = \left\lvert \ln\!\left(\frac{O_{i,t}}{C_{i,t-1}}\right) \right\rvert \tag{2}$$

$$\text{display}(x) = 100\cdot\left(e^{x} - 1\right)\ \% \tag{3}$$

**Source.** PRD audit §10. The signed version $g_{i,t} = \ln(O_{i,t}/C_{i,t-1})$ is kept for analysis only.

**Symbols.** $O_{i,t}$ is session $t$'s opening price; $C_{i,t-1}$ is the previous valid session's close. Prices are split-adjusted but **not** dividend-adjusted, because the drop on an ex-dividend date is a real move that holders experience (D-006).

**Intuition.** The size of the jump between yesterday's close and today's open, in log terms, regardless of direction.

**Why absolute value.** The project forecasts risk, not direction. An up-gap and a down-gap of the same size count equally.

**Validity.** The gap is undefined if the previous session is missing or invalid, or across a vintage seam (`gap_basis_break`, D-033).

**Example.** $C_{t-1} = 50.00$ and $O_t = 50.60$ give $G = 0.01193$; display $100(e^{0.01193} - 1) = 1.20\%$.

**Why Eq. 3?** It turns a log quantity back into the plain percentage a person expects: since $e^{\ln(H/L)} = H/L$, Eq. 3 gives $100(H/L - 1)$, the percentage by which the high exceeds the low. For gaps, Eq. 3 applied to $G$ gives the percentage size of an up-gap of that magnitude. (A down-gap of the same log size is slightly smaller in plain percent: $1 - e^{-G}$.)

---

### 16.3 Eqs. 4–5: the event threshold and the event label

$$Q^R_{i,t} = R_{(k)} \text{ over } \{R_{i,s}\}_{s \in \mathcal{S}_{252}(i,t)}, \qquad k = \lceil 0.9\cdot 252\rceil = 227 \tag{4}$$

$$Y^R_{i,t+1} = \mathbb{1}\!\left[R_{i,t+1} > Q^R_{i,t}\right] \tag{5}$$

**Source.** PRD audit §10; Phase 3 data dictionary §3 (policy `p90_order_statistic`); FINAL_REPORT §2.

**Symbols.**

- $\mathcal{S}_{252}(i,t)$ is the set of the 252 most recent **valid** sessions $s \le t$ of issue $i$.
- $R_{(k)}$ is the $k$-th smallest value in that set.
- $\mathbb{1}[\cdot]$ is the indicator function.
- The gap versions $Q^G$ and $Y^G$ are identical, with $G$ in place of $R$.

**Rules.**

- If fewer than 252 valid sessions exist, the threshold is **null** and the row is ineligible.
- Exceedance is **strict**: ties give 0.
- If the target is null, the label is null.

**Intuition.** "Unusual" is defined **relative to the stock's own past year**. A 3% range is a non-event for a volatile biotech stock and a big event for a utility.

**Why an order statistic, not an interpolated percentile?** An order statistic is an actual observed value. It is exactly reproducible, with no interpolation convention to disagree about. (The *features* named `range_log_p90_*` do use linear interpolation. The threshold deliberately does not.)

**[GUIDE DERIVATION] Why about 10% of days should be events.** Suppose the 252 past values and tomorrow's value are exchangeable and continuous (no ties): any ordering is equally likely. Then tomorrow's rank among all 253 values is equally likely to be any of $1, \dots, 253$. Tomorrow exceeds the 227th smallest past value exactly when its rank is 228 or higher. That covers $253 - 227 = 26$ ranks out of 253:

$$P(Y = 1) = \frac{26}{253} \approx 0.1028.$$

[PROJECT RESULT] The training-period prevalence was 10.5%, close to this benchmark. In the calm calibration period it was 4.5%, and in the test period 10.6% (Phase 7 gate §6). Departures from 10.3% are themselves a measure of regime change.

**What changes if $n$ shrinks?** A 60-day threshold would react faster to regime change but be noisier. Research plan §7 lists the 60-session threshold and a 95th-percentile event as possible secondary analyses; they were not run.

---

### 16.4 Eq. 6: when a date-only news record becomes usable

$$\texttt{available\_at} = \operatorname{cutoff}\big(\text{first XNYS session strictly after } D\big) \tag{6}$$

**Source.** Phase 3 data dictionary §5 (Availability); D-039; `reports/NEWS_TIMESTAMP_AUDIT.md` §3.

**Symbols.** $D$ is the calendar date recorded on the news item; its timezone $Z$ is unknown.

**The proof that it never leaks** (from the audit, restated):

1. Let $P$ be the true publication instant. Whatever timezone the date was recorded in, $P$ is no later than the end of day $D$ in that zone.
2. Real timezones have UTC offsets between −12 h and +14 h. The latest possible "end of day $D$" is in the −12 h zone, at $D{+}1$ 12:00 UTC, which is $D{+}1$ 08:00 ET in summer (07:00 in winter).
3. The record becomes usable at the cutoff of the first session strictly after $D$. That is at least $D{+}1$ 20:00 ET.
4. $20{:}00 > 08{:}00$, so the record is usable only after it could possibly have been published, **for every timezone interpretation**. ∎

**Residual risk.** If the recorded date is *earlier* than real publication (a date-of-event rather than date-of-publication), the proof fails. That can't be tested, because publisher pages returned 403.

**Cost.** News from the morning of day $t$ can't be used for the forecast made on the evening of day $t$; it waits a full session. This is why the news test is a test of *stale* news.

---

### 16.5 Eq. 7: rolling statistics and the EWMA

$$s_0 = x_0, \qquad s_k = (1-\alpha)\,s_{k-1} + \alpha\,x_k, \qquad \alpha = \frac{2}{\text{span} + 1} \tag{7}$$

**Source.** `configs/baselines/baselines_v1.yaml` (C3); Phase 5 F1 and F2 recompute `ewma_5` and `ewma_20` point-in-time.

**[GUIDE DERIVATION] Unrolling the recursion.** Substituting repeatedly:

$$s_k = \alpha\sum_{j=0}^{k-1}(1-\alpha)^j x_{k-j} + (1-\alpha)^k x_0.$$

The weight on a value $j$ days old is $\alpha(1-\alpha)^j$, a **geometric** decay. For span 5 ($\alpha = 1/3$), the weights on today, yesterday and the days before are 0.333, 0.222, 0.148, 0.099, 0.066, …. The weights sum to 1 in the limit. The weighted average age of the information (the "centre of mass") is $(1-\alpha)/\alpha = (\text{span}-1)/2$: 2 days for span 5 and 9.5 days for span 20.

**Why "span".** It makes the EWMA comparable to a simple moving average of about the same length.

**Rolling mean, median, std, max and p90** over windows $w \in \{5, 20, 60, 252\}$ are the standard definitions over the last $w$ valid sessions, null if fewer than $w$ exist (Phase 3 data dictionary §4).

---

### 16.6 Eqs. 8–9: the HAR-inspired regression C4

$$z_{t} = \ln(y_t + \varepsilon), \qquad z_{t+1} = \beta_0 + \beta_1 z_t + \beta_2 \bar z^{(5)}_t + \beta_3 \bar z^{(22)}_t + e_{t+1} \tag{8}$$

$$\hat y^{\text{median}}_{t+1} = \max\!\big(0,\; e^{\hat z_{t+1}} - \varepsilon\big), \qquad \hat y^{\text{smear}}_{t+1} = \max\!\Big(0,\; e^{\hat z_{t+1}}\cdot\tfrac{1}{n}\textstyle\sum_k e^{\hat e_k} - \varepsilon\Big) \tag{9}$$

**Source.** `configs/baselines/baselines_v1.yaml` (C4); Phase 4 gate §5.

**Symbols.**

- $\bar z^{(5)}_t$ and $\bar z^{(22)}_t$ are the means of $z$ over the last 5 and 22 valid observations up to $t$.
- $\varepsilon = 0.5 \times$ the smallest positive training value of $y$.
- $\hat e_k$ are the training residuals.
- $n$ is the number of training rows.

**Estimation.** Pooled ordinary least squares, $\hat{\boldsymbol\beta} = (X^\top X)^{-1}X^\top\mathbf z$, fitted once on training rows.

**[GUIDE DERIVATION] Why the median retransform suits MAE.** Medians pass through increasing functions: if $m$ is the median of $z$, then $e^m - \varepsilon$ is the median of $y$, because $y = e^z - \varepsilon$ is increasing in $z$. If the regression's error $e$ has median zero, then $e^{\hat z} - \varepsilon$ estimates the conditional median of $y$, which is exactly what absolute-error scoring rewards. Means do *not* pass through $e^{(\cdot)}$, so a mean forecast needs the extra smearing factor (Duan, 1983).

**When smearing goes wrong.** With heavy-tailed residuals, $\frac1n\sum e^{\hat e_k}$ is dominated by a few large residuals. [PROJECT RESULT] On the gap target (v1) the smearing factor was 2.83 with residual SD 1.65, which nearly triples every forecast. That explains why the smearing variant is worse than persistence on v2 gaps.

---

### 16.7 Eq. 10: the smoothed base rate E0

$$\hat p = \frac{k + a}{n + a + b}, \qquad a = 1,\; b = 9 \tag{10}$$

**Source.** `configs/baselines/baselines_v1.yaml` (E0, `smoothed: {alpha: 1.0, beta: 9.0}`).

**Symbols.** $k$ is the number of events among the $n$ prior labels (at most 252) whose target session is at or before the origin.

**[GUIDE DERIVATION] Where it comes from.** Treat the unknown event rate $\pi$ as uncertain, with a **Beta**$(a,b)$ prior distribution, whose mean is $a/(a+b) = 0.10$. After observing $k$ events in $n$ Bernoulli trials, Bayes' theorem gives a Beta$(a + k,\, b + n - k)$ posterior. Its mean is Eq. 10. The prior behaves like $a + b = 10$ imaginary past days containing one event.

**Examples.** $n = 0$: $\hat p = 0.10$. $n = 252$, $k = 30$: $\hat p = 31/262 = 0.118$. $n = 5$, $k = 0$: $\hat p = 1/15 = 0.067$, pulled towards 0.10 rather than to an implausible 0.

---

### 16.8 Eqs. 11–12: L2-penalised logistic regression (E1, M1 events)

$$\hat p_k = \sigma\!\left(\beta_0 + \boldsymbol\beta^\top \mathbf{x}_k\right), \qquad \sigma(u) = \frac{1}{1+e^{-u}} \tag{11}$$

$$\min_{\beta_0,\boldsymbol\beta}\; -\sum_{k}\Big[y_k\ln\hat p_k + (1-y_k)\ln(1-\hat p_k)\Big] + \frac{1}{2C}\lVert\boldsymbol\beta\rVert_2^2 \tag{12}$$

**Source.** `configs/baselines/baselines_v1.yaml` (E1: `l2_C: 1.0`, IRLS); Phase 5 spec §14 (M1 event, λ grid on the mean-loss scale).

**Symbols.**

- $\mathbf x_k$ is the standardised feature vector of row $k$.
- $C$ is the inverse penalty strength: a smaller $C$ means stronger shrinkage.
- The intercept is not penalised.

**[GUIDE DERIVATION] The Newton (IRLS) step.** Write $X$ for the design matrix with a column of ones, and $\mathbf p$ for the predictions.

- The gradient of Eq. 12 is $X^\top(\mathbf p - \mathbf y) + \tfrac{1}{C}\boldsymbol\beta$, with the penalty part zero for the intercept.
- The Hessian is $X^\top W X + \tfrac1C I$, where $W$ is diagonal with entries $p_k(1-p_k)$.
- Newton updates $\boldsymbol\beta \leftarrow \boldsymbol\beta - H^{-1}\nabla$.

Because the objective is convex (bowl-shaped), this converges to the unique minimum, in 7 iterations for E1.

**Scale note.** E1 is written here with the summed log-likelihood, as in its config. M1's logistic variant uses the *mean* log loss plus $\lambda\lVert\boldsymbol\beta\rVert^2$ (Phase 5 spec §14). The two are equivalent up to how the penalty strength is scaled.

**Why the penalty.** Without it, a feature that perfectly separates events from non-events would push its coefficient to infinity ("separation"). The config guards against this with `separation_coef_abs_limit: 30`.

---

### 16.9 Eq. 13: ridge regression on the log target (M1 continuous)

$$\hat{\boldsymbol\beta} = \arg\min_{\boldsymbol\beta}\; \frac1n\sum_k \big(z_k - \beta_0 - \boldsymbol\beta^\top\mathbf x_k\big)^2 + \lambda\lVert\boldsymbol\beta\rVert^2_2, \qquad z_k = \ln(y_k + \varepsilon) \tag{13}$$

**Source.** Phase 5 spec §14, amendment 7. $\varepsilon$ is the 1st percentile of positive fit-row targets; $\lambda \in \{10^{-4}, 10^{-3}, 10^{-2}, 10^{-1}, 1\}$; median retransform as in Eq. 9.

**Closed form.** With centred data, $\hat{\boldsymbol\beta} = (X^\top X + n\lambda I)^{-1}X^\top \mathbf z$.

**[PROJECT RESULT] Failure mode** (D-056). On the GAP_CONT fold Y2017, standardised features fell far outside their fitted range. The linear predictor $\hat z$ became huge, and $e^{\hat z}$ overflowed to losses of 1e82–1e291. A bounded predictor (clipping $\hat z$ or the features) is the proposed fix for any `phase5_v2`.

---

### 16.10 Eq. 14: the pinball (quantile) loss

$$\rho_\tau(u) = \max\big(\tau u,\; (\tau - 1)u\big), \qquad u = y - \hat q \tag{14}$$

**Source.** `src/marketpulse/evaluation/intervals.py` (`pinball`); research plan §1.

**Symbols.** $y$ is the outcome, $\hat q$ the forecast quantile and $\tau \in (0,1)$ the target quantile level.

**Breaking it down.**

- If $y > \hat q$ (under-forecast), $u > 0$ and the loss is $\tau u$.
- If $y < \hat q$ (over-forecast), $u < 0$ and the loss is $(1-\tau)\lvert u\rvert$.

At $\tau = 0.9$, an under-forecast costs **nine times** as much per unit as an over-forecast. That pushes the forecast up until only about 10% of outcomes exceed it.

**[GUIDE DERIVATION] At $\tau = 0.5$ it is half the absolute error.** $\rho_{0.5}(u) = \max(0.5u, -0.5u) = 0.5\lvert u\rvert$. So the mean pinball loss at 0.5 is MAE/2. [PROJECT RESULT] Phase 6's losses (e.g. 0.004640 for model A on range) are exactly half Phase 5's MAE for the same model (0.009281).

**[GUIDE DERIVATION] Why the $\tau$-quantile minimises it.** For a constant forecast $q$ and many outcomes, the slope of $\sum_k \rho_\tau(y_k - q)$ with respect to $q$ is

$$-\tau\cdot\#\{y_k > q\} + (1-\tau)\cdot\#\{y_k < q\}.$$

Setting it to zero gives $\#\{y_k < q\}/n = \tau$: a fraction $\tau$ of outcomes lie below $q$.

**Example** [ILLUSTRATIVE], with $\hat q = 0.025$ and $\tau = 0.9$:

| $y$ | $u$ | Pinball loss |
|---:|---:|---:|
| 0.030 (forecast too low) | +0.005 | $0.9 \times 0.005 = 0.0045$ |
| 0.020 (forecast too high) | −0.005 | $0.1 \times 0.005 = 0.0005$ |

---

### 16.11 Eq. 15: the Brier score

$$\text{Brier} = \frac1n\sum_k (\hat p_k - y_k)^2 \tag{15}$$

**Source.** Brier (1950); `src/marketpulse/baselines/metrics.py`; the primary event loss (D-016).

**Range.** 0 (perfect) to 1 (confidently wrong every time). Always predicting the base rate $\pi$ scores $\pi(1-\pi)$; at $\pi = 0.106$ that is 0.0948.

**[GUIDE DERIVATION] Why it is "proper".** If the true probability is $\pi$ and you forecast $p$, the expected Brier score is

$$E[(p - Y)^2] = p^2 - 2p\pi + \pi = (p-\pi)^2 + \pi(1-\pi).$$

This is smallest at $p = \pi$: honesty is the best policy. A **proper scoring rule** is one with this property, so forecasters can't gain by shading their probabilities.

**Example** [ILLUSTRATIVE]:

| $\hat p$ | $y$ | Brier |
|---:|---:|---:|
| 0.2 | 1 | 0.64 |
| 0.2 | 0 | 0.04 |
| 0.9 | 1 | 0.01 |
| 0.9 | 0 | 0.81 |

---

### 16.12 Eq. 16: log loss

$$\text{LogLoss} = -\frac1n\sum_k\Big[y_k\ln\hat p_k + (1-y_k)\ln(1-\hat p_k)\Big] \tag{16}$$

**Source.** Secondary event metric; probabilities are clipped to $[10^{-15}, 1-10^{-15}]$ (`log_loss_clip`).

**Contrast with Brier**, on the same four cases: 1.609, 0.223, 0.105, **2.303**. Log loss punishes confident mistakes far more harshly; a forecast of 0 for an event that happens costs infinity. It is also proper. It is the cross-entropy of §5.F.

---

### 16.13 Eqs. 17–18: the per-date loss differential and relative improvement

$$d_t = \frac{1}{n_t}\sum_{i \in \mathcal{I}_t}\Big[L_{\text{ref}}(i,t) - L_{\text{model}}(i,t)\Big] \tag{17}$$

$$\Delta_{\text{rel}} = \frac{\bar d}{\bar L_{\text{ref}}}, \qquad \bar d = \frac1T\sum_{t=1}^{T} d_t \tag{18}$$

**Source.** Research plan §7; Phase 5 pre-registration (`d_t = mean_i [L_ref − L_ML]`, positive means ML is better); `src/marketpulse/baselines/compare.py` (`paired_daily_diff`); `src/marketpulse/ml/phase5.py` (`rel_improvement = d.mean() / ref_loss`).

**Symbols.**

- $\mathcal I_t$ is the set of issues with a forecast from *both* models for target date $t$ (common rows), and $n_t$ is its size.
- $T$ is the number of dates (500 in test).
- $\bar L_{\text{ref}}$ is the reference's mean loss over the common rows.
- $L$ is the absolute error (size tasks) or the squared probability error (event tasks).

**Why average within a date first.** On a turbulent day every stock's error is large, and the stocks move together. Treating 200 stocks on one day as 200 independent pieces of evidence would massively overstate certainty. Collapsing each day to one number $d_t$ leaves a single time series of 500 values, whose remaining dependence (day to day) is handled next.

**[PROJECT RESULT] Example.** For RANGE_CONT, $\bar d = 0.000344$ and $\bar L_{\text{ref}} = 0.009625$, so $\Delta_{\text{rel}} = 0.0358 = +3.58\%$ (`primary_comparisons.csv`).

**Phase 6 sign convention.** $(L_A - L_C)/L_A$: positive means news helps.

**H3** (Phase 6 §4) is the difference of two such relative effects: range minus gap, $-0.258\% - (-0.003\%) = -0.255\%$, with a bootstrap CI of [−0.390%, −0.099%].

---

### 16.14 Eqs. 19–21: the Diebold–Mariano test with HAC variance and the HLN correction

**Prerequisites.** Variance and standard error (§5.D); autocorrelation (§5.E); hypothesis tests and the t distribution (§5.E).

**The null hypothesis.** $H_0: E[d_t] = 0$, the two forecasts are equally accurate in expectation.

**Step 1: the long-run variance** (Newey–West, Bartlett kernel):

$$\hat\gamma_j = \frac1T\sum_{t=j+1}^{T}(d_t - \bar d)(d_{t-j} - \bar d), \qquad \widehat{\text{LRV}} = \hat\gamma_0 + 2\sum_{j=1}^{\ell}\Big(1 - \frac{j}{\ell+1}\Big)\hat\gamma_j \tag{19}$$

- $\hat\gamma_0$ is the ordinary variance of $d_t$.
- $\hat\gamma_j$ is its autocovariance at lag $j$.
- The weights $1 - j/(\ell+1)$ fall linearly to zero. This "Bartlett" shape guarantees a non-negative result.
- The lag is set by a pre-declared rule (D-016): $\ell = \lfloor 4(T/100)^{2/9}\rfloor$. For $T = 500$, $\ell = \lfloor 4 \times 1.430\rfloor = 5$.

**Step 2: the DM statistic.**

$$\text{DM} = \frac{\bar d}{\sqrt{\widehat{\text{LRV}}/T}} \tag{20}$$

This is the mean difference divided by its standard error. Without autocorrelation, $\widehat{\text{LRV}} = \hat\gamma_0$ and this is an ordinary t-statistic. With positive autocorrelation, consecutive days are partly redundant: $\widehat{\text{LRV}}$ is larger, the statistic smaller, and the test appropriately more cautious.

**Step 3: the Harvey–Leybourne–Newbold small-sample correction.** For forecast horizon $h$ (here $h = 1$):

$$\text{DM}^{\ast} = \text{DM}\cdot\sqrt{\frac{T + 1 - 2h + h(h-1)/T}{T}} \;\overset{h=1}{=}\; \text{DM}\cdot\sqrt{\frac{T-1}{T}}, \qquad p = 2\big(1 - F_{t(T-1)}(\lvert\text{DM}^\ast\rvert)\big) \tag{21}$$

where $F_{t(T-1)}$ is the cumulative distribution of Student's t with $T - 1$ degrees of freedom. HLN showed that the plain DM test rejects too often in small samples; the correction and the t reference distribution fix this. With $T = 500$ the correction is tiny (×0.999), but it is pre-registered and applied.

**[ILLUSTRATIVE] A worked example** with $T = 10$ daily differentials and lag $\ell = 1$ chosen for illustration:

$$d = (0.002,\,-0.001,\,0.003,\,0.001,\,0.000,\,0.002,\,-0.002,\,0.004,\,0.001,\,0.000)$$

| Quantity | Value |
|---|---|
| $\bar d$ | 0.0010 |
| $\hat\gamma_0$ | $3.0\times10^{-6}$ |
| $\hat\gamma_1$ | $-1.9\times10^{-6}$ (negative: up days tend to follow down days here) |
| $\widehat{\text{LRV}} = \hat\gamma_0 + 2(1-\tfrac12)\hat\gamma_1$ | $1.1\times10^{-6}$ |
| Standard error $\sqrt{\widehat{\text{LRV}}/10}$ | 0.000332 |
| DM | 3.015 |
| HLN factor $\sqrt{9/10}$ | 0.949 |
| DM* | 2.860 |
| p-value, t with 9 df | 0.019 |

**[PROJECT RESULT] The real thing**, from the RANGE_CONT row of `primary_comparisons.csv`:

- $\bar d = 0.000344$ and HAC standard error $= 0.0000744$, so DM $= 4.63$;
- HLN gives $4.623$, and the p-value is $4.8\times10^{-6}$;
- that is before Holm, which raises it to $1.4\times10^{-5}$ (§16.17).

**Why the authors use it.** It is the standard test for comparing forecast accuracy [ESTABLISHED], it works on any loss, and it handles dependence.

---

### 16.15 Eqs. 22–25: calibration diagnostics

**Platt calibrator**, as in §8.13:

$$\hat p_{\text{cal}} = \sigma\big(a + b\,\operatorname{logit}(\hat p)\big) \tag{22}$$

**Calibration slope and intercept.** Fit a logistic regression of outcomes on the logit of the forecasts:

$$P(y=1) = \sigma\big(a + b\,\operatorname{logit}(\hat p)\big) \quad\Rightarrow\quad \text{ideal: } a = 0,\; b = 1 \tag{23}$$

Equation 23 has the same shape as Eq. 22, but here it is used as a **test** rather than a fix.

- $b < 1$: forecasts are **too extreme** (over-confident).
- $b > 1$: forecasts are **too timid**.
- With $b \approx 1$, $a < 0$: forecasts are **too high** on average; $a > 0$: too low.

[PROJECT RESULT] The uncalibrated range-event model on test has $b = 1.033$ and $a = -0.391$: about the right spread, but probabilities too high. Static Platt moves it to $b = 0.917$, $a = +0.003$ (Phase 7 gate §5).

**Expected calibration error**, with $K = 10$ equal-mass bins:

$$\text{ECE} = \sum_{k=1}^{K}\frac{n_k}{n}\,\big\lvert\,\bar p_k - \bar y_k\,\big\rvert \tag{24}$$

Here $\bar p_k$ is the mean forecast in bin $k$ and $\bar y_k$ the observed event rate in it.

[ILLUSTRATIVE] Three bins of 100 rows each:

| Bin | Mean forecast | Event rate | Gap |
|---|---:|---:|---:|
| 1 | 0.05 | 0.04 | 0.01 |
| 2 | 0.10 | 0.13 | 0.03 |
| 3 | 0.30 | 0.24 | 0.06 |

ECE is the average gap, $(0.01 + 0.03 + 0.06)/3 = 0.033$.

**Brier decomposition** (Murphy, 1973), binned, so approximate:

$$\text{Brier} \approx \underbrace{\sum_k \tfrac{n_k}{n}(\bar p_k - \bar y_k)^2}_{\text{reliability (lower is better)}} \;-\; \underbrace{\sum_k \tfrac{n_k}{n}(\bar y_k - \bar y)^2}_{\text{resolution (higher is better)}} \;+\; \underbrace{\bar y(1-\bar y)}_{\text{uncertainty (fixed by the data)}} \tag{25}$$

**Intuition.**

- **Reliability** asks whether your 20% days happen 20% of the time.
- **Resolution** asks whether your forecasts separate high-risk days from low-risk days.
- **Uncertainty** is how hard the problem is to begin with.

Calibration (Platt, isotonic) can improve reliability, and sometimes resolution. Only better information improves resolution substantially. `calibration.py` reports the leftover within-bin residual explicitly.

---

### 16.16 The stationary bootstrap (an algorithm rather than an equation)

**Source.** Politis and Romano (1994); `src/marketpulse/baselines/compare.py` (`stationary_bootstrap_mean`). Settings: mean block 20, 1,000 draws, seed 20261216.

**Algorithm** for the series $d_1,\dots,d_T$:

```text
p ← 1 / 20                                    # restart probability = 1 / mean block length
repeat 1000 times:
    idx[1] ← random date
    for position 2 … T:
        with probability p:  idx ← a new random date (start a new block)
        otherwise:           idx ← previous idx + 1 (wrap around at the end)
    record mean(d[idx])
CI ← 2.5th and 97.5th percentiles of the 1000 means
```

**Why blocks?** Resampling single days would break the day-to-day dependence and understate uncertainty. Blocks of random length (geometric, mean 20 trading days, about a month) keep local dependence intact. "Stationary" refers to the random block lengths, which make the resampled series statistically stationary.

**The relative CI** divides the bounds by $\bar L_{\text{ref}}$, e.g. RANGE_CONT [0.000190, 0.000482] ÷ 0.009625 = [+1.97%, +5.01%].

---

### 16.17 Eq. 26: the Holm correction, checked against the real numbers

$$\tilde p_{(j)} = \max_{m \le j}\;\min\!\big(1,\; (M - m + 1)\,p_{(m)}\big) \tag{26}$$

**Source.** Holm (1979); `src/marketpulse/evaluation/inference.py` (`holm`).

**Symbols.** $M$ is the number of tests (4 per family). $p_{(1)} \le \dots \le p_{(M)}$ are the raw p-values sorted from smallest, and $\tilde p_{(j)}$ is the adjusted p-value of the $j$-th smallest. Reject where $\tilde p \le 0.05$.

**Intuition.** The smallest p-value must clear the strictest bar (multiplied by $M$); the next by $M-1$; and so on. The running max keeps the adjusted values in order. Holm controls the probability of **any** false rejection in the family at 5%, and is uniformly more powerful than the simpler Bonferroni method (multiply all by $M$).

**[PROJECT RESULT] Worked check, the Phase 7 H4 family** (`reports/phase7/test/primary_H4_H5.csv`):

| Rank $m$ | Test | Raw $p$ | $(M-m+1)\,p$ | Running max = Holm $p$ | Reported Holm $p$ |
|---:|---|---:|---:|---:|---:|
| 1 | Range-event intercept | 0.024 | 4 × 0.024 = 0.096 | 0.096 | 0.096 |
| 2 | Range-event slope | 0.038 | 3 × 0.038 = 0.114 | 0.114 | 0.114 |
| 3 | Gap-event intercept | 0.154 | 2 × 0.154 = 0.308 | 0.308 | 0.308 |
| 4 | Gap-event slope | 0.978 | 1 × 0.978 = 0.978 | 0.978 | 0.978 |

Two raw p-values were below 0.05, but after Holm none is. That is why the gate says "no regime difference detected" and treats the range-event pattern as descriptive only.

**Second check, Phase 6 P1–P4:**

| Test | Raw DM $p$ | Holm |
|---|---:|---:|
| P1 | $1.0\times10^{-5}$ | $4 \times 1.0\times10^{-5} = 4\times10^{-5}$ (reported $3.9\times10^{-5}$; the raw value is about $0.98\times10^{-5}$) |
| P3 | 0.063 | $3 \times 0.063 = 0.19$ |
| P4 | 0.642 | $\min(1, 2 \times 0.642) = 1$ |
| P2 | 0.887 | 1 |

All match the gate document.

---

### 16.18 Eqs. 27–28: TOST equivalence, and the D-046 precision rule

**Prerequisite.** A one-sided test asks only whether a value is above (or below) some bound.

**The margin.** $m = \delta\cdot\bar L_{\text{ref}}$ with $\delta = 0.02$ (D-017).

**Two one-sided tests:**

$$H_{0}^{\text{low}}: \mu \le -m, \qquad H_{0}^{\text{high}}: \mu \ge +m$$

$$p_{\text{low}} = 1 - F_{t}\!\left(\frac{\bar d + m}{\text{se}}\right), \qquad p_{\text{high}} = F_{t}\!\left(\frac{\bar d - m}{\text{se}}\right), \qquad \text{equivalent} \iff \max(p_{\text{low}}, p_{\text{high}}) < 0.05 \tag{27}$$

Here $\mu$ is the true mean difference, se is the HAC standard error from Eq. 20, and $F_t$ is the t distribution with $T - 1$ degrees of freedom.

**[GUIDE DERIVATION] The CI view.** Rejecting both one-sided nulls at 5% is the same as the **90%** confidence interval $\bar d \pm t_{0.95}\,\text{se}$ lying entirely inside $(-m, +m)$. (It is 90%, not 95%, because each one-sided test uses 5% in one tail.)

**[PROJECT RESULT] Phase 6 P1**, range size, news vs no news:

- loss A = 0.004640, so the margin is $m = 0.02 \times 0.004640 = 0.0000928$;
- the 90% CI of the absolute difference is [−0.0000160, −0.0000080], well inside ±0.0000928;
- so P1 is **equivalent within δ**. Yet the DM test also found it significantly **worse** (Holm $p = 3.9\times10^{-5}$).

Both are true at once: the decline is real but tiny, about one-eighth of the margin. The pre-registered verdict rule gives priority to the difference test ("worse"), and the gate reports the equivalence alongside.

**The precision rule** (D-046):

$$h_{\text{rel}} = \frac{\text{CI}_{95}^{\text{hi}} - \text{CI}_{95}^{\text{lo}}}{2\,\bar L_{\text{ref}}}\Big|_{\text{validation}} \;\le\; \delta \quad\Longrightarrow\quad \text{equivalence attainable} \tag{28}$$

**Why.** If, even on validation, the CI is wider than ±2%, a test-period equivalence claim would be a matter of luck. So it is ruled out in advance.

[PROJECT RESULT]

- **Phase 5:** half-widths 8.2%, 2.7%, 5.9% and 12.4% → **unattainable** for every task.
- **Phase 6:** 0.33%, 0.07%, 0.21% and 0.21% → **attainable** for every task.

**[GUIDE INTERPRETATION] Why Phase 6 is so much more precise.** Models A and C are nearly the same model: same learner, same settings, almost the same features. Their errors move together day by day, so their *difference* is small and stable. ML vs EWMA in Phase 5 compares two very different forecasters, whose differences swing much more from day to day.

**The verdict logic** (`inference.verdict`):

```mermaid
flowchart TD
    A{"Holm p ≤ 0.05?"} -->|yes, mean diff > 0| I["improvement"]
    A -->|yes, and mean diff is negative| W["worse"]
    A -->|no| B{"Equivalence attainable (D-046)<br/>and TOST p < 0.05?"}
    B -->|yes| E["equivalent within δ"]
    B -->|no| N["inconclusive"]
```

---

### 16.19 Eq. 29: the population stability index (feature drift)

$$\text{PSI} = \sum_{j=1}^{B}(c_j - r_j)\ln\frac{c_j}{r_j} \tag{29}$$

**Source.** `src/marketpulse/evaluation/shift.py`.

**Symbols.**

- $r_j$ is the share of the **reference** sample (50,000 random training rows) in bin $j$; $c_j$ the share of the **current** window (63 sessions) in the same bin.
- Bin edges are the reference's deciles, so $B = 10$ and $r_j \approx 0.1$.
- Empty-bin shares are floored at $10^{-4}$, so the log stays finite.

**Intuition.** Each term is positive whenever $c_j \ne r_j$, because $(c-r)$ and $\ln(c/r)$ have the same sign. PSI is 0 for identical distributions, and it is the symmetric KL divergence (§5.F).

**[ILLUSTRATIVE] Examples** with 4 bins and reference shares (0.25, 0.25, 0.25, 0.25):

| Current shares | PSI | Reading |
|---|---:|---|
| (0.10, 0.20, 0.30, 0.40) | 0.228 | Moderate drift towards higher values |
| (0.05, 0.05, 0.10, 0.80) | 1.421 | Severe drift: most values now in the top bin |

A common industry rule of thumb calls PSI below 0.1 small and above 0.25 large. MarketPulse does not use thresholds; it **ranks** features by mean PSI.

[PROJECT RESULT] The largest drift is in `n_valid_sessions` (mean PSI 3.4). That is mechanical: history length grows with calendar time. Next are the long-window range levels, with mean PSI 1.39–1.55. That is in the "severe" region, and consistent with test ranges 41% above training.

The companion **Wasserstein-1 distance** $W_1 = \int_0^1\lvert F_a^{-1}(u) - F_b^{-1}(u)\rvert\,du$ is the average horizontal distance between two quantile curves, i.e. how far values have moved. MarketPulse scales it by the training SD.

---

### 16.20 Eq. 30: CUSUM change detection

$$S^{+}_t = \max\big(0,\; S^{+}_{t-1} + z_t - k\big), \qquad S^{-}_t = \max\big(0,\; S^{-}_{t-1} - z_t - k\big), \qquad \text{alarm if } S^{\pm}_t > h \tag{30}$$

**Source.** Page (1954); `src/marketpulse/evaluation/shift.py` (`cusum`); $k = 0.5$, $h = 5$, both pre-declared. After an alarm, both sums reset to 0.

**Symbols.** $z_t$ is the daily loss differential (reference minus ML), standardised by its **validation** mean and SD. So $z_t > 0$ means ML is doing better than it typically did on validation.

**Intuition.** Accumulate evidence of a persistent shift, while the allowance $k$ absorbs ordinary noise. Small random wiggles get "forgotten" (the max with 0); a run of consistently high values builds up until it crosses $h$.

**[ILLUSTRATIVE] Example**, upper sum, $z = (0.2, 1.5, 2.0, 1.8, 0.9, 1.6, 0.1)$:

| $t$ | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| $z_t$ | 0.2 | 1.5 | 2.0 | 1.8 | 0.9 | 1.6 | 0.1 |
| $S^+_t$ | 0 | 1.0 | 2.5 | 3.8 | 4.2 | **5.3 → alarm, reset to 0** | 0 |

[PROJECT RESULT]

- RANGE_CONT: one "down" alarm, on 2022-05-12. The ML advantage fell below its validation level.
- RANGE_EVENT: six "up" alarms between 2021-12-02 and 2022-05-10. ML moved from worse than E1 on validation towards parity.
- Gap tasks: none.

These alarms are descriptive.

---

### 16.21 Eqs. 31–32: split-conformal and adaptive conformal bounds

**Split-conformal offset:**

$$s_k = y_k - \hat q_{90,k}\ \ (\text{calibration rows}), \qquad c = s_{(\lceil (n+1)(1-\alpha)\rceil)}, \qquad \text{bound} = \hat q_{90} + c \tag{31}$$

**[GUIDE DERIVATION] Why $n+1$.** Suppose the $n$ calibration scores and a new score are exchangeable. Then the new score's rank among all $n+1$ is uniform. The new score is at or below the $k$-th smallest calibration score with probability at least $k/(n+1)$. Choosing $k = \lceil (n+1)(1-\alpha)\rceil$ makes that at least $1-\alpha$.

[ILLUSTRATIVE] With $n = 9$ scores $(-0.004, -0.002, -0.001, 0, 0.001, 0.002, 0.003, 0.005, 0.008)$ and $\alpha = 0.1$: $k = \lceil 10 \times 0.9\rceil = 9$, so $c = 0.008$ (the largest). With so few points, conformal must be conservative.

**Adaptive conformal inference** (Gibbs and Candès, 2021):

$$\text{bound}_t = \hat q_{90,t} + \operatorname{Quantile}_{1-\alpha_t}(S_t), \qquad \alpha_{t+1} = \alpha_t + \gamma\,(\alpha - \text{err}_t) \tag{32}$$

**Symbols.**

- $S_t$ is the set of scores with target session $\le t$ from the last 252 target sessions.
- $\text{err}_t$ is the share of origin-$t$ rows whose outcome exceeded the bound.
- $\alpha = 0.10$ and $\gamma = 0.005$.
- The quantile level is clipped to [0, 1]; level 1 uses the largest observed score.

**[ILLUSTRATIVE] How $\alpha_t$ moves.** Start at 0.1, with $\text{err} = 0, 0, 1, 0, 0.3$:

| Step | err | Update | $\alpha_t$ after |
|---:|---:|---|---:|
| 1 | 0 | $0.1 + 0.005(0.1 - 0)$ | 0.1005 |
| 2 | 0 | $+0.0005$ | 0.1010 |
| 3 | 1 | $+0.005(0.1-1) = -0.0045$ | 0.0965 |
| 4 | 0 | $+0.0005$ | 0.0970 |
| 5 | 0.3 | $+0.005(-0.2) = -0.001$ | 0.0960 |

After a bad miss (step 3), $\alpha_t$ drops. The bound then uses a higher quantile and widens.

**The long-run guarantee** [ESTABLISHED; GUIDE INTERPRETATION of its strength]. Gibbs and Candès prove that, for a single binary error per step, the long-run average miss rate is within $(\max\{\alpha_1, 1-\alpha_1\} + \gamma)/(\gamma T)$ of $\alpha$, **with no assumption about the data**.

- With $\gamma = 0.005$ and $T = 500$ test dates, that bound is $0.905/2.5 \approx 0.36$, which is loose.
- MarketPulse's version also averages many rows per date and clips the quantile level, so the theorem applies only approximately.

This is why every report carries the exchangeability caveat and does not claim a coverage guarantee. The good empirical coverage (0.902 and 0.904) is an observation, not a theorem.

---

### 16.22 Eq. 33: the regime label

$$v_t = \operatorname{median}_{i \in \mathcal{U}_t}\;\texttt{range\_log\_mean\_20}_{i,t}, \qquad \text{regime}_t = \begin{cases}\text{low} & v_t \le q_{33}\\ \text{mid} & q_{33} < v_t \le q_{67}\\ \text{high} & v_t > q_{67}\end{cases} \tag{33}$$

**Source.** D-027; `src/marketpulse/evaluation/regimes.py`. $\mathcal U_t$ is the universe on date $t$; $q_{33} = 0.01737$ and $q_{67} = 0.02069$ are the terciles of $v_t$ over **training dates**, frozen.

**Intuition.** A market-wide "how volatile has it been for the typical stock this month?" gauge, using only information known at the cutoff. A market benchmark index would be the usual choice, but its source (D-026) is unresolved, so this benchmark-free proxy is used instead.

**[PROJECT RESULT]** In test, 87,092 rows are high, 12,789 are mid, and **none are low**.

---

### 16.23 Eq. 34: permutation importance

$$I_j = L\big(f;\; X^{(\pi_j)}, \mathbf y\big) - L\big(f;\; X, \mathbf y\big) \tag{34}$$

**Source.** Breiman (2001), the idea; Phase 5 spec §7.5; `reports/phase5/permutation_importance.csv`, validation rows only.

**Symbols.** $X^{(\pi_j)}$ is the validation feature matrix with column $j$ randomly shuffled. $f$ is the fitted model, held fixed.

**Intuition.** If shuffling a feature makes the error jump, the model relies on it.

**Caveats.**

- Correlated features share or hide each other's importance. Shuffling `ewma_5` hurts less if `range_log_mean_5` still carries the same information.
- It measures **association, not causation**.

[PROJECT RESULT] The top features:

- range: `ewma_5`, then `intraday_log_range`;
- gap: `gap_abs_log_median_20`, `ewma_20`, `intraday_log_range`;
- range events: `r_ewma5_rel`, `r_mean20_rel`;
- gap events: `g_mean20_rel`, `intraday_log_range`.

---

## Chapter 17: Experimental setup

### 17.1 Datasets

| Component | Description | Source |
|---|---|---|
| Prices | FNSPID daily OHLCV bars, split-adjusted, not dividend-adjusted. Two download vintages are spliced; the gap target is voided at the seams. | `reports/FNSPID_PRICE_AUDIT.md`; D-033 |
| News | FNSPID headlines and metadata from `nasdaq_exteral_data.csv` only (it is a superset of the other file). **No article bodies** (D-025). | `reports/FNSPID_AUDIT_REPORT.md`; D-039 |
| Universe | `mp-universe-liquid200-v2`: the top 200 US operating companies by median dollar volume per year, 2010–2023; 413 issues in total | D-014v2; `reports/phase2_v2/` |
| Dataset build | `mp-dataset-v2-track-r` in `data/processed/phase3_v2`, lineage hash `49d08151…` | `reports/phase3_v2/` |
| Licence | CC BY-NC 4.0, the strictest reading of conflicting sources: non-commercial research only | D-025 |

### 17.2 Sizes and splits

| Partition | Target sessions | Range rows | Issues | Notes |
|---|---|---:|---:|---|
| Train | 2010-01-04 to 2018-12-28 | 451,315 | 326 | Range- and gap-event prevalence 10.5% |
| Validation | 2019-01-02 to 2020-06-29 | 74,374 | 244 | Includes COVID. Event prevalence 13.3% (range) and 15.5% (gap). |
| Calibration | 2020-07-01 to 2021-12-30 | 68,993 | 235 | Calm: event prevalence 4.5% and 5.0%; 3,081 range and 3,434 gap events |
| Test | 2022-01-03 to 2023-12-28 | 99,881 | 242 | 500 dates. Event prevalence 10.6% for both. |

Sources: FINAL_REPORT §3; Phase 7 gate §3 and §6. Another 577 rows fall on embargo dates and belong to no partition.

**Why these windows?** [PROJECT DESIGN, D-015] The owner accepted the test window, the last 24 months of usable coverage, so that the 2022 stress regime is inside the test. The other boundaries were set by delegation. The calibration slice had to contain enough events: the rule asked for at least 200 per task (D-028), and it had about 3,000.

### 17.3 Preprocessing

All preprocessing happens in Phases 2–3 and is fixed before modelling:

- bar validation with reason codes;
- XNYS calendar alignment;
- seam voiding;
- rolling features over valid sessions only;
- event thresholds from the previous 252 valid sessions.

Model-specific transforms are fitted on fit rows only: standardisation for M1 and E1, the $\varepsilon$ for log targets, and median imputation for E1.

### 17.4 Baselines and model configurations

The baselines are as in Chapter 8 and `configs/baselines/baselines_v1.yaml`. Each task's ML configuration is in §8.10. The search space and budget were fixed in the pre-registration before any real fit:

- 12 random LightGBM configurations per task, seed 20261217;
- the M1 λ grids;
- the five rolling-origin folds.

The budget was cut from 30 to 12 *before* any real fit, for compute reasons (Phase 5 spec §14, amendment 2).

### 17.5 Training procedures

| Stage | Procedure |
|---|---|
| Selection | Fit each candidate on each fold's past; early-stop on that fold's evaluation window; score by mean fold loss |
| Final fit (static, D-041) | Refit the winner on the full train partition, with rounds = median fold best iteration |
| q90 | Same configuration, quantile objective; rounds by early stopping on validation |
| Phase 6 | Refit A, B and C with A's configuration and rounds |
| Phase 7 | Fit Platt, isotonic and conformal on calibration rows; run the online variants during evaluation |

### 17.6 Evaluation protocol

1. All models in a comparison are scored on **common rows**.
2. Per-date differentials (Eq. 17) → DM-HAC + HLN, t(499) (Eqs. 19–21) → stationary bootstrap CI → Holm within each family of four (Eq. 26) → TOST where D-046 allows (Eqs. 27–28).
3. **Primary families:**
   - Phase 5: ML vs reference, ×4 tasks.
   - Phase 6: P1–P4.
   - Phase 7: H5 ×4 and H4 ×4.
4. Everything else is **secondary** (labelled exploratory, with no multiplicity correction): ML vs C4, M1 vs references, B vs A, news-days-only, slices, q90 vs Q0, calibration variants.

### 17.7 Hardware and compute

| Item | Value |
|---|---|
| Machine | One Windows 11 workstation; LightGBM with 10 threads |
| Environment | Python 3.11.9; polars 2.2.0; numpy 2.4.6; pyarrow 26.0.1; LightGBM 4.7.0; scipy 1.17.1; exchange_calendars 4.13.4 (FINAL_REPORT §9) |
| Blocked | DuckDB and torch, refused by Windows Application Control. Not worked around. |
| Phase 5 selection | 3,944.8 s, about 66 minutes (`reports/phase5/select_manifest.json`) |
| Boosting speed | About 50–80 ms per round on 450k rows (synthetic timing; Phase 5 spec §14) |

**Why such modest compute?** The budget reflects a single workstation. [GUIDE INTERPRETATION] It may also have limited M2's tuning. With 12 configurations, the search covers a 5-dimensional space thinly. This is a possible reason M2 did not beat C4 or M1 everywhere.

---

## Chapter 18: Evaluation metrics

Each metric below covers what it measures, why it is used, its formula (or the equation number from Chapter 16), how to read it, and its limits.

### 18.1 MAE: mean absolute error (primary for size)

$$\text{MAE} = \frac1n\sum_k \lvert y_k - \hat y_k\rvert$$

- **Measures:** the average size of the error, in the target's units (log-range).
- **Why:** it is consistent for the **median**, and the PRD asks for a P50 forecast. It is robust to the heavy right tail.
- **Reading:** lower is better. A test MAE of 0.0093 means the forecast is typically about 0.9 percentage points of daily range off.
- **Limits:** it does not punish rare large misses specially. It says nothing about the upper tail; that is what q90 is for.

### 18.2 RMSE: root mean squared error (secondary)

$$\text{RMSE} = \sqrt{\frac1n\sum_k (y_k - \hat y_k)^2}$$

- **Measures:** error with extra weight on large misses. It is consistent for the **mean**.
- **Example** [ILLUSTRATIVE]: errors 0.001, 0.002 and 0.010 give MAE 0.0043 and RMSE 0.0059. The one big miss dominates RMSE.
- **Why secondary:** a median forecaster is not designed to minimise RMSE, so RMSE can rank models differently (research plan §1).

### 18.3 Pinball loss at τ = 0.9 (q90 forecasts)

Eq. 14.

- **Measures:** the quality of an upper-quantile forecast. Under-forecasts are penalised nine times more than over-forecasts.
- **Reading:** lower is better, and it rewards both coverage and sharpness together.
- **Limits:** the number isn't intuitive on its own; read it with coverage and width.

### 18.4 Coverage, coverage error and width (q90 bounds)

$$\text{coverage} = \frac1n\sum_k \mathbb{1}[y_k \le \hat q_{90,k}], \qquad \text{abs. error} = \lvert\text{coverage} - 0.90\rvert, \qquad \text{width} = \frac1n\sum_k(\hat q_{90,k} - \hat q_{50,k})$$

- **Measures:** whether the bound holds as often as promised, and how wide it is.
- **Reading:** coverage near 0.90 is good. **Higher coverage alone is not better** (PRD §10.5): a bound of "infinity" covers 100% and is useless. Always read the width next to it.
- **Example** [PROJECT RESULT]: ACI range coverage is 0.902, with a width of 0.0172 above q50. Raw M2 q90 is 0.920 with a width of 0.0190: it over-covers by being wider.

### 18.5 Brier score (primary for events)

Eq. 15.

- **Measures:** the mean squared error of probabilities. It is a proper score.
- **Reading:** lower is better. A forecaster always predicting the base rate of 10.6% scores 0.0948, so test Brier scores of 0.084–0.090 beat that, but not by a huge margin. Rare events are hard.
- **Limits:** it depends on prevalence, so scores from periods with different event rates can't be compared directly. Its scale is not intuitive. It mixes calibration and discrimination (Eq. 25).

### 18.6 Log loss (secondary)

Eq. 16.

- **Measures:** cross-entropy, i.e. surprise.
- **Reading:** lower is better. Very sensitive to confident mistakes.
- **Why secondary:** a few extreme rows can dominate it.

### 18.7 ROC-AUC (discrimination, secondary)

- **Measures:** the probability that a randomly chosen event day gets a higher predicted probability than a randomly chosen non-event day.
- **Range:** 0.5 means no skill (random) and 1.0 means perfect ranking.

[ILLUSTRATIVE] Events scored 0.8 and 0.3; non-events scored 0.5, 0.2 and 0.1. There are 6 event/non-event pairs:

- 0.8 beats all three non-events: 3 wins;
- 0.3 beats 0.2 and 0.1 but loses to 0.5: 2 wins.

So AUC = 5/6 = 0.833.

[PROJECT RESULT] M2 scores 0.767 (range events) and 0.708 (gap events); E0 about 0.53; news-only B 0.528 and 0.515.

**Limits:** it ignores calibration, since only the ranking matters. With rare events it can look good while precision is poor.

### 18.8 PR-AUC (average precision; primary-listed in Phase 4)

**Precision** is the share of flagged days that were events; **recall** is the share of events that were flagged. PR-AUC summarises precision across all recall levels. As average precision, it is the mean of the precision values at each event's position in the ranking.

[ILLUSTRATIVE] Same scores, ranked: E (0.8), N (0.5), E (0.3), N, N.

- At the first event (rank 1), precision is 1/1.
- At the second event (rank 3), precision is 2/3.

So AP = (1 + 0.667)/2 = 0.833.

**Reading.** A random ranker scores the prevalence (about 0.106). [PROJECT RESULT] M2's 0.317 for range events is about 3× random; 0.215 for gap events is about 2×.

**Why use it.** It focuses on the rare class, which ROC-AUC underweights.

### 18.9 Precision, recall and F1 at a threshold (secondary)

$$\text{precision} = \frac{TP}{TP+FP}, \qquad \text{recall} = \frac{TP}{TP+FN}, \qquad F_1 = \frac{2\cdot\text{precision}\cdot\text{recall}}{\text{precision}+\text{recall}}$$

- $TP$ (true positives) are events correctly flagged.
- $FP$ (false positives) are flagged non-events.
- $FN$ (false negatives) are missed events.
- The threshold that turns probabilities into flags is chosen **on validation** to maximise F1.

[PROJECT RESULT] For E1 on range events (v1, Phase 4 gate §7): precision 0.43, recall 0.18, F1 0.26. When it flags a day, 43% of the time an event follows, but it catches only 18% of events. Early warning of unusual days is hard.

### 18.10 ECE, calibration slope and intercept

Eqs. 23–24.

- **Measure:** whether probabilities mean what they say.
- **Reading:** ECE near 0; slope near 1; intercept near 0.
- **Limits:** ECE depends on the binning (MarketPulse uses 10 equal-mass bins and reports 15 as a sensitivity check). A model can be perfectly calibrated and useless, e.g. always predicting the base rate. Read calibration together with Brier and AUC.

### 18.11 Relative improvement (all comparisons)

Eq. 18.

- **Measures:** the error reduction as a share of the reference's error. Positive means the model is better.
- **Why:** losses for different tasks have different scales; relative numbers compare across tasks and match the 2% margin.
- **Limits:** relative numbers hide absolute size (§11.9). They depend on which model is the denominator.

### 18.12 Drift metrics (descriptive)

- **PSI** (Eq. 29) and **Wasserstein-1** for features.
- **Monthly target statistics** for targets.
- **CUSUM alarms** (Eq. 30) for errors.

These describe the setting; they do not rank models.

### 18.13 Why these metrics and not others?

[PROJECT DESIGN, research plan §1 and D-016] Every primary score is **consistent** for the forecast type the PRD requires: MAE for medians, pinball for quantiles, Brier for probabilities. With a consistent score, the best-scoring forecaster is the one closest to the truth, rather than one that games the metric.

Accuracy and the plain $R^2$ were not used. Accuracy is misleading for rare events. $R^2$ is a squared-error metric, inconsistent with median forecasting, and hard to compare across periods with different variance.

---

## Chapter 19: Results and their analysis

Every number here is a **[PROJECT RESULT]** taken from the cited file. Interpretations are marked.

### 19.1 Phase 4: how good are the simple baselines?

**Experiment.** Every baseline on every task, fitted (where needed) on train, scored on validation and test (universe v2).

**Question.** Which simple method is strongest, and how far does it beat persistence?

**Results** (Phase 4 v2 note §3–4; FINAL_REPORT §4):

| Task | Validation winner (becomes the reference) | Test MAE or Brier: reference | Best on test | Persistence or base rate |
|---|---|---:|---|---:|
| Range size | C3 EWMA-5 (0.00892) | 0.00963 | **C4, 0.00911** | C0 0.01174 |
| Gap size | C2 median-20 (0.00690) | 0.00609 | C2 median-60, 0.00601 | C0 0.00844 |
| Range event | E1 (0.0687) | 0.0845 | E1 | E0 0.0963 |
| Gap event | E1 (0.1220) | 0.0930 | E1 | E0 0.0953 |

**Meaning.**

- Short-memory smoothers (EWMA-5, C4, median-20) beat persistence by 18–29%.
- A simple logistic model beats the base rate clearly for range events (+12.5%) and modestly for gap events (+2.6%).

**Can conclude.** The bar ML has to clear is high, and it is set by simple methods.

**Cannot conclude.** That C4 is "the best range model" in general. It won on test, but it lost narrowly on validation, so it was not the pre-registered reference.

**Confounders.** The validation window contains the COVID shock, which changed rankings between validation and test.

### 19.2 Phase 5: does market-only ML beat the baselines?

**Question.** Does a gradient-boosted model, using only market data, beat the strongest validation-chosen baseline on each task?

**Primary results** (`reports/phase5/test/primary_comparisons.csv`):

| Task | ML loss | Reference loss | Relative improvement | 95% CI | Holm p | Verdict |
|---|---:|---:|---:|---|---:|---|
| Range size vs C3 | 0.009281 | 0.009625 | **+3.58%** | [+1.97, +5.01] | 1.4e-5 | improvement |
| Gap size vs C2 | 0.005909 | 0.006092 | **+2.99%** | [+2.14, +3.87] | 2.2e-9 | improvement |
| Range event vs E1 | 0.086005 | 0.084486 | −1.79% | [−4.40, +1.40] | 0.193 | inconclusive |
| Gap event vs E1 | 0.089455 | 0.092997 | **+3.81%** | [+2.09, +6.03] | 2.4e-4 | improvement |

**Secondary results** (`secondary_comparisons.csv`; descriptive):

| Comparison | Relative | 95% CI |
|---|---:|---|
| ML vs **C4** on range size | **−1.86%** | [−2.77, −0.93] |
| ML vs C0 on range size | +20.9% | [+18.6, +23.4] |
| ML vs C0 on gap size | +30.0% | [+26.5, +33.7] |
| ML vs E0 on range events | +10.7% | [+3.5, +19.7] |
| ML vs E0 on gap events | +6.2% | [+3.3, +9.6] |
| M1 vs E1 on range events | +0.41% (F1) / +0.44% (F2) | both CIs include 0 |

**Meaning.**

- ML gives a **modest, statistically solid** improvement of about 3–4% on three tasks.
- On range events it is not distinguishable from logistic regression; the point estimate is slightly *worse*.
- It does **not** beat C4 on range size: C4 is 1.9% better, and that gap is also significant.

**Why does this matter?** [GUIDE INTERPRETATION]

1. It shows how much extra predictability a flexible model can extract from price and volume history: a little, not a lot. Most of the predictable structure in next-day range and gap is captured by recency-weighted averages.
2. It shows why the "strongest baseline" rule matters. Against persistence, ML looks +21–30% better. Against good baselines, +3%. Against the test-best baseline, −1.9%.

**Validation versus test** (`reports/phase5/freeze.json`, Phase 5 gate §4). On validation, ML was ahead on gaps (+4.18%, +11.17%) and behind on ranges (−0.68%, −4.68%). On test, range size flipped to +3.58% and range events stayed negative.

[GUIDE INTERPRETATION] Rankings are period-dependent. The 2020 crash (validation) and the 2022 rate shock (test) are very different environments.

**Slices** (`slices.csv`; descriptive):

| Task | High regime | Mid regime | 2022 | 2023 |
|---|---:|---:|---:|---:|
| Range size | +3.59% | +3.46% | +3.36% | +3.88% |
| Gap size | +2.97% | +3.26% | +3.12% | +2.80% |
| Range event | −1.57% | −4.90% | −0.14% | −6.24% |
| Gap event | +3.73% | +4.94% | +3.76% | +3.92% |

The size and gap-event gains are **stable** across years and regimes. The range-event shortfall is concentrated in **2023**, when range-event prevalence fell to 5.1%, against 16.0% in 2022 (`reports/phase7/test/slices_events.csv`).

**Can conclude.** On large, liquid US stocks in 2022–2023, a market-only LightGBM model modestly improves on EWMA-5 (range size), median-20 (gap size) and logistic regression (gap events).

**Cannot conclude:**

- that ML is better than the best possible baseline: C4 beats it on range;
- that the gains would hold in calm periods: there is no low-regime test session;
- that LightGBM is the best ML model: only 12 configurations were tried, and XGBoost and others were not run.

**Confounders.**

- Survivorship in the universe.
- The single test period.
- The limited search budget.
- The selection margins were small for range events: mean fold loss 0.08899 for M2 vs 0.08937 for M1_F2 (`reports/phase5/selection.json`), while the VAL fold alone favoured M1 (0.0693 vs 0.0717).

**q90 upper quantile** (secondary; D-057 correction):

| Target | Pinball M2 q90 | Pinball Q0 | Relative | 95% CI | Coverage M2 / Q0 |
|---|---:|---:|---:|---|---|
| Range | 0.002850 | 0.003263 | +12.6% | [+7.2, +19.1] | 0.920 / 0.894 |
| Gap | 0.002093 | 0.002245 | +6.8% | [+4.0, +9.5] | 0.890 / 0.894 |

The ML upper quantile is clearly better than the "last year's 90th percentile" rule. It is larger in relative terms than the median gains, because Q0 is slow to adapt.

> **About D-057.** After the unlock, the original evaluator output (`q90.csv`) was found to compare Q0 with itself: a name-matching bug picked `Q0_trailing252_q90` as "the ML q90 model". The fix and the recomputation were done openly as a *labelled post-unlock correction*. No model, prediction or primary result changed, and the comparison is the one pre-registered. The original file is kept. **This is what research integrity looks like in practice:** errors are corrected in the open, not quietly.

**Feature association** (validation; permutation importance; §16.23). The model leans on the same quantities the strong baselines use: EWMA-5 and today's range for range size; median-20 gap and EWMA-20 for gap size. [GUIDE INTERPRETATION] This fits the small size of the ML gain. The model mostly refines what the baselines already capture.

### 19.3 Phase 6: does news add value?

**Question.** Holding the learner fixed, does adding 13 date-lagged news-activity features improve each task (H1, H2)?

**Primary results** (`reports/phase6/test/primary_P1_P4.csv`). C is market + news, A is market-only.

| ID | Task | Loss C | Loss A | C vs A | 95% CI | Holm p | Verdict |
|---|---|---:|---:|---:|---|---:|---|
| P1 | Range size | 0.004652 | 0.004640 | −0.258% | [−0.387, −0.111] | 3.9e-5 | **worse**, also within ±2% |
| P2 | Gap size | 0.002955 | 0.002955 | −0.003% | [−0.039, +0.036] | 1.0 | **equivalent within δ** |
| P3 | Range event | 0.086080 | 0.086005 | −0.086% | [−0.178, +0.016] | 0.19 | **equivalent within δ** |
| P4 | Gap event | 0.089481 | 0.089455 | −0.029% | [−0.159, +0.083] | 1.0 | **equivalent within δ** |

(The size losses here are pinball at τ = 0.5, which is half of MAE.)

**Meaning.**

- **No task shows a gain.** All point estimates are ≤ 0.
- All CIs lie within ±0.4%, about **one-fifth of the 2% margin** or less.
- This is a **tight null**, not merely "no significance".

**Secondary results** (`secondary.csv`):

| Task | B (news + calendar only) vs A | C vs A, on news days only (61,134 rows) |
|---|---:|---:|
| Range size | −73.3% | −0.218% |
| Gap size | −15.8% | +0.021% |
| Range event | −11.1% | −0.071% |
| Gap event | −6.5% | −0.067% |

- News on its own (B) carries **very little** signal. Its ROC-AUC is 0.528 and 0.515 for the event tasks, close to random.
- Restricting to days that actually had news reveals **no hidden gain**.
- Validation, before the unlock, agreed: C vs A was between −0.34% and +0.17%.

**H3** (range vs gap): −0.255%, CI [−0.390, −0.099]. News hurts range slightly more than gap, but since neither effect is a gain, this is **not** evidence of useful target-specific news value.

**Can conclude.** For FNSPID date-only headline *activity* (counts, publishers, recency), used one session late, there is **no incremental predictive value** for next-session range or gap risk, beyond market data. For three of four tasks, any effect is bounded within ±2%.

**Cannot conclude.** The gate document is emphatic about each of these:

- anything about **timely** news (same-evening, intraday-timestamped): not testable;
- anything about **sentiment or content**: never computed;
- anything about **news-specific tuning**: C reused A's hyperparameters;
- causal statements of any kind.

**Confounders.**

- **News coverage drift:** the share of rows with news rose from 21% in 2010 to 65% in 2023, with a dip to 44% in 2021. A feature like "article count" means different things in different years, which may blur its relationship with risk.
- The lag removes the freshest, probably most informative news.

[GUIDE INTERPRETATION] Why might lagged counts add nothing? Market data already react to news. If a stock had heavy news coverage yesterday, its range and volume yesterday probably already show it, and the market features capture that. A count of stale headlines is largely redundant with price and volume history. This is consistent with the results, not proven by them.

### 19.4 Phase 7: are the probabilities reliable?

**Question.** Do the event probabilities mean what they say? Does calibration help? Does online updating beat static (H5)? Is calibration regime-dependent (H4)?

**Descriptive calibration** (`reports/phase7/test/calibration_metrics.csv`):

| Task | Method | Brier | ECE | Slope | Intercept |
|---|---|---:|---:|---:|---:|
| Range event | uncalibrated | 0.08601 | 0.0422 | 1.033 | −0.391 |
| | **Platt static** | **0.08369** | 0.0126 | 0.917 | +0.003 |
| | isotonic static | 0.08390 | 0.0116 | 0.886 | −0.067 |
| | Platt online | 0.08388 | **0.0081** | 0.903 | −0.193 |
| Gap event | **uncalibrated** | **0.08946** | **0.0074** | 1.057 | +0.035 |
| | Platt static | 0.08997 | 0.0209 | 0.897 | +0.036 |
| | isotonic static | 0.08995 | 0.0204 | 0.878 | −0.010 |
| | Platt online | 0.08979 | 0.0107 | 0.916 | −0.094 |

**Meaning.**

- For range events, calibration **helps**. ECE falls from 0.042 to about 0.01, and Brier improves by about 2.7%.
- For gap events, the raw model is **already well calibrated**, and every calibrator makes it slightly worse. The validation backcast had already warned of this: Platt raised gap-event ECE from 0.022 to 0.046 there.

**H5 and H4** (`primary_H4_H5.csv`):

| Family | Result |
|---|---|
| H5, online vs static | 4/4 "no difference detected". Brier differences ±0.2%; coverage-error differences have CIs spanning 0. Holm p 0.74–1.0. |
| H4, high vs mid regime | 4/4 "no regime difference detected" after Holm. The range-event intercept (raw p 0.024) and slope (0.038) are nominally significant before correction. |

**[GUIDE INTERPRETATION] Reading H4.** In mid-volatility test sessions, static-Platt range-event probabilities were too high (intercept −0.64; prevalence 4.8%). In high-volatility sessions they were close to ideal. There's a plausible story: calm periods have fewer events than a model trained across regimes expects. But a family-wise correction prevents a confirmatory claim, and only 12,789 mid-regime rows exist.

**Calibration is not stable within the test.** The rolling 63-session static-Platt slope ranges over 0.56–0.94 for range events and 0.40–1.04 for gap events (`calibration_drift.csv`). In 2022, the worst year, gap-event ECE under static Platt is 0.044 with slope 0.68 (`slices_events.csv`).

**Can conclude.** Post-hoc calibration is target-specific in effect: it helps range events and hurts gap events here. Online recalibration was *not* shown to help.

**Cannot conclude.** That online methods are equivalent to static ones: no equivalence test was pre-registered for Phase 7, and a null is not equivalence (Phase 7 gate §7.3).

### 19.5 Phase 7: do the 90% bounds hold?

**Results** (`interval_metrics.csv`; `slices_intervals.csv`):

| Target | Method | Coverage | Abs. error | Width above q50 | Pinball |
|---|---|---:|---:|---:|---:|
| Range | raw M2 q90 | 0.920 | 0.020 | 0.0190 | 0.002850 |
| | static conformal | 0.888 | 0.012 | 0.0158 | 0.002835 |
| | **ACI** | **0.902** | **0.002** | 0.0172 | 0.002832 |
| | Q0 | 0.894 | 0.006 | 0.0202 | 0.003263 |
| Gap | raw M2 q90 | 0.890 | 0.010 | 0.0111 | 0.002093 |
| | static conformal | 0.878 | 0.022 | 0.0105 | 0.002102 |
| | **ACI** | **0.904** | **0.004** | 0.0122 | 0.002097 |
| | Q0 | 0.894 | 0.006 | 0.0122 | 0.002245 |

| Coverage by year | 2022 | 2023 |
|---|---:|---:|
| Q0, range | 0.840 | 0.949 |
| Q0, gap | 0.842 | 0.947 |
| ACI, range | 0.900 | 0.904 |
| ACI, gap | 0.888 | 0.920 |

**Meaning.**

- **ACI is closest to 90%** for both targets and **steadiest across years**.
- Q0 averages close to 90% only because it under-covers volatile 2022 and over-covers calmer 2023. Those errors cancel in the total, which shows why the per-year breakdown matters.
- Static conformal, fitted in the calm calibration period, **under-covers**: the expected failure under distribution shift (§8.13).

**Can conclude.** Model-based bounds, especially with online adjustment, are much steadier than the trailing-percentile rule.

**Cannot conclude.** That ACI is significantly better than static conformal. H5 found no significant difference (Holm p 1.0 and 0.736), and coverage error over 500 days is a noisy statistic.

### 19.6 Phase 7: how different was the test period?

| Signal | Finding |
|---|---|
| Mean range | train 0.0223 → calibration 0.0267 → test 0.0315 (**+41%** vs train) |
| Mean gap | 0.0088 → 0.0074 → 0.0091 |
| Range-event prevalence | train 10.5%, validation 13.3%, calibration **4.5%**, test 10.6% |
| Gap-event prevalence | 10.5%, 15.5%, **5.0%**, 10.6% |
| Regimes in test | 87,092 high, 12,789 mid, **0 low** |
| Feature drift | `n_valid_sessions` PSI 3.4 (mechanical); long-window range levels 1.39–1.55 |
| CUSUM | RANGE_CONT 1 alarm (2022-05-12); RANGE_EVENT 6 alarms (2021-12-02 to 2022-05-10); gap tasks 0 |
| News coverage | 21% of rows with news (2010) → 65% (2023); mean articles per row 0.38 → 2.60 |

Sources: `target_drift.csv`, `feature_drift_top.csv`, `test_results.json`, `news_coverage_drift.csv` (Phase 7 gate §6).

**Meaning.** The calibrators were fitted on the **calmest** partition and evaluated on a **stormy** one. That every static method under-adjusted is exactly what this shift predicts. It is also why the online and adaptive methods matter, even though H5 could not show their advantage significantly.

### 19.7 One-paragraph synthesis

[GUIDE INTERPRETATION] Market history already contains most of the predictable structure in next-day range and gap risk, and simple recency-weighted averages capture most of that. A tuned boosted-tree model adds about 3–4%, but not everywhere: C4 and logistic regression hold their ground on range size and range events. Stale headline counts add nothing measurable. Probabilities need target-specific calibration. Upper bounds stay honest under a volatility shift only if they keep adapting. All of this is from one two-year, high-volatility window, on surviving large-cap stocks, with date-only news.

---

## Chapter 20: Ablation studies

### 20.1 What an ablation is, and why it is done

An **ablation study** removes or changes one component of a system and measures the effect, holding everything else fixed. The word comes from surgery: removing tissue to see what it did. Ablations answer "which parts of the method actually matter?" Without them, a complex method's success can't be attributed to any of its parts.

### 20.2 Ablations MarketPulse performed

| Ablation | Component varied | Held fixed | Finding | Source |
|---|---|---|---|---|
| **News features (the central ablation)** | A (no news) vs C (+ 13 N1 features) | Learner, hyperparameters, rounds, rows | Removing news changes nothing meaningful (−0.26% to −0.003%) | Phase 6 §4 |
| **Market features** | A vs B (news + calendar, *no* market features) | Learner, hyperparameters, rounds, rows | Removing market data is catastrophic (−7% to −73%), so market history carries the signal | Phase 6 §5 |
| **Model family** | M1 (linear) vs M2 (trees) | Rows, folds; features where comparable | Trees win for size and gap events; linear is slightly better for range events on test | Phase 5 §5 |
| **Feature set** | F1 (17) vs F2 (64/69), **M1 only** | Model family, rows | Small differences (e.g. range events +0.41% vs +0.44% vs E1) | Phase 5 §5 |
| **Retransform** | C4 median vs smearing | Regression | Median is better for MAE; smearing badly hurts on gaps | Phase 4 §7; v2 §4 |
| **E0 smoothing** | Trailing frequency vs Beta(1, 9) smoothed | Window | Equivalent within 2% (smoothed slightly better on test) | Phase 4 §7 |
| **Calibration layer** | none / Platt / isotonic / online Platt | Base model | Helps range events, hurts gap events, online ≈ static | Phase 7 §5 |
| **Interval adjustment** | raw / static conformal / ACI / Q0 | Base q90 model | ACI closest to nominal; static under-covers under shift | Phase 7 §5 |

**What these reveal.**

- The **market features** are essential; the **news features** are dispensable.
- The **learning algorithm** matters modestly and task-dependently.
- The **reliability layer** matters, but which layer helps depends on the target and on whether the calibration period resembles the future.

[GUIDE INTERPRETATION] Note a subtle point about the A vs C ablation. LightGBM's `feature_fraction` (0.57–0.87 for the selected configurations) samples a random subset of features for each tree. Adding 13 news columns changes *which* market features each tree sees. So A and C differ by "news, plus a reshuffling of feature subsets". The effect of this reshuffling is probably small, but it means the comparison is ceteris paribus *up to the random feature subsampling*.

### 20.3 Ablations that would be valuable (not performed)

These are speculative proposals [GUIDE INTERPRETATION]. Each would need a new pre-registration and untouched data, because the 2022–2023 window is spent.

| Proposed ablation | Question it answers |
|---|---|
| **M2 on F1** | Is M2's edge from the learner or from the extra 47 features? (M2 was only run on F2, so this is untested.) |
| **Feature-group removal** inside F2: drop volume, returns, long windows (252) or the event ratios | Which families of market information carry the ML gain? |
| **Remove the long-window features** | They drift most (PSI ≈ 1.4–1.6). Does removing them make the model *more* robust to shift? |
| **Threshold window 60 instead of 252** | Do faster-adapting thresholds stabilise event prevalence and calibration? |
| **Cutoff and lag variants** | With verified-time news, does using same-day news (no lag) change the news result? This is the decisive ablation the data couldn't support. |
| **News-specific tuning of C** | Does a learner tuned for the news features find value that A's settings hide? |
| **Expanding annual refit vs static fit** | How much does refitting help under drift? (Planned as secondary in v1.0 of the spec, dropped for compute in v1.1.) |
| **C4 with a bounded M1** | Would a regularised linear HAR-type model match M2 everywhere? |
| **Seed and search-budget sensitivity** | Would a different random search seed or 30 configurations change the selected model or the verdicts? |

---

## Chapter 21: Critical evaluation

A fair evaluation separates what the project itself acknowledges from what an outside reader notices. It also credits strengths as seriously as it lists weaknesses.

### 21.1 Major strengths

1. **Pre-registration and a single, logged, joint test unlock** (D-052). This is rare in applied ML. It makes the headline numbers credible as genuine out-of-sample results.
2. **Leakage defences that are tested, including against deliberate sabotage.** Truncation and poisoning tests on real data, plus mutation tests that confirm the checks *can* fail.
3. **An honest timestamp policy.** The project declared verified-time news NO-GO rather than pretend FNSPID timestamps are precise, and proved its lag rule safe.
4. **Strong, validation-selected baselines**, with the test-best baseline (C4) reported even though it beats ML.
5. **Dependence-aware inference:** per-date aggregation, HAC with HLN, block bootstrap, Holm. P-values computed naively on 100,000 correlated rows would be wildly over-confident.
6. **Equivalence testing with a precision rule** (D-046). This converts the news null from "absence of evidence" into "evidence of absence, within ±2%", and refuses that conversion where the data are too noisy (Phase 5).
7. **Negative and inconvenient results are reported:** C4 beats ML; M1 beats M2 on range events; news-only is poor; Platt hurts gap events; D-056 and D-057 are documented.
8. **Reproducibility:** config hashes, prediction hashes, run manifests, deterministic LightGBM, and fixture pipelines stamped SYNTHETIC.

### 21.2 Limitations the project acknowledges

From FINAL_REPORT §8 and the gate documents. These are the authors' own statements:

| # | Limitation | Why it matters |
|---|---|---|
| 1 | **Survivorship.** The universe comes from FNSPID's ticker set; delisted and acquired firms remain under-represented | Results describe surviving large-caps, not the market |
| 2 | **Date-only news**, at least one session old | The null says nothing about timely or content-based news |
| 3 | **FNSPID licence** (CC BY-NC) | Non-commercial use only; text not redistributed |
| 4 | **No live data.** Mode B (live forecasts) is blocked; the 20:00 ET cutoff and news latency are unvalidated | No evidence that the system works in real time |
| 5 | **Bar quality.** Finalisation and corporate actions are not independently verified | Possible target noise |
| 6 | **One test window**, 2022–2023: high volatility, no low regime; now spent | Generalisation to calm periods is unknown |
| 7 | **Delegated decisions** not individually reviewed by the owner | Design choices (δ = 2%, splits, universe) have not had a second human review |
| 8 | **Known defects:** M1 blow-up (D-056), the q90 selector (D-057), missing Phase 0 documents (D-002) | Recorded, not patched mid-protocol |

Further acknowledged points:

- the exchangeability caveat for conformal methods;
- no equivalence claims in Phase 7, so H5 nulls are not equivalence;
- news coverage drift across years;
- C reuses A's hyperparameters.

### 21.3 The guide's own observations

These are [GUIDE INTERPRETATION]. They are not stated in the project documents, and they are offered as questions for a careful reader rather than as verdicts.

1. **The range headline depends on a near-tie.** C3 was chosen over C4 as the range reference by a validation margin of about 0.6% (MAE 0.00892 vs 0.00897). The pre-registered rule was followed exactly, and C4 is reported. Still, "ML beats the reference on range size" would have been "ML loses to the reference" had the tie broken the other way. The safest reading of the range result is the pair of numbers: +3.6% vs C3, −1.9% vs C4.
2. **Selection margins were small where test disagreed.** For range events, M2's mean fold loss beat M1's by about 0.4%, while the VAL fold alone favoured M1. On test, M1 was better. With only 12 LightGBM configurations and one search seed, selection noise is plausible.
3. **A wording inconsistency.** Phase 5 gate §3 says selection used the "lowest median loss over rolling-origin folds". The config (`score: mean_primary_loss_over_folds`), the pre-registration and `selection.json` (whose scores of about 1e104 for M1 gap can only be means) all say **mean**. This does not affect any result, but it is the kind of discrepancy a reviewer would flag.
4. **Multiplicity is controlled within families, not across the project.** Each phase's family of four tests is Holm-corrected. Across Phases 5–7 there are 16 confirmatory tests, but no project-wide correction. This is a common, defensible choice, since each family answers a different question. A reader combining verdicts across phases should keep it in mind.
5. **The equivalence margin is a judgement call.** δ = 2% was set by delegation, with the rationale that smaller differences are "not material". No user study backs this. With δ = 0.2%, P1 would no longer be "equivalent".
6. **The ACI guarantee is weak at this sample size** (§16.21). The observed near-nominal coverage is encouraging evidence, not a theoretical assurance.
7. **Feature subsampling slightly loosens the ceteris paribus design** (§20.2).
8. **No seed-sensitivity analysis.** Determinism makes runs reproducible, but it does not show that results are stable to the random search seed.

### 21.4 Mathematical assumptions

| Assumption | Where | Plausibility |
|---|---|---|
| Per-date differentials are stationary, with dependence decaying within about 5 lags | DM-HAC | Reasonable for daily loss differences; violated during abrupt regime changes |
| Blocks of about 20 days capture the dependence | Stationary bootstrap | Reasonable; volatility memory can be longer |
| Exchangeability | Conformal | **Violated** by design (time series under shift). Acknowledged. |
| Median of the log-model error is 0 | C4, M1 retransform | Approximately, if the regression is well specified |
| The Beta(1, 9) prior is reasonable | E0 | Fine: it matches the nominal 10% rate |
| Regime proxy terciles from train apply to test | H4, slices | They apply mechanically; the fact that every test day is mid or high is itself a sign of shift |

### 21.5 Generalisation, reproducibility and bias

- **Generalisation.** The results speak to large, liquid, surviving US companies, 2022–2023, one-day horizon, FNSPID data. Extending them to small caps, other markets, calm regimes or timely news requires new experiments.
- **Reproducibility.** Strong *within* the project: there are rebuild commands, and the hashes are checked. Outside it, anyone needs the FNSPID snapshot (`hf-bf9189c41527`) and a compatible environment. The data are gitignored, so only the code, configs and result files are in the repository.
- **Potential biases:**
  - survivorship, which flatters stability;
  - news coverage drift, which changes what "count" means;
  - selection of the most liquid stocks, which have the most efficient prices, so prediction is harder;
  - possible date-shift errors in FNSPID news, which would bias *towards* finding news value, not against it.

### 21.6 Unanswered research questions

1. Does **verified-time** news (inside the cutoff window) improve gap forecasts?
2. Does **content**, such as sentiment or event type (earnings, M&A, guidance), add value where counts do not?
3. Do the ML gains hold in **calm** regimes, and on a survivorship-free universe?
4. Would a **bounded linear** model (C4 or a stabilised M1) match LightGBM everywhere?
5. Can calibration be made **regime-aware** in a way that survives a family-wise test?

---

## Chapter 22: Where the study fits in the research landscape

### 22.1 What was known before

[ESTABLISHED]

- Volatility clusters, and range-based measures are informative (Parkinson; ARCH and GARCH; HAR).
- Simple volatility benchmarks are hard to beat.
- Boosted trees are strong on tabular data.
- News text is associated with market activity (e.g. Tetlock, 2007).
- Forecast comparisons need dependence-aware tests (Diebold and Mariano), multiple-testing control (Holm), and equivalence logic for nulls (TOST).
- Conformal methods give distribution-free coverage under exchangeability; ACI extends this to shift.

### 22.2 The gap it addressed

Whether a widely available public news dataset, FNSPID, used **without timestamp leakage** and against **strong baselines**, adds predictive value for **next-session range and gap risk**. The answer is bounded by an equivalence margin rather than left as "not significant".

### 22.3 What it contributes

See §12.3: a tight, pre-registered negative result for date-lagged headline activity; a timestamp audit of FNSPID; a strong-baseline ML benchmark that reports its own losses; and a reliability study under a real volatility shift.

### 22.4 What remains unsolved

The value of **timely** and **content-based** news; performance in **calm** regimes; **live** feasibility (latency, cutoff, licensing); **survivorship-free** evaluation.

### 22.5 Future directions

These are the project's own, from FINAL_REPORT §10, each requiring a new pre-registration and untouched data such as 2024 onward from a licensed source:

1. verified-time news from a licensed feed;
2. content features, once a permitted NLP runtime exists;
3. C4 as the range reference, with a bounded M1, as `phase5_v2`;
4. a survivorship-free universe from a point-in-time listing source.

### 22.6 Connections to the wider field of machine learning

[GUIDE INTERPRETATION]

- **Data-centric ML.** Most of the effort, and most of the decisive findings (timestamp classes, seams, survivorship), are about data, not models. That is typical of real-world ML.
- **Evaluation under distribution shift.** The calibration and coverage results are a concrete case study of what happens when deployment data differ from calibration data. The same thing happens to medical, fraud and demand-forecasting models.
- **Tabular ML versus deep learning.** The study reinforces a common finding: on hand-engineered tabular features, small gradient-boosted ensembles and even linear models are competitive.
- **Reproducibility.** Pre-registration and single-unlock test sets are standard in clinical trials and still rare in ML. This project is a worked example of importing those norms.

---

# Part V: From understanding to doing research

## Chapter 23: Reproducing MarketPulse

### 23.1 Reproduction, replication and extension

| Term | Same data? | Same code? | Goal | MarketPulse example |
|---|---|---|---|---|
| **Reproduction** | Yes | Yes | Get the same numbers | Rebuild from the FNSPID snapshot and match the committed hashes |
| **Replication** | No, new data | Same method, possibly new code | Get the same *conclusion* | Re-run the protocol on 2024–2025 from a licensed source |
| **Extension** | Usually new | Modified | Answer a new question | Add verified-time news; add sentiment |

### 23.2 The official implementation

The implementation is this repository. Its layout follows `docs/planning/03_REPOSITORY_STRUCTURE.md`:

| Path | Contents |
|---|---|
| `src/marketpulse/` | The library: `audit/`, `phase2/`, `features/`, `labels/`, `news/`, `datasets/`, `baselines/`, `ml/` (`folds.py`, `search.py`, `gbm.py`, `linear.py`, `phase5.py`, `phase6.py`, `phase7.py`, `testlock.py`), `evaluation/` (`inference.py`, `calibration.py`, `intervals.py`, `regimes.py`, `shift.py`) |
| `scripts/` | Command-line entry points per phase (`phase1/` … `phase8/`, `research/`, `report/`, `monitor/`) |
| `configs/` | Every setting, hash-tracked. `configs/forecast.yaml` and `configs/universe.yaml` are frozen Phase 0 pilot files: never edit them. |
| `experiments/preregistrations/` | The Phase 5, 6 and 7 pre-registrations |
| `reports/` | Every committed result (CSV and JSON) and manifest |
| `tests/` | `unit/`, `integration/` (fixture pipelines) and `leakage/` |
| `data/` | Gitignored: raw, curated and processed data |

### 23.3 Environment

From README §"Setup" and FINAL_REPORT §9, on Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install polars pyarrow pandas exchange_calendars pyyaml pytest
.venv\Scripts\python -m pip install "lightgbm>=4.5"  # the [ml] extra in pyproject.toml (D-049); scipy comes with it
.venv\Scripts\python -m pytest                      # unit, integration and leakage suites
```

The versions behind the published results are Python 3.11.9, polars 2.2.0, numpy 2.4.6, pyarrow 26.0.1, LightGBM 4.7.0, scipy 1.17.1, exchange_calendars 4.13.4 and PyYAML 6.0.5. Pin them for an exact reproduction.

> **Do not install DuckDB or torch to "fix" anything.** The project deliberately runs without them: both are blocked by Application Control on the original workstation. Adding a dependency requires a decision-log entry.

### 23.4 Learn the pipeline first, on synthetic data

Every phase has a **fixture** mode that runs end to end on a small synthetic dataset. You don't need the 29.6 GB download for this. The outputs are stamped `SYNTHETIC - NOT PERFORMANCE EVIDENCE`.

```powershell
.venv\Scripts\python scripts/phase3/mp3.py build --fixture
.venv\Scripts\python scripts/phase4/mp4.py run --fixture
.venv\Scripts\python scripts/phase5/mp5.py fixture        # also: mp6.py fixture, mp7.py fixture
```

This is the best way to understand the data flow before touching real data.

### 23.5 The real data pipeline

1. **Get FNSPID.** `scripts/phase1/download_fnspid.py` downloads a pinned Hugging Face revision (snapshot `hf-bf9189c41527`) into `data/raw/`, about 29.6 GB, and verifies the SHA-256 of each file. Then stage and audit with the other Phase 1 scripts (README "Phase 1 audit scripts").
2. **Rebuild**, in this order (FINAL_REPORT §9):

```powershell
.venv\Scripts\python -I scripts/phase2/build_canonical.py --config configs/phase2/fnspid_canonical_v2.yaml
.venv\Scripts\python scripts/phase3/mp3.py build --build-config configs/dataset_build/v2.yaml --dataset-version mp-dataset-v2-track-r --out data/processed/phase3_v2
.venv\Scripts\python -I scripts/phase3/real_leakage_check.py --curated data/curated_v2 --report-dir reports/phase3_v2 --build-config configs/dataset_build/v2.yaml
.venv\Scripts\python scripts/phase4/mp4.py precheck --universe v2 ; .venv\Scripts\python scripts/phase4/mp4.py run --universe v2
.venv\Scripts\python scripts/phase5/mp5.py precheck ; .venv\Scripts\python scripts/phase5/mp5.py select
.venv\Scripts\python scripts/research/run_to_freeze.py
.venv\Scripts\python scripts/research/unlock_test.py --check
```

3. **Configure experiments** only through the YAML files in `configs/`. Their SHA-256 values are recorded in every manifest. A changed config is a different experiment.
4. **Training** happens inside `mp5.py select` (folds and search) and `run_to_freeze.py` (final fits and freezes for Phases 5–7). Selection took about 66 minutes on the original workstation.
5. **Evaluation.** The joint unlock is already logged. `mp5.py`, `mp6.py` and `mp7.py evaluate` verify that the predictions match the frozen hashes before computing anything. **Re-running them to obtain different results is prohibited** (D-052). Re-running them to confirm the *same* results is the purpose of reproduction.

### 23.6 Comparing your results with the published ones

| Check | How |
|---|---|
| Inputs identical | Compare lineage hashes: Phase 3 v2 `49d08151…`; Phase 4 v2 run content `bce2471f…` |
| Configs identical | SHA-256 of each config against FINAL_REPORT §9 |
| Predictions identical | The evaluators check them against `freeze.json` hashes automatically |
| Metrics identical | Diff your `reports/phase*/test/*.csv` against the committed versions |
| Leakage audit | `real_leakage_check.json` should report `all_identical: true` |

If your environment differs (another OS, other library versions), small floating-point differences are possible. LightGBM's determinism settings are designed to make identical environments give identical results. Report any difference you find, together with its cause.

### 23.7 What you cannot reproduce from the repository alone

- **The data.** Gitignored, by licence and size. You need the FNSPID snapshot.
- **The unlock event.** It happened once, and that cannot be repeated.
- **Live operation (Mode B).** It was never built, because no licensed live provider exists for this use.

---

## Chapter 24: Designing research extensions

### 24.1 Where extension ideas come from

| Source of ideas | Question to ask | MarketPulse prompt |
|---|---|---|
| Limitations | "What if this were removed?" | Date-only news; survivorship |
| Assumptions | "What if this were false, or different?" | Exchangeability; 20:00 cutoff |
| Surprising results | "Why did that happen?" | C4 beats ML on range; Platt hurts gap events |
| Distribution shift | "Does it hold elsewhere?" | Calm regimes; other markets |
| Robustness | "What breaks it?" | M1 blow-up; drifting long-window features |
| Efficiency | "Can it be cheaper or faster?" | Smaller feature sets; fewer trees |
| Optimisation | "Would a different learner or objective help?" | Bounded linear models; boosting on C4 residuals |
| Failure cases | "Where is it worst?" | 2023 range events; the mid-regime calibration intercept |

**Rules for every MarketPulse extension.** It is a **new** experiment:

- it needs a new pre-registration;
- it needs **untouched** test data (e.g. 2024 onward), because the 2022–2023 window is spent;
- it gets a `*_v2` label.

Everything below is **speculative**: proposals, not findings.

### 24.2 Extension A: verified-time news and the overnight gap

- **Research question.** Does news published between the close and the cutoff (16:00–20:00 ET), with verified timestamps, improve next-session **gap** forecasts?
- **Motivation.** Gaps happen while the market is closed, exactly when after-hours news (often earnings) arrives. The lag rule threw this news away.
- **Hypothesis.** C beats A on GAP_CONT and GAP_EVENT by more than δ = 2%, with a smaller effect on range (H3 in a useful direction).
- **Modification.** A licensed news feed with first-seen timestamps. Class A features in the window $(\text{cutoff}(t-1), \text{cutoff}(t)]$.
- **Design.**
  - Pre-register.
  - Keep A frozen; build C with the same learner.
  - Measure feed latency against the cutoff (the project has a poller ready but no key).
  - Use 2024+ test data.
- **Metrics.** As P1–P4, plus the H3 contrast.
- **Challenges.** Licensing (several providers restrict ML use, cf. D-035); verifying timestamps; small samples of after-hours news per stock.
- **Meaningful contribution.** A bounded estimate of timely news value, positive *or* equivalent, under no-leakage rules. Either outcome is informative.

### 24.3 Extension B: content features

- **Question.** Does headline *content* (sentiment, event type such as earnings, guidance, M&A or litigation) add value where activity counts do not?
- **Motivation.** Counts ignore what the news says.
- **Hypothesis.** Event-type indicators improve gap-event probability (P4) beyond A.
- **Modification.** Planned step N2 (FinBERT), or a lighter permitted classifier. It must run within the workstation policy, with no circumvention.
- **Design.**
  - Classify headlines; aggregate per duplicate group, then per stock and window.
  - Add a `has_news` indicator with neutral zero-fill (research plan §6).
  - Run the same A-vs-C ablation.
- **Metrics.** P1–P4; reliability of the event probabilities.
- **Challenges.** Model availability; classifier errors; the licence (no redistribution of text).
- **Contribution.** It separates "news is redundant" from "news counts are a poor representation".

### 24.4 Extension C: a stronger range reference and a hybrid model

- **Question.** Does an ML model beat **C4** on range size if it learns C4's *residuals*?
- **Motivation.** C4 is the test-best range model. ML may capture what C4 misses.
- **Hypothesis.** A residual LightGBM, $\hat R = \text{C4} + f(\mathbf x)$, beats C4 by more than δ.
- **Modification.** Fit C4; train LightGBM on $R - \hat R_{C4}$ with the `l1` objective. Use C4 as the pre-registered reference (FINAL_REPORT §10.3). Add a bounded M1 as a further candidate (D-056).
- **Design.** Same folds, same budget (or a larger pre-declared one), a new test window.
- **Metrics.** MAE, DM-HAC, Holm, TOST (check D-046 attainability on validation).
- **Challenges.** Residual targets are noisy, and there is limited room above C4.
- **Contribution.** It shows whether nonlinear learning adds anything beyond the best linear structure.

### 24.5 Extension D: regime-aware calibration

- **Question.** Does conditioning the calibrator on the ex-ante regime improve event probability reliability?
- **Motivation.** The H4 point estimates (an intercept of −0.64 in the mid regime) hint at regime-dependent miscalibration, though not significantly.
- **Hypothesis.** A Platt calibrator with a regime term, $\sigma(a + a_{\text{regime}} + b\cdot\operatorname{logit}\hat p)$, lowers ECE and Brier versus static Platt in the mid and low regimes.
- **Design.**
  - The calibration partition must contain all regimes. 2020-07 to 2021-12 may not.
  - Pre-register the regime cut-points (frozen on train).
  - Evaluate on a window that includes a calm period.
- **Metrics.** Brier, ECE, slope and intercept per regime; DM on Brier.
- **Challenges.** Few events in calm regimes; regime labels themselves drift.
- **Contribution.** A practical recipe for calibration that adapts to market conditions.

### 24.6 Extension E: robustness to level shifts

- **Question.** Do *relative* features (each long-window level divided by the stock's own trailing median) make ML forecasts more robust to volatility level shifts?
- **Motivation.** The long-window range levels show the largest drift (PSI about 1.4–1.6), and trees can't extrapolate beyond the levels seen in training.
- **Hypothesis.** A model on scale-free features shows less error drift (smaller CUSUM excursions) and equal or better MAE.
- **Design.** An ablation, F2 vs F2-relative, with the same learner, on a new window.
- **Metrics.** MAE; rolling error drift; PSI of the new features.
- **Contribution.** Guidance on feature design for non-stationary financial data.

### 24.7 Extension F: replication on a survivorship-free universe

- **Question.** Do the Phase 5–7 conclusions hold when delisted and acquired firms are included?
- **Design.** A point-in-time listing source (FINAL_REPORT §10.4); the same protocol; report both universes.
- **Contribution.** It tests the generality of the main results, including the news null.

---

## Chapter 25: Building your own research workflow

### 25.1 Finding papers

- **arXiv** (https://arxiv.org): ML and quantitative-finance preprints (`cs.LG`, `stat.ML`, `q-fin.*`). Remember these are not peer-reviewed.
- **Google Scholar** (https://scholar.google.com) and **Semantic Scholar** (https://www.semanticscholar.org): search, citation counts, "cited by" trails.
- **SSRN** (https://www.ssrn.com): finance and economics working papers.
- Start from a key paper and move both **backwards** (its references) and **forwards** (papers citing it).

### 25.2 Reading papers

Use the four-pass method (Chapter 10). Keep a one-page note per paper with these headings:

- question;
- data;
- method;
- baselines;
- metric;
- main result, with its uncertainty;
- limitations;
- what I would test next.

### 25.3 Identifying a research gap

A gap is not "nobody has done exactly this". It is "the existing evidence can't answer this question". Typical gaps are:

- leakage-prone evaluations;
- weak baselines;
- untested regimes or markets;
- missing equivalence analysis;
- inaccessible data.

MarketPulse's gap was mostly of the evaluation kind.

### 25.4 Reviewing related work

Organise it by **approach**, not by paper. For each approach, record what it assumes, where it works and where it fails. Chapter 14 is an example.

### 25.5 Building mathematical foundations

Learn the maths **as you need it**, driven by the paper in front of you. This guide's Chapter 5 is a model of the method: an essential/useful/not-needed map, then targeted study (resources in Chapter 27).

### 25.6 Reproducing before extending

Always reproduce the baseline result first. If you can't reproduce it, you can't interpret your extension. Keep the reproduction's numbers next to the original's.

### 25.7 Designing and pre-registering an experiment

A minimal pre-registration template, modelled on `experiments/preregistrations/`:

```markdown
# Pre-registration: <experiment id> (commit this BEFORE any test-set access)
- Question and hypotheses (null and alternative), one per primary test
- Data: source, snapshot hash, universe, date range, exclusions with reason codes
- Splits: train / validation / calibration / test dates; embargo; split-file hash
- Targets and point-in-time rules (cutoff, availability, lags)
- Models: candidates, feature sets, search space, budget, seeds, selection rule, tie-break
- References: how the comparison baseline is chosen (on validation only)
- Metrics: primary loss per task (consistent for the forecast type); secondary list
- Inference: test, variance estimator, bootstrap, multiplicity correction, equivalence margin and precision rule
- Verdict rules: improvement / worse / equivalent / inconclusive, stated in advance
- Test access: one logged unlock; what happens if a defect is found afterwards
```

### 25.8 Conducting experiments

- Put every setting in a config file, and hash it.
- Fix the seeds; record library versions.
- Keep logs and run manifests: revision, dirty flag, input hashes, output hashes.
- Never overwrite raw data. Count every exclusion with a reason code.
- Run leakage tests, including a deliberate mutation that must be caught.

### 25.9 Analysing results

- Report effect sizes with CIs, not just p-values.
- Use dependence-aware inference for time series.
- Correct for multiplicity within each pre-declared family.
- Use equivalence tests to support "no effect" claims, only where they are attainable.
- Label exploratory analyses (slices, secondary comparisons) clearly.

### 25.10 Writing the report

- Follow the anatomy of Chapter 9.
- Put the answer first, with its size and uncertainty.
- Report negative and inconvenient results with the same care as positive ones.
- Tie every number to a file or manifest.
- Write the limitations as if you were the harshest reviewer.

### 25.11 Preparing for academic submission (brief)

MarketPulse was not submitted, so this is general guidance:

- pick a venue whose scope matches;
- follow its formatting and anonymisation rules;
- include a limitations statement;
- release code and, where licences allow, data or exact retrieval instructions;
- state the data licences: for FNSPID, non-commercial terms and no text redistribution;
- expect reviewers to ask exactly the questions in Chapters 10 and 21.

---

# Part VI: Reference and self-assessment

## Chapter 26: Glossary

Each entry gives: **Technical** definition · **Plain** explanation · **Where** it is used generally · **MarketPulse** relevance.

**Ablation study.** *Technical:* an experiment that removes or alters one component while holding the rest fixed. *Plain:* take one part out and see what breaks. *Where:* evaluating complex methods. *MarketPulse:* Phase 6 (A vs C) is the central ablation (Ch. 20).

**ACI (adaptive conformal inference).** *Technical:* conformal prediction whose miscoverage target is updated online by $\alpha_{t+1} = \alpha_t + \gamma(\alpha - \text{err}_t)$. *Plain:* a risk bound that widens after misses and narrows after easy days. *Where:* forecasting under distribution shift. *MarketPulse:* the H5 online arm for q90; coverage 0.902 (range) and 0.904 (gap) (Eq. 32).

**Activation function.** *Technical:* a nonlinear function applied to a neuron's weighted sum. *Plain:* the bend that lets networks learn curves. *Where:* neural networks. *MarketPulse:* only the sigmoid is used, inside logistic models (§7.2).

**Algorithm.** *Technical:* a finite procedure for computing a result. *Plain:* a recipe. *Where:* everywhere. *MarketPulse:* e.g. EWMA, gradient boosting, pool-adjacent-violators.

**Autocorrelation.** *Technical:* the correlation of a series with its own lagged values. *Plain:* today resembles yesterday. *Where:* time series. *MarketPulse:* why HAC variance and the block bootstrap are needed (§16.14, §16.16).

**`available_at_utc`.** *Technical:* the earliest UTC instant at which a datum may be used. *Plain:* when we could have known it. *Where:* point-in-time systems. *MarketPulse:* usable only if `≤ cutoff_utc(t)`; date-only news gets Eq. 6.

**Backpropagation.** *Technical:* the reverse-mode chain rule for computing gradients in layered models. *Plain:* passing blame for the error back through the network. *Where:* neural networks. *MarketPulse:* not used.

**Baseline.** *Technical:* a reference method a proposed method must beat. *Plain:* the bar to clear. *Where:* all empirical ML. *MarketPulse:* C0–C4, E0, E1, Q0. The *primary reference* is the validation-best one (§15.5).

**Batch, epoch, iteration.** *Technical:* respectively the rows per gradient step, one full pass over the data, and one update. *Plain:* the units of training progress. *Where:* neural-network training. *MarketPulse:* the analogous unit is the boosting round.

**Bernoulli variable.** *Technical:* a random variable taking 1 with probability $p$, else 0. *Plain:* a yes/no outcome. *Where:* binary classification. *MarketPulse:* each event label.

**Beta prior.** *Technical:* a distribution on [0, 1] conjugate to the Bernoulli likelihood. *Plain:* a starting guess for a rate, worth a few pretend observations. *Where:* Bayesian estimation. *MarketPulse:* E0 smoothed, Beta(1, 9) (Eq. 10).

**Bias (in a neuron or regression).** *Technical:* the additive constant term. *Plain:* a baseline shift. *Where:* neural networks, linear models (where it is called the intercept). *MarketPulse:* $\beta_0$ in E1, M1, C4.

**Bias (statistical).** *Technical:* a systematic difference between an estimator's expectation and the truth. *Plain:* being wrong in a consistent direction. *Where:* all of statistics. *MarketPulse:* survivorship bias; Platt calibrators fitted in a calm period being biased low for a stormy one.

**Block bootstrap / stationary bootstrap.** *Technical:* resampling contiguous blocks (of geometric random length, for the stationary version) to preserve dependence. *Plain:* reshuffling whole weeks rather than single days. *Where:* time-series inference. *MarketPulse:* mean block 20, 1,000 draws, seed 20261216 (§16.16).

**Boosting round.** *Technical:* one iteration of gradient boosting, adding one tree. *Plain:* one more editor improving the draft. *Where:* GBDT libraries. *MarketPulse:* 83 rounds for range, 322 for gap, and so on (§8.10).

**Brier score.** *Technical:* the mean squared difference between probability and outcome. *Plain:* how far off your probabilities were, squared. *Where:* weather, medicine, ML. *MarketPulse:* the primary event loss (Eq. 15).

**Calibration (of probabilities).** *Technical:* agreement between predicted probabilities and observed frequencies. *Plain:* "70% chance" really happens 70% of the time. *Where:* any probabilistic forecast. *MarketPulse:* Phase 7; Platt helps range events and hurts gap events.

**Calibration partition.** *Technical:* a held-out time slice used only to fit post-hoc calibrators and conformal offsets. *Plain:* the rehearsal room for fine-tuning probabilities. *Where:* MarketPulse-specific usage. *MarketPulse:* 2020-07-01 to 2021-12-30.

**Calibration slope and intercept.** *Technical:* the coefficients of a logistic regression of $y$ on $\operatorname{logit}\hat p$; ideal values are 1 and 0. *Plain:* is the model too extreme (slope < 1), or too high or low on average (intercept)? *Where:* clinical prediction, forecasting. *MarketPulse:* Eq. 23; H4.

**Ceteris paribus.** *Technical:* all other things being equal. *Plain:* change one thing only. *Where:* experiments. *MarketPulse:* the A vs C design (§15.7).

**Class A / B / C (timestamp classes).** *Technical:* respectively verified point-in-time; date-level and lag-only; unverified, audit only. *Plain:* how much we trust a news item's time. *Where:* MarketPulse data plan. *MarketPulse:* FNSPID has 0 Class A records; news is used as date-only lagged.

**Class imbalance.** *Technical:* unequal class frequencies. *Plain:* the thing you care about is rare. *Where:* fraud, medicine, events. *MarketPulse:* about 10% event rate; hence Brier and PR-AUC rather than accuracy.

**Classification / regression.** *Technical:* predicting a category / predicting a number. *Plain:* "which kind?" / "how much?". *Where:* supervised learning. *MarketPulse:* two event tasks / two size tasks.

**Conditional probability.** *Technical:* $P(A\mid B) = P(A \cap B)/P(B)$. *Plain:* the chance of A once you know B. *Where:* all probability. *MarketPulse:* forecasting is estimating $P(\text{event}\mid\text{features})$.

**Confidence interval (CI).** *Technical:* an interval from a procedure that covers the true parameter with a stated long-run frequency. *Plain:* a range of plausible values. *Where:* all of statistics. *MarketPulse:* a 95% bootstrap CI on every relative improvement.

**Conformal prediction (split conformal).** *Technical:* calibrating a prediction set or bound using held-out conformity scores, with a finite-sample coverage guarantee under exchangeability. *Plain:* adjust the bound by the right quantile of past misses. *Where:* uncertainty quantification. *MarketPulse:* static q90 arm (Eq. 31).

**Consistent scoring function.** *Technical:* a loss whose expected value is minimised by the target functional (mean, median, quantile, probability). *Plain:* a score that rewards forecasting the thing you said you would forecast. *Where:* forecast evaluation. *MarketPulse:* MAE ↔ median, pinball ↔ quantile, Brier ↔ probability.

**Covariate shift / prior shift / concept shift.** *Technical:* changes in $P(x)$, in $P(y)$, or in $P(y\mid x)$. *Plain:* the inputs change, how common outcomes are changes, or the rules change. *Where:* deployment. *MarketPulse:* all three are plausible in 2022–2023 (§4.12).

**Cross-entropy.** *Technical:* $-\sum y\ln\hat p$; equal to log loss for binary outcomes. *Plain:* average surprise. *Where:* classification training. *MarketPulse:* the secondary event metric.

**CUSUM.** *Technical:* a cumulative-sum control chart that alarms when the accumulated deviation exceeds a threshold. *Plain:* an alarm for a persistent change, ignoring blips. *Where:* quality control, monitoring. *MarketPulse:* k = 0.5, h = 5, on standardised loss differentials (Eq. 30).

**Cutoff.** *Technical:* the instant after which no new information may enter a forecast. *Plain:* the deadline for inputs. *Where:* forecasting systems. *MarketPulse:* 20:00 America/New_York on the origin day, PROVISIONAL.

**Data leakage.** *Technical:* the use of information unavailable at prediction time during training or evaluation. *Plain:* accidental cheating. *Where:* all ML. *MarketPulse:* prevented by availability rules, truncation tests and the label firewall (§4.10).

**Date-only lagged (`date_only_lagged`).** *Technical:* the news variant where date-only records become available at the cutoff of the first session after their date. *Plain:* news is used one evening late, to be safe. *Where:* MarketPulse. *MarketPulse:* the only testable news class (Eq. 6).

**Decision tree.** *Technical:* a piecewise-constant model defined by recursive binary splits on features. *Plain:* a flowchart of yes/no questions ending in a prediction. *Where:* tabular ML. *MarketPulse:* the building block of LightGBM.

**Deep learning.** *Technical:* ML with many-layered neural networks. *Plain:* big neural networks. *Where:* images, text, speech. *MarketPulse:* not used; FinBERT was blocked.

**Design matrix.** *Technical:* the $n \times p$ matrix of features. *Plain:* the input table. *Where:* regression and ML. *MarketPulse:* must never contain `y_*` columns, news (in Phase 5) or `security_id`.

**Diebold–Mariano (DM) test.** *Technical:* a test of equal expected loss using the mean of the loss differential and its long-run variance. *Plain:* is one forecaster really more accurate, allowing for dependence? *Where:* forecast comparison. *MarketPulse:* the primary test, with HAC and HLN (Eqs. 19–21).

**Distribution shift.** *Technical:* any change in the data-generating distribution between training and use. *Plain:* the world changed. *Where:* deployment. *MarketPulse:* test ranges +41% vs train; no low-volatility test day.

**Early stopping.** *Technical:* halting iterative training when the held-out loss stops improving for a set patience. *Plain:* stop before memorising. *Where:* boosting, neural networks. *MarketPulse:* patience 100 rounds.

**ECE (expected calibration error).** *Technical:* the weighted mean absolute gap between mean predicted probability and event rate across bins. *Plain:* the average calibration miss. *Where:* classification. *MarketPulse:* 10 equal-mass bins (Eq. 24).

**Embargo.** *Technical:* a gap left between training and evaluation periods to stop label overlap. *Plain:* a buffer day. *Where:* financial ML. *MarketPulse:* one session between partitions and in each fold.

**Equivalence margin (δ).** *Technical:* the smallest effect size of interest, used to define practical equivalence. *Plain:* "anything smaller than this doesn't matter". *Where:* equivalence and non-inferiority testing. *MarketPulse:* δ = 2% relative (D-017).

**Event (MarketPulse).** *Technical:* $\mathbb{1}[x_{t+1} > Q_t]$, with $Q_t$ the 227th of the last 252 values. *Plain:* an unusually big day *for this stock*. *Where:* MarketPulse. *MarketPulse:* tasks T3 and T4 (Eqs. 4–5).

**EWMA.** *Technical:* an exponentially weighted moving average, $s_k = (1-\alpha)s_{k-1} + \alpha x_k$. *Plain:* an average that cares more about recent days. *Where:* volatility, smoothing. *MarketPulse:* C3; `ewma_5` is the top range feature.

**Exchangeability.** *Technical:* a joint distribution invariant to permutations of the observations. *Plain:* the order doesn't matter. *Where:* conformal theory, permutation tests. *MarketPulse:* violated by time series; hence the caveat.

**Feature / feature engineering.** *Technical:* an input variable / the construction of input variables. *Plain:* the clues you give the model / designing good clues. *Where:* all ML. *MarketPulse:* 62 market features plus EWMAs, event ratios and 13 news features.

**FinBERT.** *Technical:* a BERT language model adapted to financial text for sentiment classification (Araci, 2019). *Plain:* a model that reads a headline and says positive, negative or neutral. *Where:* financial NLP. *MarketPulse:* planned (N2), blocked (D-050).

**FNSPID.** *Technical:* the Financial News and Stock Price Integration Dataset (Dong, Fan and Peng, 2024). *Plain:* a big free dataset of stock prices and news headlines. *Where:* financial ML research. *MarketPulse:* the only data source; snapshot `hf-bf9189c41527`.

**Forecast origin / target session.** *Technical:* the session at whose cutoff the forecast is made / the session being forecast. *Plain:* "today evening" / "tomorrow". *Where:* forecasting. *MarketPulse:* $t$ and $t+1$.

**Freeze.** *Technical:* committing a model's predictions and parameters with hashes before test access. *Plain:* sealing your answers before the exam is marked. *Where:* MarketPulse governance. *MarketPulse:* `reports/phase{5,6,7}/freeze.json`.

**Gap (overnight).** *Technical:* $\lvert\ln(O_{t+1}/C_t)\rvert$. *Plain:* the jump between yesterday's close and today's open. *Where:* finance. *MarketPulse:* tasks T2 and T4 (Eq. 2).

**Gate decision.** *Technical:* a documented GO / CONDITIONAL GO / NO-GO verdict at the end of a phase. *Plain:* a checkpoint ruling. *Where:* MarketPulse process. *MarketPulse:* `docs/PHASE_*_GATE_DECISION.md`.

**Generalisation.** *Technical:* performance on unseen data from the target distribution. *Plain:* doing well on the real exam. *Where:* all ML. *MarketPulse:* measured once, on 2022–2023.

**Gradient / gradient descent.** *Technical:* the vector of partial derivatives / iterative steps along the negative gradient. *Plain:* the uphill direction / walking downhill. *Where:* model training. *MarketPulse:* the conceptual basis of boosting (§8.10).

**Gradient boosting.** *Technical:* an additive ensemble where each weak learner fits the negative gradient of the loss. *Plain:* many small trees, each fixing the last ones' mistakes. *Where:* tabular ML. *MarketPulse:* M2 (LightGBM).

**HAC variance (Newey–West).** *Technical:* an autocorrelation-consistent long-run variance estimator with Bartlett weights. *Plain:* a variance that accounts for days not being independent. *Where:* econometrics. *MarketPulse:* lag 5 for 500 dates (Eq. 19).

**HAR.** *Technical:* the heterogeneous autoregressive model regressing future volatility on daily, weekly and monthly averages (Corsi, 2009). *Plain:* tomorrow ≈ a blend of today, this week and this month. *Where:* volatility forecasting. *MarketPulse:* C4 is "HAR-inspired" on log range and gap (Eq. 8).

**HLN correction.** *Technical:* the Harvey–Leybourne–Newbold small-sample adjustment to the DM statistic, using t critical values. *Plain:* makes the DM test less trigger-happy in small samples. *Where:* forecast comparison. *MarketPulse:* Eq. 21.

**Holm correction.** *Technical:* step-down family-wise error control (Eq. 26). *Plain:* raises the bar when you run several tests. *Where:* multiple testing. *MarketPulse:* each family of four tests.

**Hyperparameter.** *Technical:* a setting fixed before training that governs learning. *Plain:* a knob you set, not one the model learns. *Where:* all ML. *MarketPulse:* `num_leaves`, `learning_rate`, `min_data_in_leaf`, `feature_fraction`, `lambda_l2`, λ.

**Inference.** *Technical:* (1) in ML, applying a trained model to new inputs; (2) in statistics, drawing conclusions with uncertainty. *Plain:* (1) using the model, (2) deciding what the data show. *Where:* both fields. *MarketPulse:* both senses; `evaluation/inference.py` is sense 2.

**Isotonic regression.** *Technical:* least-squares fitting of a monotone step function (pool-adjacent-violators). *Plain:* a calibration curve that only goes up. *Where:* calibration. *MarketPulse:* the secondary static calibrator.

**KL divergence.** *Technical:* $\sum P\ln(P/Q)$. *Plain:* how different two distributions are. *Where:* information theory, ML. *MarketPulse:* PSI is its symmetric version.

**Label / target.** *Technical:* the outcome variable to predict. *Plain:* the correct answer. *Where:* supervised learning. *MarketPulse:* `y_range_log`, `y_gap_abs_log`, `y_range_event`, `y_gap_event`.

**Label firewall.** *Technical:* code that nulls test-partition labels before any modelling code receives the data. *Plain:* the answers are blacked out until exam day. *Where:* MarketPulse. *MarketPulse:* `load_view(reveal_test=False)`.

**Learning rate.** *Technical:* the step-size multiplier in iterative optimisation, or the shrinkage on each boosting tree. *Plain:* how bold each update is. *Where:* all iterative training. *MarketPulse:* 0.018–0.049 in the selected LightGBM models.

**LightGBM.** *Technical:* a histogram-based, leaf-wise gradient-boosted decision tree library (Ke et al., 2017). *Plain:* a fast tree-ensemble tool. *Where:* tabular ML. *MarketPulse:* M2, selected for all four tasks.

**Likelihood / maximum likelihood.** *Technical:* the probability of the observed data given the parameters / choosing the parameters that maximise it. *Plain:* how well a model explains what happened / picking the best explanation. *Where:* statistics. *MarketPulse:* logistic models and Platt scaling.

**Log loss.** *Technical:* the mean negative log-likelihood for binary outcomes (Eq. 16). *Plain:* a harsh penalty for confident mistakes. *Where:* classification. *MarketPulse:* the secondary event metric.

**Logistic regression.** *Technical:* a linear model of log-odds with a sigmoid link (Eq. 11). *Plain:* a weighted sum turned into a probability. *Where:* everywhere. *MarketPulse:* E1, M1 events, Platt.

**Look-ahead.** *Technical:* using future information in a feature or decision. *Plain:* peeking at tomorrow. *Where:* time series. *MarketPulse:* forbidden, tested for, and mutation-checked.

**MAE.** *Technical:* mean absolute error. *Plain:* the average miss. *Where:* regression. *MarketPulse:* the primary size loss.

**Median.** *Technical:* the 0.5-quantile. *Plain:* the middle value. *Where:* robust statistics. *MarketPulse:* the forecast target for the size tasks; C2.

**Mode A / Mode B.** *Technical:* historical replay / live forecasting. *Plain:* looking back / running for real. *Where:* the MarketPulse PRD. *MarketPulse:* only Mode A exists; Mode B is blocked.

**Model.** *Technical:* a parametrised function mapping inputs to outputs, with fitted parameters. *Plain:* the trained predictor. *Where:* all ML. *MarketPulse:* e.g. M2_F2.

**Multiple testing.** *Technical:* inflation of false-positive risk when many hypotheses are tested. *Plain:* test enough things and something looks significant by luck. *Where:* all science. *MarketPulse:* Holm within families.

**Null hypothesis.** *Technical:* the default hypothesis a test tries to reject. *Plain:* "nothing is going on". *Where:* hypothesis testing. *MarketPulse:* e.g. "equal expected loss".

**Order statistic.** *Technical:* the $k$-th smallest value in a sample. *Plain:* the value at a given rank after sorting. *Where:* quantiles. *MarketPulse:* the event threshold and the conformal offset.

**Overfitting / underfitting.** *Technical:* fitting noise and generalising poorly / failing to capture structure. *Plain:* memorising / not learning enough. *Where:* all ML. *MarketPulse:* controlled by regularisation and early stopping.

**p-value.** *Technical:* the probability under the null of a statistic at least as extreme as observed. *Plain:* how surprising the data would be if nothing were going on. *Where:* hypothesis testing. *MarketPulse:* raw and Holm-adjusted values are reported.

**Panel data.** *Technical:* repeated observations of multiple units over time. *Plain:* many stocks × many days. *Where:* econometrics. *MarketPulse:* the data structure.

**Parameter.** *Technical:* a quantity learned from data. *Plain:* a number the model figures out. *Where:* all models. *MarketPulse:* coefficients, split thresholds, leaf values.

**Persistence.** *Technical:* the forecast $\hat x_{t+1} = x_t$. *Plain:* same as today. *Where:* forecasting benchmarks. *MarketPulse:* C0.

**Pinball loss.** *Technical:* the asymmetric absolute loss $\rho_\tau$ (Eq. 14). *Plain:* a penalty that is tougher on misses in one direction. *Where:* quantile regression. *MarketPulse:* q90 evaluation; half-MAE at τ = 0.5 in Phase 6.

**Platt scaling.** *Technical:* logistic recalibration of scores, $\sigma(a + b\operatorname{logit}\hat p)$. *Plain:* stretching and shifting probabilities to fit reality. *Where:* calibration. *MarketPulse:* the primary static calibrator; also run online.

**Point-in-time.** *Technical:* every value reflects only information available at its timestamp. *Plain:* no hindsight. *Where:* financial data. *MarketPulse:* features, universe, thresholds, regimes.

**Pooled model.** *Technical:* one model fitted across all units. *Plain:* one model for all stocks. *Where:* panel modelling. *MarketPulse:* D-018; `security_id` excluded.

**Power.** *Technical:* the probability of rejecting a false null. *Plain:* the chance of detecting a real effect. *Where:* study design. *MarketPulse:* replaced by the D-046 precision rule for equivalence.

**PR-AUC / average precision.** *Technical:* the area under the precision–recall curve. *Plain:* how well the model ranks rare events, rewarding precision. *Where:* imbalanced classification. *MarketPulse:* 0.317 (range events), 0.215 (gap events) for M2.

**Pre-registration.** *Technical:* a time-stamped, committed analysis plan written before outcome data are seen. *Plain:* writing down the rules before playing. *Where:* clinical trials, psychology, increasingly ML. *MarketPulse:* `experiments/preregistrations/phase{5,6,7}_v1.md`.

**Precision rule (D-046).** *Technical:* equivalence may be claimed only if the validation CI half-width is at most δ. *Plain:* don't claim "no difference" unless you could measure finely enough. *Where:* MarketPulse. *MarketPulse:* unattainable in Phase 5; attainable in Phase 6 (Eq. 28).

**Prevalence.** *Technical:* the proportion of positive cases. *Plain:* how often events happen. *Where:* classification. *MarketPulse:* 4.5% (calibration) to 13.3% (validation) for range events.

**Proper scoring rule.** *Technical:* a score whose expectation is optimised by the true distribution. *Plain:* a score you can't game by shading your probabilities. *Where:* forecast evaluation. *MarketPulse:* Brier and log loss.

**PSI (population stability index).** *Technical:* $\sum (c_j - r_j)\ln(c_j/r_j)$ over bins (Eq. 29). *Plain:* how much a feature's distribution has moved. *Where:* credit risk, model monitoring. *MarketPulse:* feature drift ranking.

**Quantile / q90.** *Technical:* the value below which a fraction $\tau$ of the distribution lies. *Plain:* q90 is "only 10% of days are worse than this". *Where:* risk. *MarketPulse:* upper-bound forecasts; Q0.

**Range (intraday).** *Technical:* $\ln(H/L)$. *Plain:* how far apart the day's high and low were. *Where:* volatility. *MarketPulse:* tasks T1 and T3 (Eq. 1).

**Reason code.** *Technical:* a categorical code recording why a row was excluded or invalid. *Plain:* a written excuse for every missing row. *Where:* data engineering. *MarketPulse:* e.g. `ohlc_inconsistent`, `insufficient_history`.

**Regime.** *Technical:* a state of the market environment, here an ex-ante volatility tercile. *Plain:* calm, normal or stormy. *Where:* finance. *MarketPulse:* the D-027 proxy (Eq. 33); test = high or mid only.

**Regularisation.** *Technical:* constraints or penalties that reduce model complexity. *Plain:* keeping the model from memorising. *Where:* all ML. *MarketPulse:* L2 penalties, leaf limits, early stopping.

**Relative improvement.** *Technical:* $\bar d / \bar L_{\text{ref}}$ (Eq. 18). *Plain:* the share of the reference's error removed. *Where:* model comparison. *MarketPulse:* every headline number.

**Reproducibility / replication.** *Technical:* identical results from the same data and code / consistent conclusions from new data. *Plain:* re-run it / redo it. *Where:* science. *MarketPulse:* strong reproducibility; not yet replicated.

**Ridge regression.** *Technical:* least squares with an L2 penalty (Eq. 13). *Plain:* linear regression that keeps weights small. *Where:* correlated features. *MarketPulse:* M1 continuous.

**RMSE.** *Technical:* root mean squared error. *Plain:* the average miss, with big misses counted more. *Where:* regression. *MarketPulse:* the secondary size metric.

**ROC-AUC.** *Technical:* the probability that a random positive outranks a random negative. *Plain:* ranking skill, from 0.5 (random) to 1 (perfect). *Where:* classification. *MarketPulse:* 0.767 and 0.708 for M2 events.

**Rolling-origin cross-validation.** *Technical:* repeated train-on-past, test-on-next-period folds. *Plain:* practising forecasting the way you'll actually do it. *Where:* time-series model selection. *MarketPulse:* folds Y2015–Y2018 plus VAL.

**Sigmoid.** *Technical:* $\sigma(z) = 1/(1+e^{-z})$. *Plain:* squashes any number into (0, 1). *Where:* logistic models, neural networks. *MarketPulse:* E1, M1, Platt, LightGBM binary.

**Standardisation.** *Technical:* $(x-\mu)/\sigma$ using training statistics. *Plain:* putting features on a common scale. *Where:* linear models, neural networks. *MarketPulse:* E1, M1; not needed for trees.

**Supervised learning.** *Technical:* learning a mapping from labelled examples. *Plain:* learning with an answer key. *Where:* most applied ML. *MarketPulse:* all four tasks.

**Survivorship bias.** *Technical:* bias from studying only units that survived to the sampling date. *Plain:* only looking at the winners. *Where:* finance, medicine. *MarketPulse:* reduced in universe v2, not removed.

**TOST.** *Technical:* two one-sided tests for equivalence within ±margin (Eq. 27). *Plain:* proving a difference is small. *Where:* pharmacology, now ML. *MarketPulse:* Phase 6 P2–P4 "equivalent within δ".

**Training / validation / test set.** *Technical:* data for fitting / for selection / for the final unbiased estimate. *Plain:* practice / mock exam / final exam. *Where:* all ML. *MarketPulse:* plus a calibration set; the test was opened once.

**Universe.** *Technical:* the set of securities eligible at each date. *Plain:* which stocks are in the study. *Where:* finance research. *MarketPulse:* `mp-universe-liquid200-v2`, 413 issues.

**Variance / standard deviation.** *Technical:* the expected squared deviation / its square root. *Plain:* how spread out values are. *Where:* all statistics. *MarketPulse:* features, standardisation, HAC.

**Wasserstein-1 distance.** *Technical:* the integral of the absolute difference between quantile functions. *Plain:* how far values have moved, on average. *Where:* drift detection, optimal transport. *MarketPulse:* the companion to PSI in feature drift.

---

## Chapter 27: Learning resources

> **About these links.** These are long-standing, widely used addresses for well-known courses, books and documentation. They were **not** opened while this guide was written, so if one has moved, search for the title. Books without a link are standard texts, available in libraries and from their publishers.

### 27.1 Mathematics (supports Chapter 5)

| Resource | What it teaches | Supports |
|---|---|---|
| MIT OpenCourseWare 18.06 *Linear Algebra* (Gilbert Strang), https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/ | Vectors, matrices, least squares, eigenvalues: the classic first course | §5.B, ridge (Eq. 13), C4 OLS |
| 3Blue1Brown, *Essence of Linear Algebra* and *Essence of Calculus*, https://www.3blue1brown.com/topics/linear-algebra and https://www.3blue1brown.com/topics/calculus | Geometric intuition through short animated videos | §5.B, §5.C |
| MIT OpenCourseWare 18.01SC *Single Variable Calculus*, https://ocw.mit.edu/courses/18-01sc-single-variable-calculus-fall-2010/ | Derivatives, the chain rule, optimisation | §5.C, Ch. 6 |
| MIT OpenCourseWare 18.05 *Introduction to Probability and Statistics*, https://ocw.mit.edu/courses/18-05-introduction-to-probability-and-statistics-spring-2014/ | Probability, Bayes, likelihood, hypothesis tests, confidence intervals, the bootstrap | §5.D, §5.E, Ch. 16 |
| Khan Academy, *Statistics and probability*, https://www.khanacademy.org/math/statistics-probability | A gentle, self-paced start for complete beginners | §5.D, §5.E |

### 27.2 Machine learning (supports Chapters 2–4, 6–8)

| Resource | What it teaches | Supports |
|---|---|---|
| James, Witten, Hastie, Tibshirani and Taylor, *An Introduction to Statistical Learning* (free PDF), https://www.statlearning.com/ | Regression, classification, ridge, trees, boosting, cross-validation, with little maths required | Ch. 3, 6, 8 |
| Hastie, Tibshirani and Friedman, *The Elements of Statistical Learning* (free PDF), https://hastie.su.domains/ElemStatLearn/ | The same topics with full mathematics, including gradient boosting (Ch. 10) | §8.10, §16.8–16.9 |
| Stanford CS229 *Machine Learning*, https://cs229.stanford.edu/ | University-level ML: GLMs, logistic regression, learning theory | Ch. 6, §8.8 |
| DeepLearning.AI and Stanford, *Machine Learning Specialization* (Andrew Ng), https://www.deeplearning.ai/courses/machine-learning-specialization/ | A beginner-friendly course on supervised learning, trees and neural networks | Ch. 2, 6, 7 |
| Stanford CS231n, https://cs231n.stanford.edu/ | Neural networks and backpropagation in depth | Ch. 7 |
| Goodfellow, Bengio and Courville, *Deep Learning*, https://www.deeplearningbook.org/ | The standard deep-learning textbook | Ch. 7 (background only) |
| LightGBM documentation, https://lightgbm.readthedocs.io/ | Parameters, objectives (`l1`, `quantile`, `binary`), determinism settings | §8.10 |

### 27.3 Forecasting, evaluation and finance (supports Chapters 13–19)

| Resource | What it teaches | Supports |
|---|---|---|
| Hyndman and Athanasopoulos, *Forecasting: Principles and Practice* (3rd ed., free online), https://otexts.com/fpp3/ | Forecasting basics: benchmarks, exponential smoothing, time-series cross-validation, forecast accuracy | §6.9, §8.2–8.5, Ch. 18 |
| Diebold and Mariano (1995), "Comparing Predictive Accuracy", *Journal of Business & Economic Statistics* 13(3) | The DM test | §16.14 |
| Gneiting and Raftery (2007), "Strictly Proper Scoring Rules, Prediction, and Estimation", *JASA* 102(477) | Why Brier, log loss and pinball are "proper" or "consistent" | §16.10–16.12, §18.13 |
| López de Prado (2018), *Advances in Financial Machine Learning* (Wiley) | Leakage, embargo and purging, backtest overfitting in finance | §4.10, §6.9 |
| Corsi (2009), "A Simple Approximate Long-Memory Model of Realized Volatility", *Journal of Financial Econometrics* 7(2) | The HAR model | §8.6, §14.1 |

### 27.4 Calibration and conformal prediction (supports Phase 7 material)

| Resource | What it teaches | Supports |
|---|---|---|
| scikit-learn user guide, "Probability calibration", https://scikit-learn.org/stable/modules/calibration.html | Reliability diagrams, Platt (sigmoid) and isotonic calibration, with examples | §8.13, §16.15 |
| Angelopoulos and Bates, "A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification", https://arxiv.org/abs/2107.07511 | Split conformal from scratch, with code | §8.13, §16.21 |
| Gibbs and Candès (2021), "Adaptive Conformal Inference Under Distribution Shift", https://arxiv.org/abs/2106.00170 | ACI, the method MarketPulse uses | §16.21 |

### 27.5 Research practice (supports Chapters 1, 9–11, 23–25)

| Resource | What it teaches | Supports |
|---|---|---|
| Keshav (2007), "How to Read a Paper", *ACM SIGCOMM Computer Communication Review* 37(3) | The three-pass reading method | Ch. 10 |
| Dong, Fan and Peng (2024), "FNSPID: A Comprehensive Financial News Dataset in Time Series", https://arxiv.org/abs/2402.06698; repository https://github.com/Zdong104/FNSPID_Financial_News_Dataset | The dataset paper (both links are cited in PRD §21) | §14.4, §17.1 |
| *Pro Git* (free), https://git-scm.com/book | Commits, hashes, branches: the mechanics behind MarketPulse's audit trail | §1.6, Ch. 23 |
| Python tutorial, https://docs.python.org/3/tutorial/ | The language the project is written in | Ch. 23 |
| Polars user guide, https://docs.pola.rs/ | The dataframe library used throughout `src/marketpulse` | Ch. 23 |

### 27.6 Inside this repository

| Document | Use it for |
|---|---|
| [MARKETPULSE_HANDBOOK.md](MARKETPULSE_HANDBOOK.md) | An operational walkthrough of the whole project |
| [planning/05_RESEARCH_IMPLEMENTATION_PLAN.md](planning/05_RESEARCH_IMPLEMENTATION_PLAN.md) | The research design in its original form |
| [PHASE_3_DATA_DICTIONARY.md](PHASE_3_DATA_DICTIONARY.md) | Every feature and label definition |
| [decisions/DECISION_LOG.md](decisions/DECISION_LOG.md) | Why each design choice was made |
| `reports/dashboard/marketpulse_results.html` | Interactive charts of every Phase 5–7 result, offline |

---

## Chapter 28: Knowledge assessment

Try each question before looking at the answers, which follow this chapter. The calculations need only a calculator with `ln` and `exp`.

### Level 1: Basic understanding

1.1 Define *feature*, *label*, *parameter* and *hyperparameter*. Give a MarketPulse example of each.

1.2 What is the difference between a validation set and a test set? Why does MarketPulse also have a *calibration* set?

1.3 What is data leakage? Name two separate defences MarketPulse uses against it.

1.4 Why would accuracy be a poor metric for the MarketPulse event tasks?

1.5 In your own words, what is the difference between the intraday range and the overnight gap? Why does the project keep them separate?

1.6 Classify each of the four tasks as regression or classification, and name its primary loss.

1.7 What does a CONDITIONAL GO gate decision mean?

### Level 2: Mathematical understanding

2.1 A stock's high is 80.40 and its low is 78.00. Compute $R = \ln(H/L)$ and its display percentage.

2.2 The previous close is 120.00 and today's open is 117.60. Compute $G$ and its display value from Eq. 3. Why is the display value not exactly 2.00%?

2.3 Using $n = 20$ (so $k = \lceil 0.9 \cdot 20 \rceil$), find the threshold for these 20 past ranges. Then label tomorrow if tomorrow's range is (a) 0.019, (b) 0.021.
`0.010, 0.012, 0.011, 0.015, 0.009, 0.013, 0.020, 0.014, 0.010, 0.016, 0.012, 0.018, 0.011, 0.025, 0.013, 0.012, 0.017, 0.010, 0.014, 0.019`

2.4 Compute an EWMA with span 3 for $x = (0.02, 0.04, 0.03)$.

2.5 With $\hat q_{90} = 0.020$, compute the pinball loss at $\tau = 0.9$ for $y = 0.015$ and for $y = 0.030$. Explain the difference in size.

2.6 Three forecasts $\hat p = (0.1, 0.3, 0.6)$ have outcomes $y = (0, 0, 1)$. Compute the Brier score.

2.7 Apply Holm's procedure to raw p-values 0.010, 0.030, 0.040 and 0.200 at $\alpha = 0.05$. Which hypotheses are rejected?

2.8 E0 smoothed: a stock has $k = 15$ events among $n = 100$ prior labels. Compute $\hat p$ from Eq. 10.

2.9 Using the argument of §16.3, what event rate would you expect with $n = 100$ and $k = \lceil 0.9 \cdot 100\rceil$?

2.10 A reference has mean loss 0.0100, and the mean daily differential is $\bar d = 0.0003$. (a) What is the relative improvement? (b) What is the TOST margin for δ = 2%? (c) If the 90% CI of $\bar d$ is [0.0001, 0.0005], is equivalence established?

### Level 3: Model understanding

3.1 Why does ridge regression need standardised features while LightGBM does not?

3.2 Why is a trailing median (C2) a better gap baseline than a trailing mean (C1)?

3.3 Explain what each LightGBM hyperparameter searched in Phase 5 controls: `num_leaves`, `min_data_in_leaf`, `feature_fraction`, `lambda_l2`, `learning_rate`.

3.4 Compare Platt scaling with isotonic regression: flexibility, data needs and failure modes.

3.5 Why did the static split-conformal bounds under-cover in 2022–2023, and how does ACI respond to that?

3.6 Why does C4 use the median retransform $e^{\hat z} - \varepsilon$ rather than the smearing retransform?

3.7 What is the difference between LightGBM's `l1` objective and its `quantile` objective with α = 0.9? Which forecast does each produce?

### Level 4: Research understanding

4.1 Phase 6's P1 is both "worse" and "equivalent within δ". Explain how both can be true, and which verdict the protocol reports.

4.2 Why was C3, not C4, the primary range reference? Would switching to C4 after seeing the test results be acceptable?

4.3 Why could Phase 5 never claim equivalence, while Phase 6 could?

4.4 State precisely what the study can and cannot conclude about the value of news.

4.5 Q0's overall q90 coverage was 0.894 for range, close to 0.90. Why is it nonetheless a poor bound?

4.6 Give two possible confounders for the Phase 5 range-event result (ML −1.79% vs E1).

4.7 Why are losses averaged across stocks within each date before the DM test?

4.8 Which limitation most restricts the news conclusion, and why?

### Level 5: Independent research

5.1 Outline a pre-registration for testing verified-time after-hours news on the gap target.

5.2 From the results in Chapter 19, identify a research gap the study leaves open, and explain why it is a gap and not just "something not done".

5.3 Design an ablation that would tell whether M2's advantage comes from the learner or from the larger feature set.

5.4 Formulate a hypothesis for regime-aware calibration: give the null, the alternative, the metric, the test and the multiplicity handling.

5.5 Your extension's result only becomes favourable after you change a hyperparameter **after** unlocking the test set. What do you do?

---

## Answers to the knowledge assessment

### Level 1

**1.1**

- A **feature** is an input variable, e.g. `ewma_5`.
- A **label** is the answer to be predicted, e.g. `y_range_log`, the next session's $\ln(H/L)$.
- A **parameter** is learned from training data, e.g. E1's logistic coefficients, or a LightGBM leaf value.
- A **hyperparameter** is set before training and chosen on held-out data, e.g. `num_leaves = 53`, or the ridge λ.

**1.2** The validation set is used repeatedly to *choose* (models, hyperparameters, references). Its score is therefore optimistic for the chosen model. The test set is used *once* to estimate real performance. MarketPulse adds a **calibration** set so that post-hoc calibrators and conformal offsets are fitted on data the base model never trained on. That is not train (in-sample), not validation (already used for selection), and not test (which would leak).

**1.3** Leakage is the use of information unavailable at prediction time. Defences (any two):

- `available_at_utc ≤ cutoff_utc(t)` on every input;
- truncation and poisoning tests, including on real data (24/24 identical);
- the date-only lag rule;
- the label firewall;
- fit-isolation assertions;
- a schema test against `y_*` columns in design matrices.

**1.4** Events occur about 10% of the time. Always predicting "no event" scores about 90% accuracy while being useless. Accuracy also throws away the probability, which is the actual product. Brier, log loss and PR-AUC evaluate probabilities and rare-class ranking instead.

**1.5** The range is how far the price travelled *during* the session (high vs low). The gap is the jump *between* yesterday's close and today's open, while the market was shut. They are driven partly by different information (overnight news vs intraday trading). They have different statistical behaviour: gaps are mostly near zero with a heavy tail. And they matter differently to users: you can't trade during a gap. Combining them would hide all of this. The project rule is that they stay separate everywhere.

**1.6**

| Task | Type | Primary loss |
|---|---|---|
| RANGE_CONT | Regression | MAE |
| GAP_CONT | Regression | MAE |
| RANGE_EVENT | Probabilistic binary classification | Brier |
| GAP_EVENT | Probabilistic binary classification | Brier |

**1.7** The phase's question was answered validly and the next phase may proceed, but the result depends on stated conditions that remain unresolved. For example, upstream inputs are themselves conditional (survivorship, unverified bar finalisation, date-only news).

### Level 2

**2.1** $R = \ln(80.40/78.00) = \ln(1.030769) = 0.03031$. Display: $100(e^{0.03031} - 1) = 100(1.030769 - 1) = 3.08\%$.

**2.2** $G = \lvert\ln(117.60/120.00)\rvert = \lvert\ln 0.98\rvert = 0.02020$. Display: $100(e^{0.02020} - 1) = 2.04\%$.

The actual drop was exactly 2.00% (120 → 117.60). Eq. 3 converts a log size back as if it were an *up*-move. For a down-gap, the percentage drop is $100(1 - e^{-G}) = 2.00\%$. Log values are symmetric; plain percentages are not (§5.A).

**2.3** $k = \lceil 18 \rceil = 18$. Sorted, the values are

0.009, 0.010, 0.010, 0.010, 0.011, 0.011, 0.012, 0.012, 0.012, 0.013, 0.013, 0.014, 0.014, 0.015, 0.016, 0.017, 0.018, **0.019**, 0.020, 0.025.

The 18th smallest is **0.019**.

- (a) $0.019 > 0.019$ is false, so the label is **0**: a tie is not an event.
- (b) $0.021 > 0.019$, so the label is **1**.

**2.4** $\alpha = 2/(3+1) = 0.5$.

- $s_0 = 0.02$;
- $s_1 = 0.5(0.02) + 0.5(0.04) = 0.03$;
- $s_2 = 0.5(0.03) + 0.5(0.03) = 0.03$.

The forecast is 0.03.

**2.5**

- $y = 0.015$: $u = -0.005$ (over-forecast), loss $= 0.1 \times 0.005 = 0.0005$.
- $y = 0.030$: $u = +0.010$ (under-forecast), loss $= 0.9 \times 0.010 = 0.009$.

The under-forecast is penalised 9× per unit, and here it is also twice as far from the forecast, so its loss is 18× larger. This asymmetry is what pushes a q90 forecast up to the 90th percentile.

**2.6** $\big((0.1-0)^2 + (0.3-0)^2 + (0.6-1)^2\big)/3 = (0.01 + 0.09 + 0.16)/3 = 0.0867$.

**2.7**

| Sorted raw p | Multiplier | Product | Running max (Holm p) | Reject at 0.05? |
|---:|---:|---:|---:|:---:|
| 0.010 | 4 | 0.040 | 0.040 | yes |
| 0.030 | 3 | 0.090 | 0.090 | no |
| 0.040 | 2 | 0.080 | 0.090 | no |
| 0.200 | 1 | 0.200 | 0.200 | no |

Only the first hypothesis is rejected. Note how the running max lifts the third value from 0.08 to 0.09.

**2.8** $\hat p = (15 + 1)/(100 + 10) = 16/110 = 0.145$. That is slightly below the raw frequency of 0.15, pulled towards 0.10.

**2.9** $k = 90$, and the expected rate is $(n + 1 - k)/(n + 1) = 11/101 = 0.109$. For comparison, $n = 252$ gives $26/253 = 0.103$.

**2.10**

- (a) $0.0003/0.0100 = 3\%$.
- (b) $m = 0.02 \times 0.0100 = 0.0002$.
- (c) No. The 90% CI [0.0001, 0.0005] extends beyond +0.0002, so the difference could be larger than the margin. If the DM test (after Holm) is significant, the verdict would instead be "improvement", since the CI excludes 0.

### Level 3

**3.1** Ridge penalises $\sum\beta_j^2$. If features have different scales, the penalty hits them unequally: a feature measured in large units needs only a tiny coefficient and is barely penalised. Standardising puts all features on equal footing. Trees split on thresholds ("is $x > c$?"), and a monotone rescaling of $x$ just moves $c$, giving identical splits. So scaling changes nothing.

**3.2** Gaps are mostly near zero with occasional huge values. A mean is dragged up by the rare large gaps and then over-forecasts typical days. A median ignores them, and it is exactly the forecast that minimises absolute error, the primary loss.

**3.3**

| Hyperparameter | Controls |
|---|---|
| `num_leaves` | The maximum complexity of each tree. More leaves capture finer interactions, with more overfitting risk. |
| `min_data_in_leaf` | The minimum rows per leaf. Larger values give smoother, more conservative trees. |
| `feature_fraction` | The share of features each tree may use. It decorrelates trees and regularises. |
| `lambda_l2` | An L2 penalty on leaf values. It shrinks leaf predictions and makes splits harder to justify. |
| `learning_rate` | How much each tree contributes. Smaller needs more rounds but usually generalises better. |

**3.4** Platt fits two parameters (a shift and a stretch of the log-odds). It is data-efficient and smooth, but it can only fix miscalibration of a sigmoid shape. Isotonic fits any monotone step function. It is more flexible, but needs more data, can overfit with few events, and produces flat steps. Both fail if the calibration period differs from the future: e.g. the calm 2020–21 slice versus the volatile 2022–23 test.

**3.5** The offset was fitted on the calm calibration period, where the raw q90 bound had covered *more* than 90%. So conformal lowered the bound (negative offsets −0.00328 and −0.00063). In the stormier test period the lowered bound was exceeded more often, giving coverage 0.888 and 0.878. ACI watches its own misses. After each origin's outcomes are known, it lowers $\alpha_t$ when it missed too often, which raises the quantile level and widens the bound, and the reverse after quiet periods. So it tracks the regime (0.902 and 0.904 coverage).

**3.6** The primary loss is MAE, which is minimised by the median. Medians survive increasing transformations, so $e^{\hat z} - \varepsilon$ estimates the median of $y$ when $\hat z$ estimates the median of $z$. Smearing targets the *mean*, which is the wrong target for MAE. And with heavy-tailed residuals the smearing factor explodes: 2.83 on gaps.

**3.7** `l1` minimises absolute error and produces a **median** (q50) forecast. `quantile` with α = 0.9 minimises pinball loss at 0.9 and produces a **90th-percentile** (q90) forecast. In gradient terms, `l1` uses ±1 pseudo-residuals; `quantile` uses +0.9 for under-predictions and −0.1 for over-predictions.

### Level 4

**4.1** The difference test asks "is the mean difference zero?". With 500 days and highly correlated A and C errors, even a −0.26% difference is detectable: Holm p = 3.9e-5, so the verdict is "worse". The equivalence test asks "is the difference within ±2%?". The 90% CI [−0.0000160, −0.0000080] lies well inside the ±0.0000928 margin, so it is "equivalent". A difference can be both real and negligible. The pre-registered verdict rule checks the difference test first, so the reported verdict is **worse**, with "also within ±2%" stated alongside.

**4.2** The pre-registered rule selects the baseline with the **lowest validation loss**. C3 had 0.00892 and C4 0.00897, so C3 won. Switching to C4 after seeing that C4 was best on test would be **test-informed selection**: it uses the test set to choose the comparison. That is not acceptable within this experiment. The project instead reports both comparisons, and lists "C4 as reference" as a new `phase5_v2` experiment requiring fresh data.

**4.3** D-046 allows an equivalence claim only if the validation CI half-width is at most 2%. In Phase 5 the half-widths were 2.7–12.4%: comparing two very different models (ML vs EWMA or logistic) gives noisy differences, so equivalence was unattainable. In Phase 6, A and C are nearly the same model, so their differences are small and stable (0.07–0.33%), and equivalence became attainable.

**4.4**

**Can conclude:** for FNSPID date-only headline-activity features (counts, publishers, recency), usable from the next session's cutoff, adding them to a strong market-only model gives no meaningful improvement:

- gap size and both event tasks are equivalent within ±2%;
- range size is 0.26% worse.

This holds for large, liquid US firms in 2022–2023.

**Cannot conclude:** anything about timely or verified-time news, sentiment or content, news-specific model tuning, other periods or universes, or causation.

**4.5** It averages two errors that cancel: 0.840 in volatile 2022 (under-covering) and 0.949 in calmer 2023 (over-covering). A good bound should be right in *each* period, because users rely on it day by day. ACI's 0.900 and 0.904 by year are far steadier. The lesson: check coverage in slices, not just overall.

**4.6** Any two of:

- **prevalence shift:** range-event prevalence fell from 16.0% (2022) to 5.1% (2023), and the shortfall is concentrated in 2023;
- **selection noise:** M2 beat M1 by only about 0.4% in mean fold loss, and the VAL fold favoured M1;
- **the limited search budget:** 12 configurations;
- **miscalibration of raw M2 probabilities:** the intercept −0.391 shows over-prediction, and Brier penalises it. Platt fixes much of it.

**4.7** On any date, stocks' errors are strongly correlated: a market-wide shock raises them all. Treating about 200 stocks per day as independent would overstate the effective sample size and give p-values far too small. Averaging within a date turns the data into one value per day. The remaining day-to-day dependence is handled by the HAC variance.

**4.8** The **date-only lag** (FINAL_REPORT §8.2). The freshest news, published after the close or overnight, is exactly what should matter for next-morning gaps, and it is excluded by design. So the null speaks only to stale news activity. Survivorship and the single test window also matter, but they apply to all results equally.

### Level 5

**5.1** A good outline:

- **Data:** a licensed feed with first-seen timestamps, covering 2024 onward. Latency is measured against the 20:00 ET cutoff.
- **Features:** Class A news in $(\text{cutoff}(t-1), \text{cutoff}(t)]$: counts, plus an after-hours share.
- **Design:** A frozen, C = A + news, same learner. Target GAP_CONT and GAP_EVENT, with range as a contrast (H3).
- **Inference:** DM-HAC + HLN, bootstrap, Holm over the 4 tasks, TOST at δ = 2% where D-046 allows.
- **Process:** pre-register and commit before access; one logged unlock.
- **Limitations, stated in advance:** licence terms, the feed's coverage, and latency.

**5.2** Example: *the value of news in calm regimes*. The test window had no low-volatility session (Chapter 19). Calm markets may be where idiosyncratic, firm-specific news stands out most against a quiet background. This is a gap because the existing evidence *cannot* answer it: the regime simply never occurred in the test data. It is not merely "untried".

**5.3** Fit M2 on **F1** with the same search budget, folds and seeds as M2 on F2, and add M1 on F2 (already available). That gives a 2×2 design: {M1, M2} × {F1, F2}. Compare the four on common rows. The learner effect is M2 vs M1 holding the features fixed; the feature effect is F2 vs F1 holding the learner fixed. Pre-register it, and evaluate on fresh data.

**5.4** Example:

- **$H_0$:** adding a regime term to Platt scaling does not change the expected Brier score of the range-event probabilities.
- **$H_1$:** the regime-aware calibrator has a lower expected Brier score.
- **Metric:** Brier (primary); ECE, slope and intercept per regime (secondary).
- **Test:** the per-date Brier differential (static − regime-aware), DM-HAC + HLN, stationary bootstrap CI.
- **Multiplicity:** if both event tasks are tested, apply Holm over the 2 (or over the whole pre-declared family).
- **Pre-register** the regime cut-points (frozen on train), the calibration slice (it must contain all regimes), and the margin, if equivalence is to be assessed.

**5.5** Do **not** report the post-unlock version as the result of the pre-registered experiment. Report the original result as it came out. If the change has merit, define a **new** labelled experiment (e.g. `extension_v2`) with its own pre-registration, and evaluate it on data that has not been looked at. If the change was a *bug fix* that doesn't involve choosing anything based on test results, document it openly as a labelled correction, as MarketPulse did with D-057, and keep the original output alongside it.

---

## References

**Project documents** (all in this repository):

- MarketPulse PRD v2.0 (`PRD.md`), with formulas restated in `docs/planning/01_PRD_AUDIT.md` §10.
- `docs/FINAL_REPORT.md`; `docs/PHASE_4_GATE_DECISION.md`; `docs/PHASE_4_V2_GATE_NOTE.md`; `docs/PHASE_5_GATE_DECISION.md`; `docs/PHASE_6_GATE_DECISION.md`; `docs/PHASE_7_GATE_DECISION.md`.
- `docs/PHASE_5_SPECIFICATION.md`; `docs/PHASE_6_SPECIFICATION.md`; `docs/PHASE_7_SPECIFICATION.md`; `docs/PHASE_3_DATA_DICTIONARY.md`; `docs/PHASE_3_LEAKAGE_AUDIT.md`.
- `docs/planning/04_DATA_FEASIBILITY_PLAN.md`; `docs/planning/05_RESEARCH_IMPLEMENTATION_PLAN.md`; `docs/decisions/DECISION_LOG.md`.
- `reports/FNSPID_AUDIT_REPORT.md`; `reports/NEWS_TIMESTAMP_AUDIT.md`; `reports/phase*/` (result files and manifests).
- `configs/baselines/baselines_v1.yaml`; `configs/ml/phase5_v1.yaml`; `src/marketpulse/evaluation/*.py`; `src/marketpulse/ml/gbm.py`.

**External literature** (cited for established methods):

- Araci, D. (2019). FinBERT: Financial sentiment analysis with pre-trained language models. arXiv:1908.10063.
- Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. *Journal of Econometrics*, 31(3), 307–327.
- Breiman, L. (2001). Random forests. *Machine Learning*, 45, 5–32.
- Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review*, 78(1), 1–3.
- Chen, T., and Guestrin, C. (2016). XGBoost: A scalable tree boosting system. *Proceedings of KDD 2016*.
- Corsi, F. (2009). A simple approximate long-memory model of realized volatility. *Journal of Financial Econometrics*, 7(2), 174–196.
- Diebold, F. X., and Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*, 13(3), 253–263.
- Dong, Z., Fan, X., and Peng, Z. (2024). FNSPID: A comprehensive financial news dataset in time series. arXiv:2402.06698.
- Duan, N. (1983). Smearing estimate: A nonparametric retransformation method. *Journal of the American Statistical Association*, 78(383), 605–610.
- Engle, R. F. (1982). Autoregressive conditional heteroscedasticity with estimates of the variance of United Kingdom inflation. *Econometrica*, 50(4), 987–1007.
- Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *Annals of Statistics*, 29(5), 1189–1232.
- Gibbs, I., and Candès, E. (2021). Adaptive conformal inference under distribution shift. *Advances in Neural Information Processing Systems 34*. arXiv:2106.00170.
- Glosten, L. R., Jagannathan, R., and Runkle, D. E. (1993). On the relation between the expected value and the volatility of the nominal excess return on stocks. *Journal of Finance*, 48(5), 1779–1801.
- Gneiting, T., and Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the American Statistical Association*, 102(477), 359–378.
- Harvey, D., Leybourne, S., and Newbold, P. (1997). Testing the equality of prediction mean squared errors. *International Journal of Forecasting*, 13(2), 281–291.
- Hochreiter, S., and Schmidhuber, J. (1997). Long short-term memory. *Neural Computation*, 9(8), 1735–1780.
- Hoerl, A. E., and Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. *Technometrics*, 12(1), 55–67.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70.
- Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., and Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. *Advances in Neural Information Processing Systems 30*.
- Keshav, S. (2007). How to read a paper. *ACM SIGCOMM Computer Communication Review*, 37(3), 83–84.
- Murphy, A. H. (1973). A new vector partition of the probability score. *Journal of Applied Meteorology*, 12(4), 595–600.
- Newey, W. K., and West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708.
- Newey, W. K., and West, K. D. (1994). Automatic lag selection in covariance matrix estimation. *Review of Economic Studies*, 61(4), 631–653.
- Niculescu-Mizil, A., and Caruana, R. (2005). Predicting good probabilities with supervised learning. *Proceedings of ICML 2005*.
- Page, E. S. (1954). Continuous inspection schemes. *Biometrika*, 41(1/2), 100–115.
- Parkinson, M. (1980). The extreme value method for estimating the variance of the rate of return. *Journal of Business*, 53(1), 61–65.
- Platt, J. (1999). Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods. In *Advances in Large Margin Classifiers*, MIT Press.
- Politis, D. N., and Romano, J. P. (1994). The stationary bootstrap. *Journal of the American Statistical Association*, 89(428), 1303–1313.
- Rumelhart, D. E., Hinton, G. E., and Williams, R. J. (1986). Learning representations by back-propagating errors. *Nature*, 323, 533–536.
- Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15(6), 657–680.
- Takham et al. (2026). When low response does not mean no effect: A methodological audit of response-derived weak supervision for financial news. *Machine Learning and Knowledge Extraction*, 8(12), 425. DOI 10.3390/make8120425. (Cited in PRD §21; verified to exist by the PRD audit, §0.)
- Tetlock, P. C. (2007). Giving content to investor sentiment: The role of media in the stock market. *Journal of Finance*, 62(3), 1139–1168.
- Vovk, V., Gammerman, A., and Shafer, G. (2005). *Algorithmic Learning in a Random World*. Springer.
- Zadrozny, B., and Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. *Proceedings of KDD 2002*.

---

*Prepared from the repository state on branch `finish-research` (2026-12-25). Every MarketPulse number in this guide cites a committed file. Illustrative numbers are labelled [ILLUSTRATIVE]. Where the guide interprets or criticises, it says so with [GUIDE INTERPRETATION].*
