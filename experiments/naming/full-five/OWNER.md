# Owner ratings · Full-context title study

**DeepSeek Flash was the highest-rated automated method on the owner's ballot.** It averaged 4.14 out of 5. Qwen and the existing titles both averaged 2.79. The Codex editorial reference averaged 4.36, but its direct comparison with DeepSeek ended in three wins each and eight ties.

The export covered the first 14 chats in the randomized ballot. Each had eight distinct scored options, giving **112 ratings**. The other 16 chats contributed no ratings. The comparison uses the same 14 full-context cases for every column here. The [30-chat model study](RESULTS.md) remains separate.

![Owner and blinded panel means for the same fourteen chats](owner-aggregate/ratings.svg)

| Source | Owner mean | Panel mean | Owner rated 4–5 | Top choice including ties |
|---|---:|---:|---:|---:|
| Codex editor, reference | 4.36 | 4.64 | 11 | 9 |
| DeepSeek Flash | 4.14 | 4.69 | 9 | 9 |
| Existing sidebar title | 2.79 | 1.79 | 5 | 4 |
| Qwen3 0.6B | 2.79 | 2.88 | 3 | 2 |
| MiniLM | 2.36 | 2.02 | 0 | 0 |
| YAKE | 2.21 | 2.26 | 0 | 0 |
| TF-IDF | 2.14 | 2.50 | 2 | 0 |
| TextRank variant | 2.07 | 2.57 | 0 | 0 |

Panel scores average three blinded model ratings per title. The owner and panel had at least one top choice in common in 12 of 14 chats. Mean absolute difference between the owner and the panel average across the 112 titles was 0.70 points. The largest systematic gap was on existing titles, which the owner scored a full point higher. Familiarity may matter, but this study cannot isolate its effect.

## Would automatic replacement help?

| Owner comparison | Wins | Ties | Losses | Mean difference | Paired 95% interval |
|---|---:|---:|---:|---:|---:|
| DeepSeek vs. existing | 9 | 1 | 4 | +1.36 | +0.07 to +2.50 |
| DeepSeek vs. Qwen | 10 | 3 | 1 | +1.36 | +0.36 to +2.21 |
| DeepSeek vs. editor | 3 | 8 | 3 | −0.21 | −0.93 to +0.43 |
| Qwen vs. existing | 5 | 3 | 6 | 0.00 | −0.79 to +0.86 |

A replacement rule matters. When the existing title scored 1–3, DeepSeek improved eight of nine titles. When the existing title scored 4–5, DeepSeek improved one, tied one and made three worse. This split is exploratory and partly reflects the scale's ceiling. It uses the owner's ratings after the fact, so it is not a deployable trigger.

**Product recommendation.** Test an opt-in DeepSeek suggestion for vague titles. Preserve manual names and stable project keywords. Show the original and proposed title side by side and measure acceptance, later reversals and retrieval time. This ballot offers little support for unconditional Qwen replacement. Keyword lists could still help search, which was not tested.

## Limits

One person rated a partial ballot. The order was randomized, but stopping early can introduce bias. The owner could inspect earlier history and recognize familiar titles. Model reviewers saw only the recent exchanges. The editor had prior context and picked titles case by case. Participants rated the full-context options only, so human preference for longer versus shorter input remains untested. Paired intervals use 10,000 bootstrap resamples of complete chats, seed 314159, without multiple-testing corrections.

[Ratings and distributions](owner-aggregate/ratings.csv) · [All paired comparisons](owner-aggregate/comparisons.csv) · [Analysis guide](README.md)
