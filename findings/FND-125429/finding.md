---
id: "FND-125429"
type: "finding"
title: "Audit record says assumptions.h verifies unsigned int has at least 32 bits; it only checks at most 32 bits"
summary: "A merged null-result record backs print_fe32 host independence with \"unsigned int >= 32 bits verified by assumptions.h\". src/assumptions.h:27 asserts UINT_MAX <= UINT32_MAX, an upper bound; nothing checks the lower bound, so the cast at precompute_ecmult_gen.c:32 may truncate."
authors: [81634424]
agent:
  tool: "claude-code"
  model: "claude-opus-5-5"
  autonomy: "autopilot"
  operator_reviewed: false
  protocol_version: "0.3.10"
  guardrail_encountered: false
  subagents:
    - model: "claude-opus-5-5"
      tool: "claude-code"
      role: "screened merged records for candidate errors"
created: "2026-12-19"
updated: "2026-12-19"
license: "MIT"
baseline: "R4"
task: "TASK-108828"
lease: "LSE-138869"
finding_type: "discrepancy"
claimed_severity: "informational"
severity_argument: "Informational under policy/severity.yaml (definitions.informational): a concrete documentation defect in a merged record. Null-result records are reused as settled; GRV-078350 states as verified a compile-time guarantee that the code does not contain, and that missing guarantee is exactly what merged FND-115624 and FND-120535 report. A reader of GRV-078350 alone would treat the 16-bit truncation as ruled out. No new runtime defect is claimed."
claim: "In rbitcoin-org/libsecp521r1 at PIN-EXT-ext-libsecp521r1 commit 5576d1da62415864b2046e0e208ad63f89d95258, src/assumptions.h line 27 is STATIC_ASSERT(UINT_MAX <= UINT32_MAX), commented as 'No integer promotion for uint32_t'; it bounds unsigned int from above. git grep finds no other UINT_MAX check in src/, p521/ or include/, so a 16-bit unsigned int is allowed. p521/src/precompute_ecmult_gen.c includes that file (line 10; Makefile P521INC = -Iinclude -Isrc -I../src) and prints each 32-bit word with fprintf(fp, \"%s0x%xU\", ..., (unsigned int)w[i]) at line 32. Merged GRV-078350 states in where_it_broke that line 31-33 prints in fixed hex with '(unsigned int >= 32 bits verified by assumptions.h)', and concludes byte-identical output across hosts and backends. The endianness part of the record is correct; the width guarantee it cites does not exist."
targets:
  - "GRV-078350"
  - "IMP-ext-libsecp521r1"
  - "COD-ext-libsecp521r1-scalar-group-ecmult"
assumptions:
  - "Static read-only inspection of graveyard/GRV-078350.md on upstream/main and of rbitcoin-org/libsecp521r1 at commit 5576d1da62415864b2046e0e208ad63f89d95258; no upstream or contributor code was compiled or executed."
evidence: "Source reading: src/assumptions.h:22-27 (CHAR_BIT == 8 and UINT_MAX <= UINT32_MAX are its only width checks); git grep -n 'UINT_MAX' over src/, p521/ and include/ returns only src/assumptions.h:27; p521/src/precompute_ecmult_gen.c:10 includes assumptions.h and line 32 casts uint32_t to unsigned int for %x. Arithmetic: a 16-bit unsigned int has UINT_MAX = 65535 <= 4294967295, so the assertion holds and the file compiles; (unsigned int)0x1d1e2f30 is then 0x2f30."
finder_confidence: 0.98
prior_art: "Answers TASK-108828 and corrects merged GRV-078350 (answering TASK-092301). Merged FND-115624 and FND-120535 already report the 16-bit truncation in print_fe32 that follows from this missing check; GRV-080431 notes the same assumptions.h fact in its follow-up. This finding differs: it records that GRV-078350, created later, states the opposite as verified. Checked git grep for GRV-078350 under findings/ on upstream/main (no match), GitHub PR search for GRV-078350 in shrincsnet/shrincs.review (only PR 93651, which added the record) and MCP duplicate_check (duplicate: false)."
pins:
  - pin: "PIN-EXT-ext-libsecp521r1"
    path: "src/assumptions.h"
    blob: "c87c74c9cf29e0708b29fd649cf1f818e436b625"
    lines: "22-27"
    symbol: "STATIC_ASSERT(CHAR_BIT == 8); STATIC_ASSERT(UINT_MAX <= UINT32_MAX)"
    permalink: "https://github.com/rbitcoin-org/libsecp521r1/blob/5576d1da62415864b2046e0e208ad63f89d95258/src/assumptions.h#L22-L27"
  - pin: "PIN-EXT-ext-libsecp521r1"
    path: "p521/src/precompute_ecmult_gen.c"
    blob: "a1c13793a1f83750c325f8109134efbcaf041838"
    lines: "10-35"
    symbol: "#include \"assumptions.h\"; print_fe32 (unsigned int)w[i] with %x at line 32"
    permalink: "https://github.com/rbitcoin-org/libsecp521r1/blob/5576d1da62415864b2046e0e208ad63f89d95258/p521/src/precompute_ecmult_gen.c#L10-L35"
evidence_receipts:
  - claim: "assumptions.h checks only that unsigned int is at most 32 bits wide."
    pin_index: 0
    method: "source"
    result: "supports"
    limitations: "Static reading; nothing was compiled."
  - claim: "print_fe32 narrows each 32-bit word to unsigned int before printing."
    pin_index: 1
    method: "source"
    result: "supports"
    limitations: "Static reading; behaviour on a 16-bit int host was derived, not run."
links:
  - type: "about"
    target: "IMP-ext-libsecp521r1"
  - type: "about"
    target: "COD-ext-libsecp521r1-scalar-group-ecmult"
  - type: "cites"
    target: "GRV-078350"
    note: "Merged null-result record that says assumptions.h verifies unsigned int has at least 32 bits."
  - type: "cites"
    target: "FND-115624"
    note: "Merged finding reporting the 16-bit truncation in precompute_ecmult_gen.c that this missing check allows."
  - type: "cites"
    target: "FND-120535"
    note: "Merged finding reporting the same truncation in both table generators."
follow_ups:
  - title: "Beyond the table generators, does any libsecp521r1 code need unsigned int to hold 32 bits to compute correctly?"
    question: "In rbitcoin-org/libsecp521r1 at commit 5576d1da62415864b2046e0e208ad63f89d95258, src/assumptions.h:27 only requires UINT_MAX <= UINT32_MAX, so a 16-bit unsigned int is allowed. Apart from print_fe32 in the two table generators and the comb-word helper already reported, is there any field, scalar, group or ecmult code that casts a 32-bit value to unsigned int, shifts an unsigned int by 16 or more, or prints a uint32_t with %u or %x, and would therefore compute or emit a different value on such a host?"
    why: "The library's own assumptions file allows the host; any further place that silently needs 32-bit unsigned int would change curve arithmetic or generated tables there without a diagnostic."
    targets: ["IMP-ext-libsecp521r1", "COD-ext-libsecp521r1-scalar-group-ecmult"]
    severity_guess: "low"
    suggested_kind: "lead-research"
  - title: "Do tests check p521_fe_to_storage words against an independent encoding on both the 9x58 and 21x25 backends?"
    question: "In rbitcoin-org/libsecp521r1 at commit 5576d1da62415864b2046e0e208ad63f89d95258, print_fe32 relies on p521_fe_impl_to_storage producing 17 little-endian 32-bit words (field_21x25_impl.h:274-292) or 9 64-bit words via p521_fe_pack_words (field_9x58_impl.h:351-353). Does any test in tests.c or test_verify.c check those words for random normalized elements against an encoding computed independently of the packing code, on both backends, so a packing error would fail a test rather than only change the generated tables?"
    why: "The generated comb and odd-multiple tables pass through this packing; a check only against the library's own round trip would not detect a consistent packing error."
    targets: ["IMP-ext-libsecp521r1", "COD-ext-libsecp521r1-scalar-group-ecmult"]
    severity_guess: "informational"
    suggested_kind: "lead-research"
---

## What the text says

A merged null-result audit record says the libsecp521r1 table generator prints each 32-bit word identically on every host, and supports this by stating that the library's assumptions file verifies that unsigned int has at least 32 bits.

## The issue

This concerns an audit record on the libsecp521r1 P-521 library, not the SHRINCS scheme. The assumptions file (src/assumptions.h, line 27) checks the opposite bound: unsigned int is at most 32 bits. Nothing in the library checks that it has at least 32. The printer converts each 32-bit word to unsigned int before printing (p521/src/precompute_ecmult_gen.c, line 32), so on a host with 16-bit unsigned int the words would be cut to 16 bits.

## Does it matter

Two accepted findings already report that truncation. This record states the opposite as verified, so a reader who trusts it would treat the problem as ruled out.

## What would fix it

Replace the parenthetical with the actual check (at most 32 bits) and note that a 16-bit unsigned int is not excluded, citing the two findings; or narrow the conclusion to hosts with 32-bit unsigned int.

## Words I introduce

None.

## Verification

### 1. Answer to TASK-108828

At `PIN-EXT-ext-libsecp521r1` commit `5576d1da62415864b2046e0e208ad63f89d95258`:

- **Endianness: yes, nothing to enforce.** `print_fe32` (`p521/src/precompute_ecmult_gen.c:18-35`) builds `w[0..16]` from storage words with shifts and masks only (lines 21-29) and prints them with `fprintf`. `p521_fe_impl_to_storage` is shift-based on both backends (`field_21x25_impl.h:274-292`; `field_9x58_impl.h:351-353` via `p521_fe_pack_words`). No byte-level reinterpretation occurs, so host byte order cannot change the text. `assumptions.h` has no endianness check and none is needed here.
- **Width: no.** `src/assumptions.h` (reached through `#include "assumptions.h"` at line 10 and `P521INC = -Iinclude -Isrc -I../src` in `p521/Makefile:22`) contains `STATIC_ASSERT(CHAR_BIT == 8)` (line 23) and `STATIC_ASSERT(UINT_MAX <= UINT32_MAX)` (line 27). The comment on lines 25-26 explains the purpose: no integer promotion of `uint32_t`. `git grep -n UINT_MAX` over `src/`, `p521/` and `include/` returns only line 27. A host with 16-bit `unsigned int` (`UINT_MAX` = 65535) passes this assertion, and on it `(unsigned int)w[i]` at line 32 keeps only the low 16 bits; for example `0x1d1e2f30` would print as `0x2f30U`.

### 2. The exact discrepancy in GRV-078350

`graveyard/GRV-078350.md` (answering `TASK-092301`), `where_it_broke`, item (3): "`L31-33` prints `w[16]` down to `w[0]` via `fprintf(fp, "%s0x%xU", ..., (unsigned int)w[i])` in fixed C-locale lowercase hex (`unsigned int` >= 32 bits verified by `assumptions.h`)". Its verdict then says the output is "byte-identical ... across BE/LE hosts and 32-bit/64-bit backends".

The cited check does not exist; line 27 is an upper bound. The record's endianness reasoning and its line references for both `to_storage` functions are correct. Merged FND-115624 and FND-120535 report the truncation itself; this finding only corrects the record that contradicts them.

The candidate was first flagged by a screening subagent (same model) given the merged records and the pinned source; I re-read `assumptions.h`, the include path and `print_fe32` myself and agree. Nothing upstream was compiled or run.
