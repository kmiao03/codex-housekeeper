# Housekeeper · Full five-turn rerun

**26 December 2026 · 30 matched chats · 115 complete exchanges**

Follow-up: [Owner ratings and matched panel results from 14 chats](OWNER.md).

Score your own ballot before reading this report if you want to stay blind. The [first study](../RESULTS.md) and its original scorecard remain separate.

## What changed?

Giving the generators full recent exchanges helped DeepSeek and each of the three statistical extractors on average. MiniLM did worse, and the Qwen result was inconclusive. **DeepSeek Flash produced 29 titles rated at least 4 out of 5**, with a 4.73 mean. Its median response time was 568 ms. No local method reached a mean of 3 in this run.

The most useful comparison is between short and full titles scored **by the same reviewers against the same full turns**. For example, the original panel gave DeepSeek 4.78 and the new panel gave its new titles 4.73. Comparing those two figures alone would miss an improvement. When the new panel rated the original titles, its mean was 4.20. That makes the paired difference +0.53.

![Short and full title ratings under the same evidence](aggregate/scores.svg)

| Method | Original study | Old titles rescored | New titles | Paired change | Win / tie / loss |
|---|---:|---:|---:|---:|---:|
| Existing title | 2.32 | 2.16 | 2.16 | 0.00 | 0 / 30 / 0 |
| TF-IDF | 2.52 | 2.20 | 2.72 | +0.52 | 18 / 4 / 8 |
| TextRank variant | 2.13 | 2.01 | 2.69 | +0.68 | 20 / 3 / 7 |
| YAKE | 1.97 | 1.77 | 2.32 | +0.56 | 19 / 3 / 8 |
| MiniLM | 3.39 | 3.06 | 2.38 | −0.68 | 4 / 6 / 20 |
| Qwen3 0.6B Q8 | 2.96 | 2.66 | 2.81 | +0.16 | 14 / 5 / 11 |
| DeepSeek Flash | 4.78 | 4.20 | 4.73 | +0.53 | 16 / 10 / 4 |
| Codex editor reference | 4.73 | 4.34 | 4.81 | +0.47 | 12 / 17 / 1 |

The original column preserves the first study's published means. Paired differences use unrounded ratings from the new panel. Each row compares the method to itself. Editorial references were chosen manually by the coordinating assistant with access to prior context. They are not human judgments.

![Mean differences and 95% paired bootstrap intervals](aggregate/change.svg)

Intervals use 10,000 paired bootstrap resamples of 30 chats with replacement and seed 314159. Each chat is one observation. Qwen's change is +0.16 with an interval from −0.40 to +0.67. The full Qwen and TF-IDF means differ by just +0.09 [−0.27, +0.41]. DeepSeek beats full Qwen by +1.92 [+1.60, +2.27]. These are descriptive intervals for one user's selected sample, without multiple-comparison corrections.

## Why full inputs can hurt

There is no length limit on each supplied message in this run. One issue for extraction is that a long assistant answer can introduce many technical terms that are incidental to the user's goal. A generator can also copy an assertion from a reply as if it were a task label. These are hypotheses from inspecting outputs, not isolated causal effects.

MiniLM's 256-wordpiece limit required a change. The earlier experiment retained only the last 256 wordpieces of the document for its topic vector. The new implementation encodes every consecutive block of 254 content wordpieces with two special tokens and pools across all blocks. Candidate selection still uses phrase similarity. This tests a specific pooling strategy. It cannot establish that longer context harms embeddings in general. A useful next comparison would hold the title pool fixed and compare uniform pooling, recency weighting, and user-only weighting.

## Data and evaluation

- Matched all 30 previous thread IDs. Read the user-message events and final responses from local records, combining multiple user messages in the same turn and following split logs. Excluded hidden reasoning, tool output, system prompts, and automated turns without user messages. Binary attachments are not included. File references, credentials, direct identifiers and sensitive details were screened or masked. Voice transcript fragments may contain repeated text.
- Used the last five completed user/assistant pairs where available. The distribution was **3 chats with one pair, 6 with two, 1 with three, 3 with four and 17 with five**. The local scoring page can expand all 302 recorded user exchanges, including 7 interrupted or unfinished exchanges. Its earlier history stays on the owner's computer.
- The screened input grew from 19,419 to 235,976 characters across the 30 chats, roughly 12.2 times as much. The first run's per-message limits were 155 and 76 characters. The local logs recovered additional pairs in four chats. Some five-turn windows also shifted. The comparison includes retrieval and redaction changes alongside length.
- As a sensitivity check, 19 chats had equal turn counts and matched each old answer's first ten normalized letters or digits within the corresponding full answer. In that subset the DeepSeek difference was +0.26 and MiniLM's was −0.89. This heuristic can miss genuine matches and does not certify identical inputs. See the matched columns in [methods.csv](aggregate/methods.csv).
- Combined both sets of eight titles per chat, collapsed exact duplicates within each chat and assigned fresh opaque IDs. Each of three independent ballots used a separate shuffle of conversations and titles. Two fresh Codex reviewers split each ballot into disjoint halves of 15 chats. Each reviewer saw only their assigned files, without source labels, previous scores or access to the answer key in the packet. No votes from the preliminary local-only packets were used.
- The original 1–5 rubric assesses identification of the latest substantive goal, specificity, and readability together. A score of 1 means misleading or unusable, 3 means usable and 5 means excellent. This is a prediction of usefulness, not measured retrieval speed. The owner has a separate ballot with the new titles alone, **238 distinct choices**.
- All 1,317 ratings passed mapping checks covering 439 unique options. Three reviewers agreed exactly on 322 (73.3%). Of 1,317 pairwise comparisons, 1,082 matched exactly and 1,313 were within one point. Mean absolute disagreement was 0.184. Reviewers share a model family and could infer methods from style. The coordinator knew the sources. This is source-blinded evaluation.
- The two secondary DeepSeek passes rated new titles only, in randomized then reversed order. They do not enter primary estimates. No owner ratings are included.

## Runtime and cost

| Generator | Median ms | p95 ms | Mean score ≥4 in |
|---|---:|---:|---:|
| TF-IDF | 1.9 | 5.9 | 3/30 |
| TextRank | 83.9 | 248.9 | 3/30 |
| YAKE | 103.6 | 232.8 | 3/30 |
| MiniLM | 669.2 | 2,296.7 | 2/30 |
| Qwen3 0.6B | 211.9 | 585.5 | 5/30 |
| DeepSeek Flash | 568.2 | 678.6 | 29/30 |

The local Qwen server started in 1.88 seconds with a 12,288-token context after a 32,768-token allocation failed. Its largest prompt used 6,582 tokens. Model startup and corpus fitting are excluded from per-title latency. Local jobs overlapped, and the hosted run used up to three clients, so precise speed ratios should not guide a capacity plan.

DeepSeek reported 59,576 input and 232 output tokens for the 30 titles. At the [Flash rates used in the original run](https://api-docs.deepseek.com/quick_start/pricing/), that costs about **$0.0091 off-peak or $0.0182 peak**. For 20 similar renames a day over 30 days the estimate is **$0.18–$0.36 per user**. Input, output and cache usage for both judging passes bring the entire rerun to approximately $0.0217 off-peak. Both experiments together are about $0.027 at off-peak rates. These are usage estimates, not provider invoices, and exclude Codex and local costs.

[Methods](aggregate/methods.csv) · [Pairwise comparisons](aggregate/paired.csv) · [Agreement](aggregate/agreement.json) · [API usage](aggregate/usage.csv) · [Reproduction guide](README.md)
