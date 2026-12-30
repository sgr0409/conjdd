"""Final scientific and language corrections after evidence selection; no experiments."""
from pathlib import Path
import re
A=Path(__file__).resolve().parents[1]/'ieee-access'
changes={
 'principal-findings.tex': {
  'Initial reconstruction and successful reduction are distinct outcomes; reference edits require a supported bridge.':'Initial reconstruction and successful reduction are distinct outcomes; original-source claims from reference edits require a supported bridge.',
 },
 'results-core.tex': {
  'The Pair-K baseline retains 9/48 requested selections, showing why the occurrence requirement must be checked explicitly rather than inferred from a retained disagreement.':'Pair-K uses the same recursive pair prepass, token/byte search, parsing-and-sentinel predicate and recognized-key-span guard as Pair-source, but omits the selected-occurrence and strict association/parent callback. It retains 9/48 requested selections. Thus the control measures evidence lost without that callback; the 48-task panel tests contract enforcement and portability, while the upstream panels separately test differential regressions.',
  'and independent certificate replay.':'and certificate replay outside the reduction search schedule.',

  'All methods retain the requested selections on all 48 tasks; byte-finishing configurations additionally receive independently replayed single-byte certificates.':'All methods retain the requested selections on all 48 tasks. This checks enforcement of an explicit requirement and its portability across search strategies; byte-finishing configurations also receive replayed single-byte certificates.',
  'The result separates an improvement in initial reconstruction from a gain in reduction quality.':'The union count describes inputs on which reduction can start, not inputs that become smaller. The three additional inputs improve initial reconstruction but not reduction quality.',
  'The census contains 1,350 source/operation pairs':'Unlike the controlled tasks, this census checks observations specified by upstream tests rather than by the preservation contract. It therefore tests whether disagreement alone retains evidence relevant to an existing regression. The census contains 1,350 source/operation pairs',
  'Further checks cover 44 final tree neighbors, 79 generated neighbors, corrupted identities/traces and unsafe caching.':'Further checks cover 44 final tree neighbors, 79 generated neighbors, corrupted identities/traces and unsafe caching. Tree replay is independent of the search schedule but shares the neighborhood generator.',
 },
 'supporting-methods.tex': {
  'This supplement supplies the proofs and protocols needed to interpret and replay those panels.':'',
  'The principal panels test source fidelity, occurrence portability, upstream witnesses/assertions, representation applicability, method-independent diagnostic signals, local certificates and bounded cost.':'This supplement supplies extended proofs and protocols for the principal panels. The 48 occurrence tasks test parsing with a BUG sentinel, not differential failures.',
  'scripts/reproduce_ieee_revision6.py':'scripts/reproduce.py',
  'scripts/verify_revision6.py':'scripts/verify_reduction_certificates.py',
  'The 96 bridge cases and 720 consumer-type checks are finite empirical validations, not proofs over all inputs or renderers.':'The 96 bridge cases and 720 consumer-type checks validate these conditions on the measured inputs and renderers.',
  'A source bridge is needed for original-source claims from reference identities; reference-only reduction and direct offset witnesses have their own identities.':'A source bridge is needed when reference identities support claims about the original source. Reference-only reduction and direct byte-offset witnesses do not require that bridge.',
  'Independent byte verification is part of the end-to-end timing, so its time is not an additional additive cost.':'Byte verification is included in the end-to-end timing and must not be added to it again.',
  'Base-budget scalability memory and independent verification time on completed cases.':'Base-budget scalability memory and final-neighborhood replay time on completed cases.',
  'The optional path cap bounds the observation, not its causal precision.':'The optional path cap limits how many differing paths are recorded; increasing it does not establish causal precision.',
  'Across 4,491 initial outcomes':'Across 4,491 input/policy classifications',
 },
}
for name,pairs in changes.items():
 p=A/name;t=p.read_text()
 for old,new in pairs.items():
  if old not in t and new not in t: raise ValueError((name,old))
  t=t.replace(old,new)
 t=re.sub(r'\n{3,}','\n\n',t)
 p.write_text(t)
