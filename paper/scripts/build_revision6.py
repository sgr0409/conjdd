"""Generate new main/secondary evidence from frozen revision6 records."""
from pathlib import Path
import os,json
D=Path(__file__).resolve().parents[1];A=D/'ieee-access';R=Path(os.environ.get('CONJDD_SOFTWARE',str(D.parents[1]/'conjdd')));s=json.loads((R/'benchmarks/revision6/summary.json').read_text())
def write(name,text): (A/name).write_text(text+'\n')
write('revision6-rq1.tex',r'''\subsubsection{Minimal provenance control and witness selection}
A standalone 32-line, standard-library complement-ddmin control carries original offsets and checks the requested interval. On 24 short predicate/requirement tasks it produces exactly the framework's outputs; independent replay validates all local neighborhoods. This negative control shows that byte-origin acceptance is inexpensive to implement and is not an exclusive framework capability. The additional implemented services are checked representation bridges, explicit unsupported scopes, reusable final-state replay and interchangeable producers. We do not measure developer implementation effort or claim that these services reduce human errors.

A source interval must be relevant to the task. In three designed negative controls, retaining an unrelated first field preserves its bytes but loses a separately specified trigger assertion; a direct assertion guard retains that observation. Longer irrelevant payloads increase the retained size. These are counterexamples to a general source-implies-assertion claim, not additional discovered defects. In the upstream census, source outputs exceed direct-assertion outputs by a median of 1 byte. Removing the dominant schema project leaves four operation pairs: partition-only retains one assertion, whereas source and direct-assertion guards retain four. The supplied per-project results expose this concentration. There is still no developer study or evidence of faster component diagnosis.
''')
a=s['applicability'];text=r'''\subsubsection{Format-specific applicability and observed features}
Table~\ref{tab:format-applicability} separates contract availability from successful shrinking. Native-parser/CST inspection records overlapping source features: there are 12/15/28 error CSTs in JSON/YAML/TOML, respectively; five YAML inputs contain alias events. No duplicate mapping keys are detected in the supported decoded source scans of this fixed disagreement cohort. Native decoding fails on 18 JSON, 72 YAML and 34 TOML inputs; those counts depend on the chosen decoder and do not imply that every consumer rejects. Numeric values occur in six, seven and one successfully decoded inputs. Feature co-occurrence does not establish which construct caused the disagreement or rendering failure. The earlier attempt-level status, partition and reference-tree analysis supplies the observable failure-stage evidence. General recovery for aliases, malformed trees and rejected native representations remains unsupported.
\begin{table}[t]\centering\small
\caption{Initial applicability under the same unlimited reason/reference guard; counts are not counts of smaller outputs. Anchored rendering supports JSON only.}
\label{tab:format-applicability}
\begin{tabular}{@{}lrrrr@{}}\toprule Format & Inputs & Original & Expanded & Anchored\\\midrule
'''
for fmt in ['json','yaml','toml']:
 v=a[fmt];text+=f"{fmt.upper()} & {v['n']} & {v['original_reason_applicable']} & {v['expanded_reason_applicable']} & {v['anchored_initial']}\\\\\n"
text+=r'''\bottomrule\end{tabular}\end{table}
The anchored producer shortens five of its 14 supported inputs, but none of the three inputs newly added to the union. The expanded grid's extra discovery work therefore must not be justified by initial reconstruction alone. Use typed tree operations only when their identity/edit scope is required and a checked representation is available; a smaller source-only witness remains a valid reason to prefer CST reduction.
''';write('revision6-rq2.tex',text)
text=r'''\subsubsection{Method-independent mutation validation}
We freeze all single-byte and adjacent-two-byte deletions plus 96 seeded random masks per original, then deduplicate before any consumer call. The resulting 459 candidates cover four previously documented TOMLKit/MarkupSafe triggers in two projects. They are held out from reducer-output selection, not new independent defects. Documented trigger observations label 441 candidates; 18 remain unknown. Three originals compare accepting consumers; one exercises an old rejection versus fixed acceptance. The artifact separates those strata and every mechanism.

Python line-coverage fingerprints cover pinned package files, excluding native-extension execution. Table~\ref{tab:mutation-signals} evaluates retained documented witnesses, not unrestricted causal equivalence. Coverage and the combined guard remove the two observed false positives but reject many retained witnesses. The additional signal is therefore a configurable trade-off, not a general fix. Hierarchical resampling uses project, then mechanism, then candidate; with only two projects/four mechanisms, the intervals describe this mutation cohort and cannot establish defect-population accuracy.
\begin{table}[t]\centering\small
\caption{Method-independent candidates: 131 positive/310 negative witness labels; 18 unknowns excluded from each matrix. Coverage is package-level Python line coverage.}
\label{tab:mutation-signals}
\begin{tabular}{@{}lrrrrrr@{}}\toprule Signal & TP & FP & TN & FN & Precision & Recall\\\midrule
'''
for m,v in s['mechanisms']['signals'].items():text+=f"{m.capitalize()} & {v['TP']} & {v['FP']} & {v['TN']} & {v['FN']} & {v['precision']:.3f} & {v['recall']:.3f}\\\\\n"
text+=r'''\bottomrule\end{tabular}\end{table}
Specificity, false-positive/negative rates, mechanism-level results, hierarchical intervals and leave-one-project-out sensitivity are in Supplementary Methods and the artifact. Repeated observations alone cannot validate unstable consumers: an opt-in path checks uncached repeated Booleans and fixed caller context, aborts on detected changes/timeouts/resource failures, and never issues a deterministic certificate. In 24 nonzero-flip synthetic runs, the unchecked path returns 14 purported certificates, each contradicted by a fresh 50-observation check. The repeated path returns no deterministic certificates. Undetected or adversarial nondeterminism remains possible; the original certifier's deterministic-context assumption is not removed.
''';write('revision6-rq3.tex',text)
write('revision6-rq4.tex',r'''\subsubsection{Published cores, local optima and conservative preflight}
The authors' ProbDD core, mechanically translated from Python 2 syntax, retains the same requested occurrence on all 48 nested tasks; its shared remaining-budget byte finish is independently replayed on all 48 outputs. This is distinct from the earlier independent probability-model ablation. Original-offset history/inference remains enabled, and no byte-only cache of fidelity is added. The path/type tool panel now has 14 designed cases, including ten existing scalability carriers. Actual Perses and the original GTR core both return valid outputs on all 14. GTR uses a new JSON-tree adapter with all transformations permitted, not its trained grammar models or original front ends. Different reachable text spaces, internal caching and external process boundaries prevent a universal size/speed ranking; complete caps and per-tool quality remain in Supplementary Methods.

For short inputs, exhaustive evaluation covers 32,640 task/state combinations across 24 predicate/requirement tasks. All independently checked local outputs are irreducible under single-byte deletion, but only eight equal the global optimum; the maximum additive gap is 11 bytes. Simultaneous deletions and nonmonotonic predicates explain the gap. Certificates identify the actual output and origins, not another best-seen state. Search and independent verification time are recorded separately.

A fixed requirement-driven preflight chooses CST-K for signature-only tasks, an explicit interval constraint for a valid witness, a strict source audit for supported clean structure, or a validated anchored bridge for typed-reference requests; otherwise it abstains. On 36 newly generated tasks (12 inputs, three requirements), it verifies 29 requested contracts and abstains on seven, without silently weakening a requirement. Always-CST-K verifies 23 and violates 13; always-strict verifies 15 and abstains on 21. A canonical-only tree/CST control verifies 15, violates five and leaves 16 source contracts unverified. These are constructed holdout tasks, not an independently validated diagnosis/selection policy; the canonical-only control is not the historical multi-profile Hybrid. Selection avoids its 24 discovery probes, but no learned runtime or human-effort advantage is established.

Timeout-aware restricted times charge the five-second limit to every killed process, alongside completion rates by size. No best search state can be recovered from those historical hard-killed workers; only their original valid input remains available. New opt-in cooperative deadlines can return the smallest observed admissible state without transferring a certificate, but are checked only at oracle boundaries and cannot enforce a hard time limit inside a parser. Seventy-two instrumented fresh runs compare lists, packed offsets and immutable interval traces. All returned states satisfy their declared checks. Trace-only allocations fall sharply, yet median whole-process RSS does not improve and instrumented medians are slower for packed/interval traces. The original-type cache and streaming results are retained; no general memory/speed benefit is inferred from compact trace payloads.
''')
# Detailed secondary evidence and complete cohort/configuration maps.
t=r'''\section{Cohort and configuration map}
The following units overlap and must not be summed into a bug count. The primary conformance inputs, historical regression origins and normalization-policy cases are reused across matched configurations. The assertion census overlaps the documented project releases. The new tool panel reuses controlled/scalability inputs, and mutation candidates derive from previously documented triggers.
\begin{table}[htbp]\centering\small
\caption{Principal evidence units and roles. Counts of mutations, contexts, contracts and repeats are not independent defects.}
\begin{tabular}{@{}lp{.40\textwidth}p{.32\textwidth}@{}}\toprule Panel & Unit / provenance & Role\\\midrule
Primary & 180 disagreements from 1,497 public cases & Matched reducers, applicability, policy sensitivity\\
Source controls & 96 fixtures and 48 occurrence tasks & Designed associations and repeated source origins\\
Documented panels & 13 project-specific mechanisms in five target projects & Release-specific trigger observations; repeated contexts overlap\\
Assertion census & 1,350 operation pairs; 26 eligible pairs / 24 distinct inputs & Three projects; no new causal diagnoses inferred\\
Scalability & 41 carriers, 798 runs; 246 runs per optimization study & Generated/injected tasks, not natural production failures\\
Minimal/exhaustive & 24 predicate/requirement tasks on four short byte strings & All task subsequences; local/global gap\\
Selection & 36 requirements on 12 new generated inputs & Prior-revision holdout; not independent defect holdout\\
Mutation validation & 459 candidates from four known triggers / two projects & Method-independent candidates; not new defects\\
Added path tools & 14 reused fixtures/carriers & Actual published cores, unique-path byte contract\\\bottomrule\end{tabular}\end{table}
\begin{table}[htbp]\centering\small
\caption{Configuration names and scope. Every mode additionally checks its declared observable predicate.}
\begin{tabular}{@{}lp{.70\textwidth}@{}}\toprule Configuration & Producer and extra fidelity obligation\\\midrule
Flat-K / Flat-KR & Byte deletion plus key vocabulary / exact renderer-image restriction\\
Token / CST-K & Token/byte deletion without / with recognized-key-span and vocabulary checks\\
Source-interval & Deletion trace plus explicitly selected complete original byte interval\\
Strict-source & Supported clean CST, source association, mapping parent and scalar audit\\
Tree / HDD-RS & Reference UID/edge operators / independent level schedule with matched renderer/scalars\\
Hybrid / Guarded & Tree-first then CST fallback / additional diagnostic/path proxy\\
Anchored-tree & JSON UID bridge and source-lexeme reuse; explicit unsupported-state abstention\\
Pair-source & Recursive pair deletion plus the selected occurrence/value source contract\\
Picireny-source(+bytes) & Published HDD core, lossless adapter, same callback; optional remaining-budget byte finish\\
Official ProbDD(+bytes) & Authors' mechanically ported core over original offsets; same occurrence callback and byte finish\\
Perses / GTR path & Published release / original core with new adapter; unique path/type byte predicate, no duplicate-origin promise\\
Repeated observation & Uncached repeated predicate checks; no deterministic certificate\\\bottomrule\end{tabular}\end{table}
\section{Minimal control, exhaustive checks and unsupported assumptions}
The 32-line control is not a miniature implementation of all framework features: it supports only original-offset deletion, a callback and request/attempt limits. All 24 byte results agree with the framework. This establishes feasibility of a simple competing producer, not reduced developer effort from using conjdd. The reusable verifier checks source reconstruction and enumerates single deletions independently of either search. The complete finite predicate truth tables and original sources are supplied, so a separate verifier recomputes global optima without importing the search or its neighborhood generator. The certificate comparison includes empty neighbors. No global tree-edit optimum is claimed.

A valid deletion trace is insufficient for semantic association (a numeric spelling can change type); reference UIDs are insufficient for source occurrence (decoding merges duplicates); source identity is insufficient for assertion preservation (an irrelevant witness survives); local irreducibility is insufficient for global minimality (simultaneous removals succeed); repeated identical observations are insufficient for determinism (later outcomes may change). These executable counterexamples identify why the assumptions matter. A cap or incomplete replay cannot certify irreducibility, and a certificate cannot move to another output/trace.
\section{Method-independent diagnostic validation details}
Matrices in the main article use known documented trigger-witness labels; 18 unclassified candidates remain excluded. Agreement with all controls establishes absence of the original discrepancy, not a diagnosed alternative defect. Positive labels use opening-CRLF, empty-table or third-release markup observations, independently of which reducer would select a candidate. Specificity and error rates are complements on this fixed labeled mutation universe.
\begin{table}[htbp]\centering\small
\caption{Diagnostic metrics on known mutation labels. Hierarchical recall intervals resample project, then mechanism, then candidate; only two projects/four mechanisms are available.}
\begin{tabular}{@{}lrrrrl@{}}\toprule Signal & Specificity & FPR & FNR & Recall & Hierarchical interval\\\midrule
'''
for m,v in s['mechanisms']['signals'].items():
 ci=v['hierarchical_recall_interval95'];t+=f"{m.capitalize()} & {v['specificity']:.3f} & {v['false_positive_rate']:.3f} & {v['false_negative_rate']:.3f} & {v['recall']:.3f} & [{ci[0]:.3f},{ci[1]:.3f}]\\\\\n"
t+=r'''\bottomrule\end{tabular}\end{table}
Failure-site equality adds no distinction on this cohort beyond the class/path guard. Successful discrepancies have no exception site; coverage adds information but also rejects retained original triggers. The artifact separates each mechanism, acceptance/rejection originals and leave-one-project-out results. These observations are conditional, not estimates of arbitrary software-mechanism precision. The new cases do not increase the independent-defect or project count.
\section{Published-core path/type results}
All five methods use the common sentinel/path/native-type predicate and a 256-request limit, with only the remaining budget available for byte finishing. No added byte-outcome cache is used. GTR retains its built-in configuration caches; ProbDD retains its original-offset history/inference, and Perses query/edit/pass caches are disabled. Those internal policies are not fully matched. Native YAML is the common consumer; GTR serializes its JSON tree into YAML-compatible JSON, whereas Perses uses Jackson YAML. Reachable renderings differ. Times include external process startup where present; they cannot isolate algorithm efficiency. Comparable per-tool process-tree memory was not collected in this panel.
\begin{table}[htbp]\centering\small
\caption{Fourteen controlled/carrier tasks under the path/type contract, not the occurrence contract. Medians are descriptive; no cross-process algorithm-speed ranking is supported.}
\begin{tabular}{@{}lrrrrr@{}}\toprule Tool & Valid & Capped & Median bytes & Median s & Byte certificates\\\midrule
'''
for m,v in s['path_tools']['methods'].items():t+=f"{m} & {v['valid']} & {v['capped']} & {v['median_bytes']:g} & {v['median_seconds']:.3f} & {v['byte_certified']}\\\\\n"
t+=r'''\bottomrule\end{tabular}\end{table}
The official ProbDD occurrence panel is separate: 48/48 outputs satisfy the same strict selected-occurrence callback and receive independently replayed remaining-budget byte certificates. Its Python 2 code receives only a recorded mechanical syntax conversion; it is not called an unmodified Python 3 release or the full original compiler benchmark toolchain.
\section{Timeout-aware cost, instrumentation and trace representation}
Table~\ref{tab:timeout-aware} charges each hard timeout the five-second observation limit, rather than omitting it from runtime summaries. The restricted mean is the mean observed process time truncated at five seconds, not the uncensored time to finish or to certify. It uses the parent process timer, including process startup, where recorded. Abstentions are reported separately and excluded from that time summary. A returned budget-capped valid state is process-complete but not certified.
\begin{table}[htbp]\centering\scriptsize
\caption{Base-budget process results by input-size stratum. Each entry is applicable completed / attempts; timeout count; restricted mean seconds (excluding abstentions).}
\label{tab:timeout-aware}
\begin{tabular}{@{}lrrrr@{}}\toprule Mode & $<2$ KiB & 2--32 KiB & 32--256 KiB & $\ge256$ KiB\\\midrule
'''
for m,groups in s['timeout_aware'].items():
 vals=[]
 for v in groups.values():vals.append(f"{v['applicable_completed']}/{v['n']}; {v['timeouts']}; {v['restricted_mean_seconds']:.3f}" if v['restricted_mean_seconds'] is not None else f"{v['applicable_completed']}/{v['n']}; {v['timeouts']}; N/A")
 t+=m+' & '+' & '.join(vals)+r'\\'+'\n'
t+=r'''\bottomrule\end{tabular}\end{table}
No intermediate best state was recorded before a hard-killed historical process. Returning the original preflight-valid input is possible, but calling it the best observed search result would be unsupported. The new opt-in cooperative API retains smaller observed admissible states on interruption, with no certificate transfer. The 0.1-second cooperative profiling trials are not a matched replacement for the historical five-second hard-kill protocol.

Seventy-two fresh processes instrument candidate materialization, source-fidelity work, predicate time and the final byte pass. The final pass overlaps those component counters and must not be added to them. Setup and Python traced-allocation peaks are separate; cProfile/tracemalloc overhead is included, so these are bottleneck observations, not normal production latency. Interval traces represent contiguous original offsets with immutable endpoints; they do not compact the CST, caches or consumer processes. Reference-tree structural sharing and fully incremental association auditing are not established optimizations.
\begin{table}[htbp]\centering\small
\caption{Instrumented trace trials: 24 runs per representation, same designed format/size/contract grid. Deadlines can alter request counts; exact no-deadline decision equivalence is checked separately. RSS is whole fresh Python-process high-water memory.}
\begin{tabular}{@{}lrrrr@{}}\toprule Trace & Valid / fidelity & Median RSS MiB & Median s & Capped\\\midrule
'''
for m,v in s['profiles']['methods'].items():t+=f"{m.capitalize()} & {v['valid']}/{v['fidelity']} & {v['median_rss_bytes']/1048576:.2f} & {v['median_instrumented_seconds']:.3f} & {v['capped']}\\\\\n"
t+=r'''\bottomrule\end{tabular}\end{table}
All outputs satisfy their declared checks. Packed and interval representations do not improve the observed median whole-process RSS; their instrumented medians are slower. Trace-only allocation reductions therefore do not establish a whole-program memory gain. The earlier safe original-type cache and negative streaming results remain separate experiments.
\section{Malformed-input status, policy selection and reproduction boundary}
Of 180 CST-K outputs, only 44 have recognized mapping keys; 136 mapping-key checks are empty, and only 29 pairs have recognized output keys with both CSTs clean. Empty recognized units are not reported as non-vacuous semantic preservation. The new adversarial set covers malformed nesting, duplicate/truncated fields, ambiguous adjacent tokens, an alias and a scalar root. Property reports distinguish verified, violated, unverified and not-applicable units. The strict selector rejects unsupported requested association contracts. A source byte witness remains meaningful without a complete semantic parse, but only for that interval. No alternative grammar/recovery engine has been validated, and recovery-node correspondence does not establish semantic ownership.

Choose normalization from the intended observation before reducer selection. Wire-strict distinguishes numeric tags/bits; semantic normalization can equate integral floats and integers; relaxed normalization can erase native key types. The executable examples also show tuple/list information already erased by the wire model and signed-zero distinctions erased by numeric normalization. No policy reconstructs collapsed duplicate occurrences or unsupported graphs. Unexpected exceptions, timeouts, exhaustion and canonicalization failure remain explicit statuses. The 391/218/213 policy counts are not confirmed defect counts, and comparative rankings under every policy have not been established by a newly matched full reducer panel.

The artifact includes a digest-pinned Python container recipe and pinned distribution checksums. The Linux ARM64 image builds and runs the recorded-evidence reanalysis and fresh Python replay offline under two CPU cores and a 1\,GiB memory limit, after rebuilding native regression targets for that platform. Recorded Python coverage can differ with native-extension builds; no such difference occurs in this replay. The full Node/Ruby/Java experiments are separate from this container check. Extracted-source reanalysis is also tested on the host. The single command and per-table/figure generator are in the artifact README. A public archival identifier and a controlled developer study remain outstanding.
''';write('revision6-secondary.tex',t)
# Consolidate the superseded four-case tool description; full raw records remain.
p=A/'revision5-rq4.tex'
import re
content=p.read_text()
content=re.sub(r'\\subsubsection\{Additional actual-tool comparison\}.*?(?=\\subsubsection\{Bounded scalability)', '', content, flags=re.S)
p.write_text(content)
print('Generated revision6 main and secondary evidence')
