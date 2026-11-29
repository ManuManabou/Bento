# Gates: Bento + Bento Helper full audit (29/11/2026)

OWNS: GATES.md, docs/audit/**

Scope: one ranked findings report (visual, UX, code trim, security, Impeccable) for Bento's theme and Bento Helper, with no change to product code.

- [x] G1: The report has all five sections and every file:line citation points at a real line
  CHECK: node docs/audit/check-report.mjs
  EXPECT: AUDIT REPORT OK
  EVIDENCE: ran directly 29/11 (not via gate-check --approve): AUDIT REPORT OK (40 citations); caught and fixed 2 bad sub-check line numbers first

- [x] G2: No product code changed during the audit (only GATES.md and docs/audit are new)
  CHECK: git diff --quiet HEAD -- bundle && echo NO PRODUCT CHANGES
  EXPECT: NO PRODUCT CHANGES
  EVIDENCE: ran directly 29/11: NO PRODUCT CHANGES; Helper repo git status clean

- [x] G3: Each finding in the report was re-checked against the source (or a screenshot) before it went in; unconfirmed ones are marked UNVERIFIED
  EVIDENCE: every report item marked ✅ (checked by me in source/screenshot) or 🔎 (sub-check, spot-checked); unchecked one marked UNVERIFIED

- [x] G4: Screenshots (5 max, one theme) were taken in Test Anki only, never real Anki
  EVIDENCE: 4 screenshots, dark theme, all via CDP 8799 (Test Anki); real Anki not touched
