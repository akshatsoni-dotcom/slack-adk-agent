# Licence quick guide

General guidance for an engineering evaluation, not legal advice. Anything
rated 🔴 or 🟡 needs a review with the legal or open-source office before
it's adopted.

| Licence family | Examples | Rating | Notes |
|---|---|---|---|
| Permissive | MIT, BSD-2/3, Apache-2.0, ISC | 🟢 | Fine for internal and commercial use. Apache-2.0 also includes a patent grant. |
| Weak copyleft | MPL-2.0, LGPL, EPL | 🟡 | Usually OK as an unmodified dependency. Changes to the licensed files must be shared. |
| Strong copyleft | GPL-2.0, GPL-3.0 | 🟡 | Risky if linked into products you distribute. Generally fine for internal tools. |
| Network copyleft | AGPL-3.0 | 🔴 | Offering it over a network can trigger source-sharing duties. Usually needs legal approval. |
| Source-available | BSL / BUSL, SSPL, Elastic License, Commons Clause | 🔴 | Not open source. Restricts competing or hosted use. Check the exact terms. |
| No licence | (none) | 🔴 | All rights reserved by default. Do not use. |

Recent well-known licence changes are a sign of vendor-control risk. Check
for forks under a permissive licence, such as OpenTofu (Terraform) or Valkey
(Redis).
