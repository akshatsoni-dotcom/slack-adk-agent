---
name: tech-decision-memo
description: The team's standard format and method for technical decision memos. Load this whenever you compare two or more technologies, products, vendors or approaches and give a recommendation.
---

# Tech decision memo

Use this method for every comparison and recommendation.

## Method

1. **Frame the decision.** Restate in one sentence what is being decided and
   for what context. If the user gave only one option, add the 1-2 most
   credible alternatives yourself and say that you did.
2. **Choose criteria.** Read `references/scoring-rubric.md`. Pick 4-6
   criteria from it that matter for this decision, with weights. If the user
   says something matters more (cost, speed, security...), raise its weight.
3. **Gather evidence.** Base every score on evidence from the research
   tools, not on general knowledge alone.
4. **Score.** Give each option a 1-5 score per criterion, using the anchors
   in the rubric. Then call `score_options` to compute the weighted ranking.
   Never do the arithmetic yourself.
5. **Write the memo.** Follow `references/memo-template.md` exactly.

## Rules

- A recommendation must be conditional when the scoring result says it's a
  close call: "Choose A if ..., choose B if ...".
- Every factual claim (versions, dates, licences, benchmarks) needs a source
  from the research. If evidence is missing, say "not verified".
- Keep it short: someone should be able to read it in 2 minutes.
