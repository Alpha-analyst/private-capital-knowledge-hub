# Private Capital Knowledge Hub

> This project is **Episode 10: The library labyrinth** of [Alpha Analyst](https://alpha-analyst.github.io/#ep-private-capital-knowledge-hub), my portfolio told as a manga.

An AI-ready intellectual capital library for a private capital consulting team: 33 public private-markets reports, tagged on a six-field taxonomy, with one-page briefs for the 12 anchor reports, a question-answering assistant that cites the report and section for every answer (and says "I don't know" when the library can't answer), a coverage-gap view, and a tool that suggests tags and a file name for a new document.

**Live app:** [alpha-analyst.github.io/private-capital-knowledge-hub](https://alpha-analyst.github.io/private-capital-knowledge-hub/) · **Index:** [`index/library_index.xlsx`](index/library_index.xlsx) · **Briefs:** [`briefs/`](briefs) · **Taxonomy guide:** [`taxonomy/taxonomy.md`](taxonomy/taxonomy.md)

![Ask the library](docs/screenshots/ask.png)

## Three results

1. **Curation first.** 33 reports from Bain, McKinsey, BCG, Oliver Wyman, PwC, KPMG, EY, Lazard, PitchBook, Hamilton Lane and others, indexed with a status (`brief` or `queue`), a date, a source link and validated tags. 12 anchor reports have a one-page brief with 60 data points, each pinned to the section or exhibit it came from. Queued reports carry no takeaway until someone has read them.
2. **Cited answers, with a refusal rule.** On 15 held-out questions written after tuning and never used to tune, the assistant got 87% fully right (answer and citation), cited the right report 92% of the time and said "I don't know" for all 3 questions the library can't answer. It never refused a question it could answer.
3. **The gaps are visible.** The coverage view shows 22 empty asset-class × lifecycle cells. The library is deep on buyouts and thin on secondaries, private credit value creation and GP strategy outside multi-asset. The capture queue ranks the next reports to brief by how many gaps each fills.

## How a consultant uses it

- **"What was DPI last year?"** Ask the library. The answer is a sentence from a brief, with the report, the section, and a link to the source. Related figures from other publishers appear underneath, so you see when two sources disagree on scope.
- **"Do we have anything on Indian growth equity?"** Filter the library by region and asset class. Every report shows its tags and its file name.
- **"I've just got a new deck. How do I file it?"** Paste the title and summary into *Tag a new document*. It suggests tags and a file name; a person confirms them.
- **"What should we read next?"** Open *Coverage & gaps*.

## Taxonomy

Six fields. The playbook's original six (sector, deal stage, theme, region, year, content type) were changed for two reasons, both in [`taxonomy/taxonomy.md`](taxonomy/taxonomy.md):

| Field | Values | Why |
|---|---|---|
| Asset class (one) | Buyout, Growth & VC, Private credit, Infrastructure, Real estate, Secondaries, Multi-asset | The first thing a private capital consultant filters on; missing from the original list |
| Lifecycle (one or more) | Fundraising, Deals & deployment, Value creation, Exits & liquidity, Returns & performance, GP strategy | Replaces "deal stage", which fits deal documents but not industry reports |
| Region (one) | Global, North America, Europe, UK, India, Asia-Pacific | Narrowest region that covers the whole report |
| Sector (one or more) | Cross-sector, Technology, Healthcare, Energy & infrastructure, Consumer & retail, Industrials, Financial services | Only when the report singles a sector out |
| Content type (one) | Annual report, Data update, Outlook, Insight article, Legal & regulatory | How much weight a figure deserves |
| Themes (optional) | AI, Liquidity & DPI, Private wealth, GP consolidation, Continuation vehicles, Rates & macro | Cross-cutting topics |

Every value has a definition, two examples and a keyword list. The keyword list drives the tag suggestions, so improving the guide improves the tool.

**File names:** `{yyyy}-{mm}_{PUBLISHER}_{ASSET}_{REGION}_{slug}`, for example `2026-02_BAIN_BO_GLB_global-private-equity-report-2026`. A test checks every name in the index.

## How the assistant works

1. Each brief is split into passages: the takeaway, each data point and each analyst note.
2. BM25 ranks the passages against the question (with light stemming, `fell` = `fall`, and a few synonyms such as `PE` → private equity).
3. **The "I don't know" rule.** The assistant refuses when the question names something the library has never seen (a firm, a country, a year), when most of the question's words aren't in the library, or when the best passage covers under half of the question.
4. The answer is the best passage, word for word, with its report and section. Nothing is generated, so nothing can be made up.
5. Optional: `--llm` sends the top passages to Claude with an instruction to answer only from them and cite each figure (needs `ANTHROPIC_API_KEY` and `HUB_CLAUDE_MODEL`).
6. Optional: put your own downloaded PDFs in `library/` and add `--pdfs library/`; answers then cite the page.

The web app runs the same rules in JavaScript (`web/search.js`), and a test checks that it gives the same answer as Python for all 51 test questions and the same tags for all 33 titles.

## Evaluation

| Set | Questions | Answer right | Citation right | Correct "I don't know" | Overall |
|---|---|---|---|---|---|
| Held-out (never used to tune) | 15 | 83% | 92% | 3 of 3 | **87%** |
| Tuning | 32 | 100% | 100% | 7 of 7 | 100% |

The tuning set was used while building the rules, so its score is optimistic; the held-out score is the honest one. The two held-out misses: "How many buyout deals were done globally?" retrieved the India report (the word "deals" dominates), and "How many funds raised money in the US?" picked the megafund line instead of the 350-fund line. Full tables: [`eval/holdout/summary.md`](eval/holdout/summary.md), [`eval/tuning/summary.md`](eval/tuning/summary.md).

Tag suggestions agree with the hand tags on region for 91% of reports, asset class 79% and content type 64%, from the title and takeaway alone.

## How to run

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m hub validate          # tags, names, statuses
PYTHONPATH=src python -m hub build             # briefs, Excel index, evaluation, web data
PYTHONPATH=src python -m hub ask "What was private credit fundraising in 2025?"
PYTHONPATH=src python -m hub tag "Jefferies Global Secondary Market Review H1 2026"
pytest -q
python -m http.server -d web 8000              # then open http://localhost:8000
```

## Repository

| Path | What it holds |
|---|---|
| `index/library_index.csv` | The index: one row per report (source of truth) |
| `index/library_index.xlsx` | The same index with a coverage sheet and the taxonomy, for people who live in Excel |
| `briefs/briefs.yaml` | Brief content: takeaway, data points with where they came from, so-what notes |
| `briefs/*.md` | Rendered one-page briefs, named by the convention |
| `taxonomy/` | `taxonomy.yaml` (machine) and `taxonomy.md` (guide for a new joiner) |
| `src/hub/` | `library.py`, `search.py`, `tagger.py`, `evaluate.py`, `ingest.py`, `llm.py`, `build.py`, CLI |
| `eval/` | Question sets and results |
| `web/` | Static app: ask, library, briefs, coverage, tagging, evaluation, taxonomy |

## Limitations

- Briefs were written from each report's web page, read on 17 Dec 2026. Consulting reports keep many figures in charts; those are only captured where the page states them in text.
- 21 reports are queued, not read. Some publication months for queued reports are estimates and say so in the index.
- Retrieval is keyword-based. It is fast, transparent and runs in the browser, but it can miss a paraphrase; the held-out misses show where.
- Copyright: no report text or PDF is stored here. Briefs quote short figures with attribution and link to the source.

## Interview notes

- **How I'd tag a new deal deck:** asset class from the deal, lifecycle "Deals & deployment" plus "Value creation" if there's a plan, region of the target, sector tags, content type, then the file name. The tag tool gives a first pass.
- **How I keep knowledge AI-ready:** one fact per passage, each with where it came from; controlled tags; and a test set that includes questions the library should refuse.
- **One gap the coverage view revealed:** secondaries have only one brief, although the asset class is now a main liquidity route. The Jefferies review and the Ropes & Gray update, both already in the queue, are the obvious next reads.

---
Built by Subhadip Pal. Not affiliated with any publisher listed. MIT licence for code; brief text © Subhadip Pal, figures © their publishers.
