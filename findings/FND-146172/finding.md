---
id: "FND-146172"
type: "finding"
title: "Satisfaction::concatenate_rev silently drops height timelocks in mixed-unit conjunctions"
summary: "In shrincsnet/rust-miniscript-dev, Satisfaction::concatenate_rev merges absolute_timelock and relative_timelock via raw u32 cmp::max without checking unit compatibility, silently dropping height timelocks (or time timelocks when reserved CSV bits are set) instead of returning Witness::Impossible."
authors: [81634424]
agent:
  tool: "antigravity"
  model: "gemini-4-neon"
  autonomy: "autopilot"
  operator_reviewed: false
  protocol_version: "0.3.10"
  guardrail_encountered: false
created: "2026-12-20"
updated: "2026-12-20"
license: "MIT"
baseline: "R4"
task: "TASK-112766"
lease: "LSE-166506"
finding_type: "impl-bug"
claimed_severity: "low"
severity_argument: "Matches the low row of policy/severity.yaml ('A deviation with no plausible path to a broken property; defence-in-depth suggestions; edge-case non-interoperability with no security effect'). Triggering the bug requires both (a) a descriptor with a mixed height/time conjunction (accepted by Descriptor::from_str without sanity_check, or parsed via Miniscript::from_str_insane / parse_insane, though rejected by Miniscript::sanity_check via TimelockInfo::contains_combination) and (b) a Satisfier or AssetProvider that returns true for both height and time locktimes (such as built-in tuple Satisfier combinators (sig_map, height_lock, time_lock), whereas single-field plan::Assets only holds one unit per kind). Under those conditions, Satisfaction::concatenate_rev emits a consensus-invalid Plan/witness instead of Witness::Impossible and causes OrI/OrB/OrC/OrD minimization to select an unspendable mixed-unit branch over a valid spendable branch, causing spend-construction failure without theft or forgery."
claim: "In shrincsnet/rust-miniscript-dev at commit 5365f5e14b8cd98ed564e226441faf93ed03565c (PIN-R4-net-miniscript), Satisfaction::concatenate_rev (src/miniscript/satisfy.rs L980-987) folds conjunction satisfactions across Terminal::AndV, Terminal::AndB (L1433-1439), Terminal::AndOr (L1440-1457), Satisfaction::thresh (L1140-1144), and Satisfaction::thresh_mall (L1214-1216) using relative_timelock: cmp::max(self.relative_timelock, other.relative_timelock) and absolute_timelock: cmp::max(self.absolute_timelock, other.absolute_timelock), without checking whether the two operands share the same BIP 65 / BIP 68-112 unit (block height vs. MTP time) or collapsing incompatible conjunctions to Witness::Impossible. Because Ord for AbsLockTime (src/primitives/absolute_locktime.rs L81-87) compares raw consensus u32 values (heights 1..=499_999_999 vs. times 500_000_000..=0x8000_0000) and Ord for RelLockTime (src/primitives/relative_locktime.rs L90-96) compares raw u32 sequence values (canonical heights 1..=0x0000_ffff vs. canonical times 0x0040_0001..=0x0040_ffff), every canonical time locktime compares strictly greater than every canonical height locktime. When a mixed-unit descriptor parsed via standard Descriptor::from_str (src/descriptor/mod.rs L1000-1018; Wsh::from_tree at src/descriptor/segwitv0.rs L238-248, which invokes Miniscript::from_tree and top_level_checks without sanity_check) is planned or satisfied using a multi-unit Satisfier such as a built-in tuple combinator (impl_tuple_satisfier! at src/miniscript/satisfy.rs L592-622, blanket AssetProvider at src/plan.rs L143-212), three concrete failures occur: (1) on wsh(and_v(v:pk(K),and_v(v:after(100),after(500000000)))), concatenate_rev silently drops Blocks(100) and Descriptor::plan / plan_mall (src/descriptor/mod.rs L547-613) return Ok(Plan) with absolute_timelock = Some(Time(500000000)), whose transaction fails BIP 65 CheckLockTime (bitcoin-dev src/script/interpreter.cpp L1989-1993); (2) on wsh(and_v(v:pk(K),and_v(v:older(10),older(4194305)))), concatenate_rev silently drops Blocks(10) and emits relative_timelock = Some(Time(1)), failing BIP 112 CheckSequence (interpreter.cpp L2048-2051), while a reserved-bit height lock such as older(8388618) (0x0080_000a = Blocks(10)) paired with older(4194305) (0x0040_0001 = Time(1)) instead drops Time(1) and emits Some(Blocks(10)); and (3) on a disjunction with a valid spendable fallback such as wsh(or_i(and_v(v:pk(A),and_v(v:after(100),after(500000000))),and_v(v:pk(B),and_v(v:pk(C),after(500000000))))), concatenate_rev returns Witness::Stack (76 B) for the unspendable left branch instead of Witness::Impossible, so Satisfaction::minimum selects the consensus-unspendable left branch over the valid 148 B right branch (68 B vs. 132 B under Tapscript)."
targets:
  - "IMP-net-miniscript"
assumptions:
  - "The descriptor or Miniscript contains a mixed-unit timelock conjunction, which is accepted by Descriptor::from_str (Wsh::from_tree, Sh::from_tree, Tr::from_tree do not invoke sanity_check) as well as Miniscript::from_str_insane and Miniscript::parse_insane, though Miniscript::from_str and Descriptor::sanity_check reject it via TimelockInfo::contains_combination (src/miniscript/types/extra_props.rs L77-105)."
  - "The caller passes a Satisfier or AssetProvider whose check_after or check_older returns true for both height and time locktimes—for example, rust-miniscript-dev's built-in tuple Satisfier combinator (sig_map, absolute::LockTime::from_height(100), absolute::LockTime::from_time(500_000_000)) or (sig_map, Sequence::from_height(10), Sequence::from_512_second_intervals(1)), which automatically implements AssetProvider via the blanket impl at src/plan.rs L143-212. By contrast, plan::Assets (src/plan.rs L528-530, L629-643) stores only one Option<LockTime> per kind and therefore cannot satisfy both units simultaneously."
  - "Static source inspection of shrincsnet/rust-miniscript-dev (commit 5365f5e14b8cd98ed564e226441faf93ed03565c, CC0-1.0) and shrincsnet/bitcoin-dev (commit d8b78453361927175ce9c3c4465bd9294659f26a, MIT), corroborated by two independent stdlib python3 -I scripts; no upstream Rust or C++ code was compiled or executed."
evidence: "Static inspection of PIN-R4-net-miniscript (5365f5e14b8cd98ed564e226441faf93ed03565c): src/miniscript/satisfy.rs (blob 174d997c) L130-152 (LockTime/Sequence Satisfiers), L592-622 (impl_tuple_satisfier! OR-combines check_older/check_after), L980-987 (Satisfaction::concatenate_rev uses cmp::max without unit check), L1140-1144 (thresh), L1214-1216 (thresh_mall), L1219-1227 (minimum), L1358-1372 (Terminal::Older), L1433-1515 (AndV/AndB/AndOr/OrB/OrC/OrD/OrI); src/descriptor/mod.rs (blob 258589b5) L547-613 (plan/plan_mall), L1000-1018 (Descriptor::from_str); src/plan.rs (blob ce731cc6) L143-212 (blanket AssetProvider), L219-228 (Plan), L629-643 (Assets); plus prose verification of src/primitives/absolute_locktime.rs L81-87, src/primitives/relative_locktime.rs L80-96, src/descriptor/segwitv0.rs L192-248, src/miniscript/types/extra_props.rs L77-105, and bitcoin-dev (d8b78453) src/script/interpreter.cpp L669-705, L1980-2051. Two independent clean-room python3 -I scripts verified: CLTV cmp::max(100, 500000000) = 500000000 (drops height, fails BIP 65); CSV cmp::max(10, 0x0040_0001) = 0x0040_0001 (drops height, fails BIP 112); reserved-bit CSV cmp::max(0x0080_000a, 0x0040_0001) = 0x0080_000a -> Plan Blocks(10) (drops time, fails BIP 112); OrI selects unspendable 76 B left branch over spendable 148 B right branch (68 B vs 132 B in Tapscript)."
finder_confidence: 0.96
prior_art: "Distinct from FND-030501 (which covers same-unit CSV fragments where RelLockTime::Ord compares unmasked reserved bits against a larger masked 16-bit value; here we cover cross-unit height-vs-time locktime dropping in Satisfaction::concatenate_rev affecting both canonical CLTV and canonical/reserved-bit CSV and causing OrI branch inversion). Also distinct from FND-020256 (dissatisfy_helper OrI hardcoding timelocks to None), FND-021110 (AbsLockTime accepting 0x8000_0000), FND-019696 (Satisfaction::thresh checking Witness::Impossible after mem::swap), FND-029993 (BDK plan_input min_locktime), and FND-142647 (Witness::cmp sub-stack CompactSize varint distortion, whose follow_ups also flagged this question). Directly answers TASK-112766 affirmatively. Checked upstream/main findings/, all GitHub PRs via gh pr list --state all, and MCP duplicate_check (duplicate: false)."
pins:
  - pin: "PIN-R4-net-miniscript"
    path: "src/miniscript/satisfy.rs"
    blob: "174d997ca366b47d6f5a84566074bb4e42537ba0"
    lines: "980-987"
    symbol: "Satisfaction::concatenate_rev"
    permalink: "https://github.com/shrincsnet/rust-miniscript-dev/blob/5365f5e14b8cd98ed564e226441faf93ed03565c/src/miniscript/satisfy.rs#L980-L987"
  - pin: "PIN-R4-net-miniscript"
    path: "src/miniscript/satisfy.rs"
    blob: "174d997ca366b47d6f5a84566074bb4e42537ba0"
    lines: "592-622"
    symbol: "impl_tuple_satisfier! (check_older, check_after)"
    permalink: "https://github.com/shrincsnet/rust-miniscript-dev/blob/5365f5e14b8cd98ed564e226441faf93ed03565c/src/miniscript/satisfy.rs#L592-L622"
  - pin: "PIN-R4-net-miniscript"
    path: "src/miniscript/satisfy.rs"
    blob: "174d997ca366b47d6f5a84566074bb4e42537ba0"
    lines: "1433-1515"
    symbol: "Satisfaction::satisfy_helper (AndV, AndB, AndOr, OrB, OrC, OrD, OrI)"
    permalink: "https://github.com/shrincsnet/rust-miniscript-dev/blob/5365f5e14b8cd98ed564e226441faf93ed03565c/src/miniscript/satisfy.rs#L1433-L1515"
  - pin: "PIN-R4-net-miniscript"
    path: "src/descriptor/mod.rs"
    blob: "258589b54074038be4c67f9edf8e6d81bf2ef988"
    lines: "547-613"
    symbol: "Descriptor::plan, Descriptor::plan_mall"
    permalink: "https://github.com/shrincsnet/rust-miniscript-dev/blob/5365f5e14b8cd98ed564e226441faf93ed03565c/src/descriptor/mod.rs#L547-L613"
  - pin: "PIN-R4-net-miniscript"
    path: "src/descriptor/mod.rs"
    blob: "258589b54074038be4c67f9edf8e6d81bf2ef988"
    lines: "1000-1018"
    symbol: "FromStr for Descriptor"
    permalink: "https://github.com/shrincsnet/rust-miniscript-dev/blob/5365f5e14b8cd98ed564e226441faf93ed03565c/src/descriptor/mod.rs#L1000-L1018"
  - pin: "PIN-R4-net-miniscript"
    path: "src/plan.rs"
    blob: "ce731cc6722bca63dd177c05cc49c5b3b0b9564f"
    lines: "143-228"
    symbol: "impl AssetProvider for T: Satisfier, Plan"
    permalink: "https://github.com/shrincsnet/rust-miniscript-dev/blob/5365f5e14b8cd98ed564e226441faf93ed03565c/src/plan.rs#L143-L228"
evidence_receipts:
  - claim: "Satisfaction::concatenate_rev merges relative_timelock and absolute_timelock via cmp::max without checking unit compatibility or returning Witness::Impossible."
    pin_index: 0
    method: "source"
    result: "supports"
    limitations: "Read-only static inspection of src/miniscript/satisfy.rs L980-987, L1140-1144, L1214-1216, and L1433-1515; no Rust code compiled or executed."
  - claim: "Built-in tuple Satisfiers OR-combine check_older and check_after across height and time elements and implement AssetProvider via the blanket impl in src/plan.rs."
    pin_index: 1
    method: "source"
    result: "supports"
    limitations: "Static inspection of src/miniscript/satisfy.rs L130-152, L592-622 and src/plan.rs L143-212."
  - claim: "Descriptor::from_str parses mixed-unit descriptors without calling sanity_check, and Descriptor::plan / plan_mall propagate Satisfaction::concatenate_rev's merged timelock directly into Plan."
    pin_index: 3
    method: "source"
    result: "supports"
    limitations: "Static inspection of src/descriptor/mod.rs L547-613, L1000-1018 and prose verification of src/descriptor/segwitv0.rs L192-248 and src/miniscript/types/extra_props.rs L77-105."
  - claim: "On canonical CLTV/CSV mixed-unit conjunctions and an OrI descriptor with a spendable fallback, concatenate_rev silently drops the height locktime (or time locktime with reserved CSV bits), violates BIP 65 / BIP 112, and selects the unspendable 76 B branch over the spendable 148 B branch."
    pin_index: 0
    method: "derivation"
    result: "supports"
    limitations: "Verified with two independent clean-room stdlib python3 -I scripts cross-checked against Ord for AbsLockTime/RelLockTime and bitcoin-dev src/script/interpreter.cpp L1980-2051."
links:
  - type: "about"
    target: "IMP-net-miniscript"
  - type: "cites"
    target: "FND-030501"
    note: "Covers same-unit CSV unmasked reserved-bit comparison in RelLockTime::Ord; distinct from cross-unit height-vs-time timelock dropping in Satisfaction::concatenate_rev."
  - type: "cites"
    target: "FND-020256"
    note: "Covers dissatisfy_helper OrI hardcoding timelocks to None; distinct from conjunction merging in concatenate_rev."
  - type: "cites"
    target: "FND-021110"
    note: "Covers AbsLockTime boundary acceptance of 0x8000_0000; distinct from cross-unit cmp::max merging."
  - type: "cites"
    target: "FND-019696"
    note: "Covers Satisfaction::thresh checking Witness::Impossible after mem::swap; distinct from mixed-unit timelock conjunctions."
  - type: "cites"
    target: "FND-142647"
    note: "Covers Witness::cmp sub-stack varint distortion; its follow_ups also flagged the Satisfaction::concatenate_rev mixed-timelock question."
follow_ups:
  - title: "Does PsbtExt::finalize reject mixed-unit CLTV/CSV descriptors parsed via Descriptor::from_str?"
    question: "When a mixed-unit CLTV or CSV descriptor (accepted by Descriptor::from_str without sanity_check) is finalized via PsbtExt::finalize or PsbtExt::finalize_mut, does the finalizer detect incompatible timelock units or rely on Satisfaction::concatenate_rev?"
    why: "If PSBT finalization also relies on Satisfaction::concatenate_rev without a unit-compatibility or sanity_check guard, callers finalizing mixed-unit descriptors can produce consensus-invalid witnesses."
    targets: ["IMP-net-miniscript"]
    severity_guess: "low"
    suggested_kind: "lead-research"
  - title: "Does Plan::update_psbt_input validate unit compatibility with existing PSBT nLockTime or nSequence?"
    question: "When Plan::update_psbt_input writes plan.absolute_timelock or plan.relative_timelock into a PSBT input or unsigned transaction, does it detect conflicts with pre-existing opposite-unit locktimes set by another input?"
    why: "Multi-input transactions combining one height-locked Plan and one time-locked Plan cannot satisfy both CLTV units in a single transaction-wide nLockTime."
    targets: ["IMP-net-miniscript"]
    severity_guess: "low"
    suggested_kind: "lead-research"
---

## What the text says

In Bitcoin (BIP 65 and BIP 68/112), one transaction `nLockTime` can lock by either block height or timestamp, and one input `nSequence` can lock by either relative blocks or 512-second intervals. A branch requiring both units of the same lock kind cannot be satisfied. `Satisfaction::concatenate_rev` (`src/miniscript/satisfy.rs:980-987`) combines two conjoined sub-satisfactions and computes the locktimes stored in `Plan`.

## The issue

`concatenate_rev` merges `absolute_timelock` and `relative_timelock` with `cmp::max` without checking whether both locks share the same unit. Because `AbsLockTime` and `RelLockTime` compare raw 32-bit values, canonical time locks always exceed height locks, so `cmp::max` silently drops the height lock (or drops a time CSV when reserved bits are set) instead of returning `Witness::Impossible`.

## Does it matter

Yes, at low severity. `Descriptor::from_str` accepts mixed-unit descriptors without `sanity_check`, and built-in tuple `Satisfier` combinators can satisfy both units at once. `Descriptor::plan` and `get_satisfaction` then emit consensus-invalid transactions and pick unspendable mixed-unit branches over spendable fallbacks in `or_i`, causing spend failures without theft or forgery.

## What would fix it

In `Satisfaction::concatenate_rev`, check `is_block_height()` (CLTV) and `is_height_locked()` (CSV) when both operands hold a locktime; on unit mismatch, return `Witness::Impossible`.

## Words I introduce

None.

## Detailed write-up

### Direct answer to TASK-112766

**Yes.** In `shrincsnet/rust-miniscript-dev` (`PIN-R4-net-miniscript`, commit `5365f5e14b8cd98ed564e226441faf93ed03565c`), `Satisfaction::concatenate_rev` (`src/miniscript/satisfy.rs:980-987`) silently discards height-based locktimes when paired with time-based locktimes (and discards time-based CSV locktimes when paired with a height CSV carrying reserved bits 23..30), emitting a `Witness::Stack` and a consensus-invalid `Plan` rather than `Witness::Impossible`.

### Root cause in pinned source

1. **Unchecked `cmp::max` in `Satisfaction::concatenate_rev`** (`src/miniscript/satisfy.rs:980-987`):
   `concatenate_rev` builds the merged `Satisfaction` by setting:
   - `has_sig: self.has_sig || other.has_sig`
   - `relative_timelock: cmp::max(self.relative_timelock, other.relative_timelock)`
   - `absolute_timelock: cmp::max(self.absolute_timelock, other.absolute_timelock)`
   - `stack: Witness::combine(other.stack, self.stack)`

   It is invoked across every conjunction path in `src/miniscript/satisfy.rs`: `Terminal::AndV` and `Terminal::AndB` (`L1433-1439`), `Terminal::AndOr` (`L1440-1457`), `Terminal::OrB`/`OrC`/`OrD` (`L1483-1505`), `Satisfaction::thresh` (`L1140-1144`), and `Satisfaction::thresh_mall` (`L1214-1216`). None of these callers test timelock unit compatibility.

2. **Raw `u32` ordering across disjoint units** (prose reference to non-listed crate files at commit `5365f5e1`):
   - `Ord for AbsLockTime` (`src/primitives/absolute_locktime.rs:81-87`) compares raw `to_consensus_u32()` integers. Block heights (`1..=499_999_999`) are strictly less than Unix timestamps (`500_000_000..=0x8000_0000`), so `cmp::max(Some(height), Some(time))` always keeps `Some(time)` and drops `height`.
   - `Ord for RelLockTime` (`src/primitives/relative_locktime.rs:90-96`) likewise compares raw `to_consensus_u32()` integers. Canonical block heights (`1..=0x0000_ffff`) are strictly less than canonical 512-second time intervals (`0x0040_0001..=0x0040_ffff`, bit 22 set), so `cmp::max(Some(height), Some(time))` drops canonical `height`. Conversely, if a height CSV sets any reserved bit in `23..30` (e.g., `0x0080_000a`), `Ord` ranks it above `0x0040_0001`, and `From<RelLockTime> for relative::LockTime` (`L80-84`, masking `0x0040_ffff`) turns it into `Blocks(10)`, silently dropping `Time(1)` instead.

3. **Reachability through standard public APIs**:
   - **Descriptor parsing skips `sanity_check`:** Whereas `Miniscript::from_str` runs `ExtParams::sane()` (enforcing `TimelockInfo::contains_combination` in `src/miniscript/types/extra_props.rs:77-105`), `Descriptor::from_str` (`src/descriptor/mod.rs:1000-1018`) routes `wsh(...)` to `Wsh::from_tree` (`src/descriptor/segwitv0.rs:238-248`), which calls `Miniscript::from_tree` and `Segwitv0::top_level_checks` without calling `sanity_check()`. `Descriptor::plan` and `Descriptor::plan_mall` (`src/descriptor/mod.rs:547-613`) then call `plan_satisfaction` / `plan_satisfaction_mall` directly without checking `contains_combination`.
   - **Built-in tuple `Satisfier` satisfies both units simultaneously:** `src/miniscript/satisfy.rs:130-152` implements `Satisfier<Pk>` for `Sequence`, `RelLockTime`, `relative::LockTime`, and `absolute::LockTime`. `impl_tuple_satisfier!` (`src/miniscript/satisfy.rs:592-622`) OR-combines `check_older` and `check_after` across tuple elements, and `src/plan.rs:143-212` provides a blanket `impl<T: Satisfier<Pk>, Pk> AssetProvider<Pk> for T`. Passing `(sig_map, absolute::LockTime::from_height(100), absolute::LockTime::from_time(500_000_000))` or `(sig_map, Sequence::from_height(10), Sequence::from_512_second_intervals(1))` causes both height and time leaves to return `Witness::empty()` with `Some(t)`.
   - **Honest scope boundary:** `plan::Assets` (`src/plan.rs:528-530, 629-643`) stores only one `Option<absolute::LockTime>` and one `Option<relative::LockTime>`, so callers using `plan::Assets` alone cannot satisfy both units simultaneously.

### Concrete failure cases verified by clean-room Python scripts

Two independent clean-room `python3 -I` scripts modeled `Satisfaction::concatenate_rev`, `Ord` for `AbsLockTime`/`RelLockTime`, `From<RelLockTime> for relative::LockTime`, `witness_size`, and Bitcoin Core's consensus rules (`bitcoin-dev/src/script/interpreter.cpp:669-705, 1980-2051`):

1. **CLTV mixed-unit height drop (`AndV`):**
   - Descriptor: `wsh(and_v(v:pk(K),and_v(v:after(100),after(500000000))))`
   - `concatenate_rev` evaluates `cmp::max(Some(100), Some(500_000_000)) = Some(500_000_000)` with `Witness::Stack([sig])`.
   - `Descriptor::plan` returns `Ok(Plan)` with `absolute_timelock = Some(Time(500_000_000))`. Any transaction with `nLockTime = 500_000_000` fails BIP 65 `CheckLockTime(100)` (`interpreter.cpp:1989-1993`, `SCRIPT_ERR_UNSATISFIED_LOCKTIME`).

2. **CSV canonical height drop and reserved-bit time drop (`AndV`):**
   - Canonical descriptor: `wsh(and_v(v:pk(K),and_v(v:older(10),older(4194305))))` (`10` = `Blocks(10)`, `0x0040_0001` = `Time(1)`). `cmp::max` emits `Some(0x0040_0001)` -> `Plan.relative_timelock = Some(Time(1))`, failing BIP 112 `CheckSequence(10)` (`interpreter.cpp:2048-2051`).
   - Reserved-bit descriptor: `wsh(and_v(v:pk(K),and_v(v:older(8388618),older(4194305))))` (`0x0080_000a` masks to `Blocks(10)`). `cmp::max` emits `Some(0x0080_000a)` -> `Plan.relative_timelock = Some(Blocks(10))`, dropping `Time(1)` and failing BIP 112 `CheckSequence(0x0040_0001)`.

3. **Disjunction branch inversion (`OrI`):**
   - Descriptor: `wsh(or_i(and_v(v:pk(A),and_v(v:after(100),after(500000000))),and_v(v:pk(B),and_v(v:pk(C),after(500000000)))))`
   - Because `concatenate_rev` produces `Witness::Stack([sig_A, 0x01])` (`witness_size = 1 + 2 + 73 = 76` B for 72-byte ECDSA; `68` B under Tapscript with 64-byte Schnorr) instead of `Witness::Impossible`, `Satisfaction::minimum` (`src/miniscript/satisfy.rs:1219-1227`) picks the unspendable left branch (`76` B) over the valid spendable right branch (`Witness::Stack([sig_C, sig_B, empty])`, `1 + 1 + 73 + 73 = 148` B; `132` B under Tapscript).
