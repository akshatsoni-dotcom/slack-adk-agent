---
name: oss-risk-review
description: Checklist for reviewing the security, licence and supply-chain risk of open-source software. Load this when an option being evaluated is open source, or when the user asks about risk, security, licensing, compliance or "is it safe to use".
---

# Open-source risk review

When an option is open source, assess these five areas and add a short
**Open-source risk** section to the answer, just before "Risks and open
questions", with one line per area and a 🟢 / 🟡 / 🔴 rating.

1. **Licence.** Identify the exact licence and check it against
   `references/licence-guide.md`. Flag any recent licence change, such as a
   move to BSL or SSPL.
2. **Security track record.** Recent CVEs (last 24 months), how severe they
   were, and how quickly fixes shipped. Is there a security policy or
   SECURITY.md, and a way to report vulnerabilities?
3. **Maintenance health.** Release cadence, time since the last release, how
   many active maintainers, whether one company controls it, and whether a
   foundation (CNCF, Apache, Linux Foundation, OpenSSF) backs it.
4. **Supply chain.** Signed releases or provenance (Sigstore, SLSA), an
   OpenSSF Scorecard if one is published, and the size of the dependency tree.
5. **Exit cost.** How hard it would be to migrate away later: proprietary
   formats, APIs, or lock-in to one vendor's managed service.

Use web_researcher to fill gaps. Ask it specifically for "CVEs", "licence",
"OpenSSF Scorecard" and "release history" for the project. Mark anything you
couldn't verify as 🟡 "not verified", never as 🟢.
