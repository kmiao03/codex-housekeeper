# Housekeeper title study · 26 December 2026

**Question.** Which title would help someone find a previous Codex conversation based on its latest substantive task?

**Main finding.** Three blinded Codex reviewers gave DeepSeek Flash the highest mean among the automated methods. It beat the existing sidebar title in 28 chats and tied it in two. The best local average came from selecting phrases with MiniLM. The sample leaves substantial uncertainty about its advantage over Qwen. These are judgments about expected usefulness. No one has timed the owner's ability to find a chat yet.

![Average title ratings and bootstrap intervals for seven automatic or existing options](aggregate/scores.svg)

## Results across 30 chats

Each candidate received three ratings from 1 to 5. Average the ratings within each chat before computing the mean across chats. A threshold count refers to the panel mean for that chat. The last column gives median title length in Unicode code points.

| Method | Mean | 95% interval | ≥4 of 5 | ≤2 of 5 | Median length |
|---|---:|---:|---:|---:|---:|
| DeepSeek Flash | 4.78 | 4.62–4.90 | 28 | 0 | 36.5 |
| MiniLM phrase selection | 3.39 | 3.06–3.72 | 11 | 4 | 42 |
| Qwen3 0.6B Q8 | 2.96 | 2.57–3.33 | 9 | 10 | 23 |
| TF-IDF | 2.52 | 2.23–2.81 | 3 | 11 | 26.5 |
| Existing sidebar title | 2.32 | 1.87–2.79 | 5 | 16 | 29.5 |
| TextRank variant | 2.13 | 1.84–2.44 | 2 | 18 | 23 |
| YAKE | 1.97 | 1.70–2.24 | 0 | 19 | 37.5 |
| Codex editor, reference only | 4.73 | 4.59–4.87 | 30 | 0 | 40.5 |

The editorial reference consists of one title written case by case by the coordinating Codex assistant. It had seen existing titles and contextual information, unlike the automated methods. It is neither a human preference label nor a deployable model benchmark.

### Paired differences

A win means a higher panel average for the same chat. The intervals resample whole chats 10,000 times with replacement, using the same sampled indices for both methods. We use percentile endpoints and seed 314159. The intervals describe sensitivity to case selection within this small sample. They do not account for reviewer dependence, repeated topics, model choice or selection bias.

| Comparison | Wins / ties / losses | Mean difference | Paired 95% interval |
|---|---:|---:|---:|
| DeepSeek vs. existing | 28 / 2 / 0 | +2.46 | +1.97 to +2.93 |
| MiniLM vs. existing | 24 / 2 / 4 | +1.07 | +0.54 to +1.57 |
| Qwen vs. existing | 16 / 8 / 6 | +0.63 | +0.12 to +1.14 |
| DeepSeek vs. MiniLM | 25 / 3 / 2 | +1.39 | +1.01 to +1.76 |
| MiniLM vs. Qwen | 18 / 3 / 9 | +0.43 | −0.04 to +0.89 |
| DeepSeek vs. editor | 8 / 14 / 8 | +0.04 | −0.16 to +0.24 |

### When did existing titles struggle?

The 16 excerpts with one to four retrieved turns gave existing titles 2.88 on average. The 14 with five retrieved turns gave them 1.69. DeepSeek scored 4.81 and 4.74 respectively. This is an exploratory split. Five was the extraction cap, and the study did not label topic changes. The observation motivates testing a rename trigger. It does not justify renaming every five turns.

## How the comparison worked

1. The desktop app listed 53 previous Codex threads after excluding the experiment chat. We shuffled the list using Fisher–Yates with a 32-bit linear congruential generator (seed 20261226, multiplier 1664525, increment 1013904223). From the first 42 inspected, we retained 30. Four had no usable retrieved turns, two had near-empty user text, and six had sensitive personal, health, immigration or application material. This is a privacy-screened sample from one account. It contains 8 unarchived and 22 archived chats created from September 10 through December 26, UTC.
2. We requested up to six recent turns and kept up to five completed turns with retrievable user messages, in chronological order. The app returned at most 100 items per turn. We excluded tool output and reasoning. We clipped cleaned user text to 155 characters and assistant text to 76 per turn and screened the resulting snippets for identifiers, credentials, links, paths and sensitive details. The final 108 turn pairs include one missing user excerpt. The distribution of 1/2/3/4/5 retrieved turns was 3/8/1/4/14.
3. Six methods used those same excerpts. We also included the actual existing title, which may have been manually edited, and the editorial reference. Titles were limited to 56 code points. Three existing titles reached that cap. No existing chats were renamed or archived.
4. We generated **four separate ballots** for three fresh Codex reviewers and the owner. A system random generator assigned opaque IDs to chats and options and independently shuffled both orders for every ballot. Within a chat, two pairs of exact duplicate titles collapsed to one display each. Each ballot therefore had 238 distinct options for 240 method–chat pairs.
5. The three reviewers began with no parent conversation history and received instructions to read only their own ballot. They saw excerpts and candidate strings without generator labels, costs, earlier scores or other reviewers' outputs. A separate mapping joined the ratings after all ballots returned. The aggregation script verifies IDs, excerpts, exact text, candidate coverage, duplicates and score ranges. All 714 distinct votes passed. Duplicate options share one score within a ballot.
6. Raters evaluated accuracy for the latest substantive goal, distinguishing detail and readability together. The rubric was 1 misleading, 2 weak clue, 3 usable, 4 clear and specific, 5 excellent. Keyword lists could score five. Ties were allowed.

**Blinding limits.** The reviewers and the owner receive method-blind ballots. The coordinator knew the sources, and all three reviewers used the same model family. Stylistic clues can reveal a method. This is a randomized, source-blinded panel with separate ballots. Calling it fully double-blind would overstate the protocol.

### Agreement and pilot checks

All three reviewers gave exactly the same rating on **168 of 238** options (70.6%). Across the 714 unique-option reviewer pairs, 80.4% matched exactly and all were within one point. The mean absolute difference was 0.196. Shared model preferences can produce high agreement even if a person disagrees.

Before that panel, DeepSeek Flash judged the same material twice in shuffled and reversed order. Of 240 method–chat slots, 75 changed score, 3 by more than a point. The other pilot judge, the coordinator, gave its own editorial candidates 5/5 in every case. Neither pilot contributes to the primary ranking. The primary panel was added after seeing those pilots. The owner's ratings remain pending.

## Compute and cost

![Local extraction and generation latency with API response times](aggregate/latency.svg)

| Method | Median ms | p95 ms |
|---|---:|---:|
| TF-IDF | 0.13 | 0.22 |
| TextRank | 4.62 | 8.24 |
| YAKE | 21.12 | 34.10 |
| MiniLM | 31.09 | 77.04 |
| Qwen3 0.6B | 58.06 | 106.14 |
| DeepSeek Flash | 536.36 | 721.28 |

Single pass on Windows with an RTX 4060, Python 3.12 and llama.cpp build 13368. MiniLM used four CPU threads. Qwen used a loopback server with GPU offload requested, reasoning disabled and one slot. Server readiness added 1.25 seconds. The first local attempt returned HTTP 500, and a new full run succeeded. Local timings exclude model loading and TF-IDF corpus construction. API times include network delay with up to three concurrent clients. These measurements describe this run, not throughput guarantees.

| DeepSeek stage | Requests | Input | Cached input subset | Output | Estimated off-peak USD |
|---|---:|---:|---:|---:|---:|
| Title generation | 30 | 7,663 | 0 | 242 | $0.001295 |
| First pilot scores | 30 | 13,338 | 0 | 596 | $0.002358 |
| Reversed pilot scores | 30 | 13,338 | 5,120 | 596 | $0.001606 |
| **Total** | **90** | **34,339** | **5,120** | **1,434** | **$0.005259** |

These estimates use API-reported usage and [DeepSeek's Flash prices](https://api-docs.deepseek.com/quick_start/pricing/) on December 26, 2026. Per million tokens the off-peak prices were $0.15 for uncached input, $0.003 for cached input and $0.60 for output. Peak prices were double. No bill was fetched. Codex subscription or usage charges, local electricity and other providers are excluded.

### What would a user pay for titles alone?

| Renames per day | 30-day calls | Off-peak | Peak |
|---|---:|---:|---:|
| 5 | 150 | $0.0065 | $0.0129 |
| 20 | 600 | $0.0259 | $0.0518 |
| 100 | 3,000 | $0.1295 | $0.2589 |

This scales the observed 255.4 input and 8.1 output tokens per title. A longer 2,000-input / 12-output request at 20 renames per day would be about $0.18–$0.37 monthly. Repeated judging is not required to use a naming model.

## Product implications

Test MiniLM as an offline option and DeepSeek as an opt-in option for users comfortable sharing snippets. The embedding approach sometimes preserved a useful technical identifier where the small generator produced only a status update. Phrase extraction also retained filler and split some Chinese text awkwardly. The multilingual scope deserves a dedicated evaluation. No embedding model was fine-tuned.

Before choosing a default, compare the owner's scores on the separate blind ballot. Then test actual retrieval using a timed sidebar search with similar distractor chats. This study did not measure search time, title churn, willingness to send excerpts to another provider, or the value of leaving familiar titles unchanged.

[Method summaries](aggregate/methods.csv) · [Paired comparisons](aggregate/paired.csv) · [Agreement](aggregate/agreement.json) · [Token counts and prices](aggregate/usage.csv) · [Reproduction guide](README.md)
