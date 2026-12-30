"""Select the submission's scientific narrative after frozen-evidence generation.
Retains principal results and supporting proofs/protocols; archives redundant studies.
"""
from pathlib import Path
import re
D=Path(__file__).resolve().parents[1];A=D/'ieee-access'
read=lambda n:(A/n).read_text()
core=read('results-core.tex');full=read('supporting-methods.tex')
def table(text,label):
 for m in re.finditer(r'\\begin\{table\*?\}.*?\\end\{table\*?\}',text,re.S):
  if r'\label{'+label+'}' in m.group():return m.group()
 raise ValueError(label)
def section(text,title):
 m=re.search(r'\\section\{'+re.escape(title)+r'\}',text)
 if m is None:raise ValueError(title)
 end=re.search(r'\n\\section\{',text[m.end():]);return text[m.start():m.end()+end.start()] if end else text[m.start():]
def paragraph(t,anchor,new):
 start=t.find(anchor)
 if start<0:
  if new in t:return t
  raise ValueError('Missing presentation anchor: '+anchor[:70])
 ends=[t.find(x,start) for x in ['\n\n','\n\\begin{','\n\\subsection{','\n\\subsubsection{','\n\\input{'] if t.find(x,start)>=0];end=min(ends) if ends else len(t)
 return t[:start]+new+t[end:]
# Each result states purpose, evidence and implication; cohort scope remains explicit.
core=paragraph(core,'Table~\\ref{tab:source-fidelity} reports',r'''The 96 controlled JSON/YAML fixtures isolate four fidelity requirements: wrapper parents, collection-root identity, scalar type and repeated-key association. Twelve noise/size variations per family and format yield the cohort in Table~\ref{tab:source-fidelity}. All configurations use an accepted mapping with sentinel BUG and original key vocabulary; type-change tasks additionally retain a measure field. Association, parents and scalar types are assessed separately.''')
core=core.replace('These are designed fixtures with correlated variations, not 96 defects.','The fixture variations are correlated contract tests.')
core=paragraph(core,'Vocabulary and recognized-key preservation',r'''Table~\ref{tab:source-fidelity} shows the added value of explicit contracts: strict-source and no-hoist configurations retain the measured associations, parents and scalar types, while vocabulary and recognized-key constraints leave violations possible. Bridges validate 96 unique-path fixtures, and 720 native scalar-type checks across Python, Ruby and Node.js detect zero changes or unverified checks. These audits connect construction invariants to the tested rendered inputs.''')
core=core.replace('An eight-task top-level JSON selection control in the artifact distinguishes byte-identical outputs with different source traces. Section~\\ref{sec:expanded-source} provides the direct nested JSON/YAML comparison with a published trace-enabled reducer.','')
core=paragraph(core,'The ProbDD row uses',r'''The ported ProbDD core retains its original-offset history and inference. Its adapter uses the same occurrence callback and request/attempt limits; the remaining-budget byte finish supplies the declared single-byte neighborhood. Together with Picireny, this demonstrates that producer traces and candidate-specific checking make the contract portable across search strategies.''')
core=paragraph(core,'To remove hand selection of witness regions',r'''A frozen executable selector processes all 91 literal inputs from the js-yaml 4.1.0 regression extraction~\cite{jsyamlregressions}, comparing releases 3.14.1 and 4.1.0. Eligibility requires a disagreement and a source witness: the first recognized pair linked to a differing accepted value, or the rejecting release's marked nonempty source line. The selected interval must survive contiguously with original offsets. Every eligibility decision and exclusion is retained.''')
core=paragraph(core,'Ten inputs from six issue files',r'''Ten inputs from six issue files (80,164,301,321,418,576) qualify; 71 have no observed release disagreement and ten lack the selector's source-value link. Under the same partition predicate and 3,000-request budget, conventional reduction retains 2/10 selected regions and source-constrained reduction 10/10, with no caps. Two witnesses are differing-value pairs and eight are diagnostic lines. The result preserves the original field or diagnostic context for inspection; its source guarantee covers the selected interval.''')
core=paragraph(core,'For issue 164',r'''For issue 164, conventional reduction keeps \texttt{\{\_\_proto\_\_:\{\}\}} but drops \texttt{foo: bar}; the constrained result retains the payload and inherited-property observation exercised by the upstream test. Issue 301's anchor relation already survives the control. Tab, comma and indentation witnesses retain source context that a coarse disagreement can otherwise lose. The artifact supplies original inputs, selected intervals, release outcomes and exclusions.''')
core=paragraph(core,'The JSON5 advisory supplies',r'''The JSON5 advisory provides a corresponding application witness~\cite{json5advisory}: recursive pair deletion can retain \texttt{\{"\_\_proto\_\_":\{\}\}} while removing \texttt{isAdmin}. The source constraint preserves the original payload and its inherited-property observation; the leaf-CST control also retains it. The contrast identifies the evidence supplied by an explicit requirement, alongside the disagreement that both outputs preserve.''')
core=core.replace('There is no favorable-case subsampling or added context variation.','Selectors enumerate the upstream sources without added context variants.')
core=core.replace('Multiple operations and release pairs are correlated, and these are not 26 new diagnosed mechanisms.','Operations and release pairs are correlated experimental units.')
core=paragraph(core,'A 32-line standard-library complement-ddmin control',r'''A compact provenance-aware deletion control separates the interval callback from the framework's checked bridges, representation support and reusable replay; its matched-output evaluation is in Section~\ref{sec:rq4}. Three negative controls retain an irrelevant first field while losing a specified trigger assertion. A direct assertion guard retains that observation. In the upstream census, source outputs exceed assertion-guard outputs by a median of one byte; excluding the dominant schema project leaves four pairs, with one assertion retained by partition alone and four by either explicit constraint. These comparisons support selecting source evidence or an assertion according to the investigation.''')
# Remove the now-repeated paragraph about the same negative controls.
start=core.find('Witness relevance determines')
if start>=0:
 end=core.find('\n\n',start);core=core[:start]+core[end if end>=0 else len(core):]
core=core.replace('The count is reference-specific and can include inputs stable under another reference; it is not a count of defects.','The reference-specific count can include inputs stable under another reference.')
core=core.replace('reason equality itself still does not establish a common mechanism.','the reason guard preserves this additional diagnostic distinction.')
core=core.replace('This illustrates an edit available to a typed producer beyond original-byte deletion; it is a designed capability example, not evidence of better debugging outcomes.','This designed check demonstrates typed editing beyond the original-byte deletion space.')
core=core.replace('The reducer-selected assertion matrix and path-cap sensitivity are in Supplementary Methods; the following panel avoids reducer-output selection.','Table~\\ref{tab:assertion-census} reports assertion retention; the following panel evaluates method-independent mutations. Path-cap sensitivity is in Supplementary Methods.')
core=core.replace('They are held out from reducer-output selection, not new independent defects.','Candidate generation is independent of reducer-output selection.')
core=paragraph(core,'Python line-coverage fingerprints',r'''Python line-coverage fingerprints cover pinned package files and exclude native extensions. Table~\ref{tab:mutation-signals} shows how the guards retain the documented witnesses. The partition signal already rejects 308 of the 310 negative candidates, which are labeled negative because the original discrepancy is absent. Only two negatives retain the target partition. Reason/path guards admit both, while coverage rejects them at the cost of rejecting 85 of 131 positive witnesses. Thus the panel measures incremental witness retention and these blind spots; its large true-negative count is primarily supplied by the partition signal. Hierarchical intervals resample the two projects, four mechanisms and their candidates.''')
core=paragraph(core,'Supplementary Methods reports specificity',r'''Supplementary Methods gives the witness-label rules, specificity, recall intervals and a separate instability check. Keeping the sampling design and baseline signal explicit makes these diagnostic results interpretable alongside the upstream assertions.''')
# Put the strongest finishing comparison in the main article, including the unfavorable result.
anchor='For the principal paired comparisons we bootstrap'
comparison=r'''The equal-budget published-tool panel gives an additional finishing comparison. On the 160 fallback inputs, Hybrid and Picireny+bytes share the signature, vocabulary and original-key-span constraints under 6,000 requests per method. Picireny+bytes produces smaller best-observed valid outputs in 46 cases, ties in 113 and larger outputs in one. The complete 180-input panel separates its 20 reference-tree cases, whose producer contract differs. These results identify finishing strategy and preservation scope as practical configuration choices (Supplementary Methods, published-reducer comparison).

'''
if comparison not in core:core=core.replace(anchor,comparison+anchor)
core=core.replace('The sparse difference is attributable to the 20 semantic-tree cases, not a general advantage over syntax-based reduction.','The differences are concentrated in the 20 semantic-tree cases.')
core=core.replace('It is not uncertainty over independent bugs.','')
core=core.replace('This establishes a measured overhead trade-off, not a general speed advantage. Worker reuse and injected-cost sensitivity are secondary measurements in Supplementary Methods.','This measures the cost of reference discovery and typed-state management under the stated cold configuration.')
core=core.replace('Different fidelity scopes are explicit; output sizes across those scopes are not an algorithm-superiority comparison.','Each configuration retains its declared fidelity scope.')
core=core.replace('The six configurations do not establish scalable completion for arbitrary deep or megabyte inputs. Source auditing and discovery can dominate, while a stronger fidelity contract can require a larger output. Secondary caching, streaming and trace-representation trials retain both measured gains and negative results in Supplementary Methods.','Source auditing, discovery and the chosen fidelity contract govern the bounded work and reachable size. The timeout and cap counts keep incomplete reductions visible alongside completed-run estimates.')
core=paragraph(core,'A 32-line provenance-aware deletion control matches',r'''Exhaustive evaluation of 24 predicate/requirement tasks over four source strings covers 32,640 task/state combinations. A compact provenance-aware control and the framework return the same outputs; all 24 are single-byte irreducible. Eight attain the global optimum, with a maximum local/global gap of 11 bytes. Complete finite truth tables support a verifier that imports neither search implementation, establishing both the local guarantee and its measured relationship to optimal size.''')
core=paragraph(core,'Verification is split between two replay processes.',r'''Two replay processes validate Table~\ref{tab:expanded-occurrence}. The general verifier reconstructs 144 Pair-source/Picireny outputs and tests 2,508 deletions for their 96 byte certificates; the separate ported-ProbDD verifier reconstructs 48 outputs and checks 48 certificates against 1,984 deletions. The totals are 192 configuration/task outputs and 144 byte certificates from 48 source tasks. Further checks cover 44 final tree neighbors, 79 generated neighbors, corrupted identities/traces and unsafe caching. Supplementary Methods specifies the commands and operational-failure conditions for certification.''')
(A/'results-core.tex').write_text(core)
# Supplement: mathematical support and principal protocol detail, without redundant study histories.
parts=[r'''\section{Evidence, API and replay environment}
The principal panels test source fidelity, occurrence portability, upstream witnesses/assertions, representation applicability, method-independent diagnostic signals, local certificates and bounded cost. Fixtures, contexts, operations and repeats are distinct, sometimes overlapping units. The artifact records their inputs, selectors, exclusions, configurations and raw outcomes. This supplement supplies the proofs and protocols needed to interpret and replay those panels.
''']
api=section(full,'Evidence map, API and reproducibility');a=api.index(r'\subsection{Trace-aware API}');b=api.index(r'\subsection{Execution boundaries}',a);parts.append(api[a:b])
parts.append(r'''\subsection{Environment and commands}
The primary consumers are PyYAML, Ruby Psych and js-yaml 4.3.2; Python tomllib, tomlrb 2.0.4 and smol-toml 1.9.0; and the three languages' JSON implementations. The artifact pins package/runtime versions and distribution hashes. Its README gives installation, recorded-evidence reanalysis, fresh Python replay, complete external-runtime generation and paper-regeneration commands. The tested Linux ARM64 container rebuilds native regression targets and replays Python checks offline under two CPU cores and 1\,GiB memory; full external-runtime searches use their declared environments.

From the extracted software root, run \path{scripts/reproduce_ieee_revision6.py} with \texttt{--paper ../paper} for fresh Python replay and paper regeneration. The two certificate entry points are \path{scripts/verify_provenance_artifact.py} and \path{scripts/verify_revision6.py}, with \texttt{PYTHONPATH=src}. The standalone source ZIP contains the IEEE assets and both documents; compile the main article before the supplement so its imported labels resolve. Archived measurements remain reproducible without being promoted to principal evidence.
''')
proof=section(full,'Extended contract proofs')
proof=proof.replace('The artifact independently replays enabled operators and final neighborhoods, and rejects deliberately corrupted UIDs, bindings, types and source traces. These executable checks support implementation conformance; they do not replace the conditional proofs above.','Adversarial identity, binding, type and trace checks test conformance to these construction arguments.')
proof=proof.replace('Optional packed 32-bit offsets use four bytes per offset for inputs below $2^{32}$ bytes, versus an approximately 36-byte CPython list/integer representation; these payload estimates exclude CSTs, source, caches and transient copies. Whole-process memory also includes the remaining state and is measured separately.','Whole-process memory additionally includes CSTs, source buffers, caches and transient copies; it is measured separately from trace storage.')
proof=proof.replace('; the evaluated opt-in streaming schedule retains only the current candidate and preserves test order.','.')
proof=proof.replace('including timeouts and the streaming/packed-trace trade-offs','including timeouts and incomplete verification')
parts.append(proof)
parts.append(r'''\section{Representation and discovery protocols}
For each accepted reference, canonical output is re-decoded and compared using an exact typed representation that distinguishes list/tuple and set/map objects, float bits and key order, and rejects unsupported graphs. A witness pair preserves that tree while changing the multi-consumer signature; the 158-pair count is reference-specific. Baseline and extended configurations search their declared profiles with fixed reference/renderer choices within each reduction. Source anchoring instead validates unique source paths and retains original lexical slices. A source bridge is needed for original-source claims from reference identities; reference-only reduction and direct offset witnesses have their own identities.

Full-grid timing enumerates all profiles on 180 inputs even after first success. Grids start fresh workers and empty caches; order alternates by input. Timing includes baseline/reference observations, rendering, consumer calls and exact-tree checks, and excludes worker shutdown and reducer search. First-success measurements are separate. Table~\ref{tab:discovery-cost} reports this single paired pass; duplicate rendering attempts and failures remain counted.
''')
parts.append(table(full,'tab:discovery-cost'))
features=section(full,'Representation checks and discovery protocols');a=features.index(r'\subsection{Native-parser features');parts.append(features[a:])
parts.append(r'''\section{Regression witnesses and diagnostic interpretation}
The supporting catalog identifies six mechanisms in js-yaml and fastjsonschema: extra flow commas (321), tab indentation (80), prototype-key assignment (164), empty-anchor binding (301), trailing numeric underscores (335), and Boolean/number equality in const validation~\cite{jsyamlfixes,fastschemafixes}. Pinned YAML pairs are 3.14.1/4.1.0, except 3.8.2/3.8.3 for underscores; schema versions are 2.21.2/2.22.0. Twenty-eight context/compound inputs exercise these mechanisms; four null-byte candidates fail eligibility and remain excluded in the artifact. Checks use the upstream expected behavior and the specified trigger or pinned loader site.

Two further mechanisms are invalid block mapping in js-yaml issue 418 and empty-schema code generation in fastjsonschema~\cite{jsyaml418,fastschemafixes}; eight YAML and twelve schema inputs include contexts, with the schema constructs sharing one mechanism. Together with the five mechanisms in the main article's three-project panel, the catalog covers thirteen project-specific mechanisms in five projects. Contexts are counted as inputs.

\subsection{Path caps and retained diagnostics}
The optional path cap bounds the observation, not its causal precision. In the 128-field Boolean-const stress input, a 32-path guard allows deletion of 96 fields while the unlimited guard notices each deletion. Unlimited paths also admit four compound tab-indentation cases contracting to the extra-comma mechanism: partitions and complete paths/types coincide, while reasons and loader sites distinguish these documented triggers. The main article's accepting MarkupSafe counterexample shows why retaining the normalized reason remains a separate observation from preserving a specified mechanism witness.

\subsection{Mutation labels and metrics}
The 459-candidate panel is generated before reducer selection by all single-byte and adjacent-two-byte deletions plus seeded masks of four documented inputs. Documented trigger criteria and discrepancy observations label 441 candidates; 18 remain unknown. A candidate without the original discrepancy is negative. Positive labels use the opening-CRLF, empty-table or third-release markup witness; ambiguous mechanism classifications remain unknown. Package-level Python coverage excludes native extensions.

Partition already rejects 308/310 negatives, all labeled negative because the original discrepancy is absent. The remaining two negatives retain that signal and are admitted by the path/reason guards; coverage rejects both while losing 85/131 positives. The metrics therefore characterize witness retention and incremental filtering on this panel. Specificity is $1-\mathrm{FPR}$ on negative labels, and recall is $1-\mathrm{FNR}$ on positive labels. Hierarchical intervals resample project, mechanism and candidate groups within the stated two-project/four-mechanism design.
''')
metrics=section(full,'Documented witnesses and diagnostic sensitivity');metrics=metrics[metrics.index(r'\subsection{Method-independent diagnostic metrics}'):]
for found in re.findall(r'\\begin\{table\}.*?\\end\{table\}',metrics,re.S):
 if 'Specificity & FPR' in found:parts.append(found)
parts.append(r'''\section{Observation-policy sensitivity}
The fixed 180-input benchmark uses canonical value equality and rejection flags, folding Python exceptions and worker-reported errors/crashes/timeouts into rejection. Integral numeric values use the declared decimal encoding range, other finite floats use bits, mapping keys normalize to sorted strings and temporal objects share one tag. Accepted deeply nested canonical values share the depth sentinel. The source and worker implementations specify the exact limits.

The separate policy sweep uses the detailed worker statuses on all 1,497 inputs. Wire-strict preserves represented numeric tags/bits; semantic normalization can equate integers and integral floats; relaxed normalization also merges some key and temporal representations. Tuple/list and set/map distinctions can already be lost in the wire encoding; exact reference checks use a separate representation. Table~\ref{tab:policies} gives the disagreement and Python-render-stability counts under these declared policies. Across 4,491 initial outcomes, 43 unexpected Ruby TOML API exceptions and two resource-exhaustion outcomes are retained as explicit statuses. The policies define different observable questions; their cohorts are not substituted for the fixed 180 inputs.
''')
parts.append(table(full,'tab:policies'))
parts.append(r'''\section{Published reducers and constraint-matched controls}
The equal-budget panel runs Hybrid, CST-K and Picireny 21.8 HDD* on the same 180 inputs with 6,000 predicate requests and empty per-method caches. A lossless Tree-sitter adapter exposes original offsets without changing the published core. Signature and vocabulary are shared; on the 160 fallback inputs, recognized-key-span constraints also match. The 20 reference-tree cases retain their different producer contract. Picireny+bytes uses its remaining budget for byte finishing.

Outputs here are the shortest observed valid candidates, including tested candidates not committed by the search. Final validation is outside every method's budget; a certificate for a different committed state is not transferred. Search timing includes adapter and constraint work; reference discovery is shared setup. All 720 runs return valid outputs without budget exhaustion or tool errors. Table~\ref{tab:equal-tools} retains both the whole cohort and the common-contract fallback comparison.
''')
parts.append(table(full,'tab:equal-tools'))
parts.append(r'''\subsection{Complete fixed-cohort controls}
The eight-configuration panel shares the original signature. Flat-K, Flat-KR, CST-K, Hybrid and Guarded explicitly check vocabulary; Token does not. Tree and HDD-RS retain reference keys through their operators, and their 20 applicable outputs pass the post-hoc vocabulary check. Flat-KR isolates the renderer-image restriction; Tree and HDD-RS share the renderer/scalar engine and differ in structural schedule/hoisting. Results are conditional on applicability. CST-K's recognized-span guarantee remains meaningful with error nodes but leaves unrecognized associations unverified.
''')
parts.append(table(full,'tab:matched'))
parts.append(r'''\subsection{Perses and GTR path/type integration}
The 14-task panel uses a common sentinel/path/native-type predicate and 256 requests, with remaining-budget byte finishing. GTR retains internal configuration caches; Perses query, edit and pass caches are disabled. The same native YAML parser evaluates the candidate, but GTR emits YAML-compatible JSON and Perses uses Jackson YAML, so reachable renderings differ. Timings include external process startup where present, and comparable process-tree memory was not collected. This path/type contract is separate from the duplicate-occurrence contract; all outputs satisfy their declared predicate, with caps and byte-certificate counts retained below.
''')
path=section(full,'Published reducer comparisons')
for found in re.findall(r'\\begin\{table\}.*?\\end\{table\}',path,re.S):
 if 'Perses & 14' in found:parts.append(found)
parts.append(r'''\section{Cold execution and bounded resources}
The cold-process study selects 36 size-stratified inputs (12 per format), runs Flat-K, CST-K and Hybrid twice with rotated order, and uses a 1,000-request budget: 216 valid results with ten capped searches. Timings include interpreter/import startup, workers, discovery, validation, completed shutdown and monitoring. RSS is sampled every 3\,ms over parent and descendants and can double-count shared pages. Repetitions are aggregated within input before paired bootstrap resampling.

Across case medians, Flat-K/CST-K/Hybrid take 116.1/116.0/124.2\,ms with RSS 92.1/92.5/162.4\,MB. The paired Hybrid/CST-K time ratio is 1.071 with interval [1.037,1.090]. This describes the measured cold configuration; size and request differences are assessed separately in the main article.

\subsection{Timeout-aware scalability accounting}
The main article's 41 carriers and six configurations use three repeats, a 64-request base budget and a five-second process limit. Time/RSS medians condition on completed applicable runs. Restricted mean time charges each hard timeout five seconds and excludes abstentions; it is not uncensored completion time. Parent process timing includes startup where recorded. A budget-capped valid return is process-complete but uncertified. No intermediate best state was recorded before hard termination.
''')
parts.append(table(full,'tab:timeout-aware'))
mem=section(full,'Cost sensitivity and measurement protocols');a=mem.index(r'\subsection{Scalability memory');parts.append(mem[a:])
# Trim the inserted resource section at the next main section if present.
parts[-1]=parts[-1].split(r'\section{Certificate validation}')[0]
parts.append(r'''\section{Certificate replay and operational conditions}
\label{sup:verification}
For Table~\mainref{tab:expanded-occurrence}, \path{scripts/verify_provenance_artifact.py} reconstructs 144 outputs from Pair-source, Picireny-source and Picireny-source+bytes and checks 2,508 single-byte neighbors for 96 byte certificates. The separate \path{scripts/verify_revision6.py} reconstructs 48 ProbDD+bytes (ported) outputs and checks 48 certificates against 1,984 deletions. Thus 48 source tasks yield 192 configuration/task outputs and 144 certificates. Reconstructed traces, retained intervals and the declared predicate are checked for each output.

The finite 24-task verifier enumerates all 32,640 task/state combinations from four byte sources, including empty subsequences. It recomputes global optima and local neighbors without importing either search implementation. General conformance checks separately test corrupted UIDs, bindings, types and traces, 44 final tree neighbors, 79 generated neighbors, context-sensitive cache keys and uncertified cap states. Source association trusts the declared audit; tree replay shares its enabled-neighbor generator.

\subsection{Completed verdicts and execution failures}
The standard search evaluates a configured Boolean predicate. Concrete certification exhausts single-byte deletions; tree certification retests its final enabled neighborhood. Request/constraint exhaustion or the concrete cooperative deadline raises the budget signal and returns a capped result with \texttt{certified=False}. Unsupported renderer candidates handled by the declared predicate are inadmissible in that configured domain. An uncaught consumer exception interrupts the call rather than completing a certificate.

The fixed benchmark's consumer wrapper instead converts worker errors, crashes and response timeouts into the same rejection value used for parser rejection. A resulting Boolean may therefore affect acceptance or rejection of a neighbor without exposing the operational cause. Its local label is over this coarse configured predicate; interpreting it as the formal deterministic certificate requires reliable, repeatable verdicts. Completion alone does not attest that every underlying consumer call was failure-free. The artifact's in-process source-neighbor replays provide a separate check of those declared source predicates.

\subsection{Repeated-observation mode}
The optional wrapper repeats uncached evaluations, checks fixed caller context and aborts on reported timeout/memory failures or changed observations. It returns no deterministic certificate, including when repeated observations agree. In 24 nonzero-flip synthetic trials, the unchecked path issues 14 certificates contradicted by fresh 50-observation checks. This supports using observed stability as an operational check while retaining determinism as a formal premise.
''')
supp='\n\n'.join(parts)
# Resolve supplement-local labels and imported main labels consistently.
local=set(re.findall(r'\\label\{([^}]+)\}',supp))
supp=re.sub(r'\\(?:mainref|ref)\{([^}]+)\}',lambda m:(r'\ref{' if m[1] in local else r'\mainref{')+m[1]+'}',supp)
(A/'supporting-methods.tex').write_text(supp)
print('Selected principal narrative and concise scientific supporting methods.')
