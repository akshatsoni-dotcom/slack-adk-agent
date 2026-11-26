# Memo template

Use these sections, in this order, with these headings. Use Markdown.

```
## 🧭 Decision: <one line: what is being decided, for what context>

**TL;DR:** <recommendation in one or two sentences, including the main reason>

### Options considered
- **<Option A>**: <one line: what it is, maintainer, latest version/date>
- **<Option B>**: <...>

### How they compare
<the `table` returned by score_options, inside a ``` code block>
<one line explaining the weights, e.g. "Weighted for operability and ecosystem">

### Key evidence
- **<Option A>**: <2-4 bullets of the most decision-relevant facts, with sources>
- **<Option B>**: <...>

### Under the hood
<only if repo analysis was done: 2-4 bullets on architecture or extensibility
differences that matter for this decision>

### Recommendation
<"Go with X" or, if close_call is true, "Choose X if ..., choose Y if ...">

### Risks and open questions
- <what could make this the wrong choice; what to validate in a proof of concept>

### Sources
- <title>(<url>) - list the links you actually used, at most 8
```
