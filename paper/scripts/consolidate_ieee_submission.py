"""Build focused main/supplement views from frozen, regenerated evidence.
All underlying experiments remain archived. No experiments are executed here.
"""
from pathlib import Path
import re,os,json,statistics
D=Path(__file__).resolve().parents[1];A=D/'ieee-access';R=Path(os.environ.get('CONJDD_SOFTWARE',str(D.parents[1]/'conjdd')))
read=lambda n:(A/n).read_text()
m=read('results-main.tex');secondary=read('secondary-results-body.tex');r6=read('revision6-secondary.tex')
def unit(text,title):
 match=re.search(r'\\(?:subsubsection|subsection|section)\{'+re.escape(title)+r'\}',text)
 if not match:raise ValueError(title)
 tail=text[match.start():];end=re.search(r'\n\\(?:subsubsection|subsection|section|input)\{',tail[1:])
 return tail[:end.start()+1] if end else tail

def table(text,label):
 for found in re.finditer(r'\\begin\{table\*?\}.*?\\end\{table\*?\}',text,re.S):
  if r'\label{'+label+'}' in found.group():return found.group()
 raise ValueError(label)
def heading(text,title,level='section'):
 return re.sub(r'\\(?:subsubsection|subsection|section)\{[^}]+\}',lambda _: '\\'+level+'{'+title+'}',text,count=1)
def clean(t):
 replacements=[('The earlier Pair-K control','The Pair-K baseline'),('Defaults and earlier comparisons are unchanged.','The stated settings define this comparison.'),('the original 180-input cohort','the fixed 180-input cohort'),('the original bounded profile policy','the baseline rendering policy'),('original profile policy','baseline rendering policy'),('the original grid','the baseline rendering configuration'),('the expanded grid','the extended rendering configuration'),('the old grid','the baseline rendering configuration'),('The current API','The proposed API'),('the new tool panel','the path-tool panel'),('The new cases','These cases'),('The new adversarial set','The adversarial set'),('The new opt-in','The opt-in'),('prior-revision holdout','generated holdout'),('Prior-revision holdout','Generated holdout'),('historical multi-profile Hybrid','baseline multi-profile Hybrid'),('legacy signature','recorded signature'),('legacy parser','fixed parser'),('original grid','baseline rendering configuration'),('expanded grid','extended rendering configuration'),('historical reproduction','reproduction of the reported configuration')]
 for old,new in replacements:t=t.replace(old,new)
 return t
# RQ1: retain complete source fidelity, occurrence, regression, assertion and negative-control evidence.
rq1=m[:m.index(r'\input{revision5-rq1}')]+read('revision5-rq1.tex')+'\n'+read('revision6-rq1.tex')
prob=json.loads((R/'benchmarks/revision6/summary.json').read_text())['probdd'];rows=json.loads((R/'benchmarks/revision6/probdd-occurrences.json').read_text())['cases']
row=f"ProbDD+bytes (ported) & {prob['retained']}/48 & {prob['median_bytes']:g} & {prob['median_calls']:g} & {statistics.median(x['constraint_attempts'] for x in rows):g} & {prob['capped']} & {prob['certified']}"+r'\\'
tab=table(rq1,'tab:expanded-occurrence');rq1=rq1.replace(tab,tab.replace(r'\bottomrule',row+'\n'+r'\bottomrule'))
prob_text=r'''The ProbDD row uses a mechanically ported Python 3 implementation of the original core, preserving its original-offset history and inference. The same occurrence callback and request/attempt limits apply; only the added remaining-budget byte finish receives the independently replayed certificate. This establishes contract portability, not a certificate or superiority claim for the ProbDD algorithm itself.
'''
rq1=rq1.replace(r'\subsubsection{Rule-selected upstream source witnesses}',prob_text+'\n'+r'\subsubsection{Rule-selected upstream source witnesses}')
rq1=rq1.replace('previously frozen js-yaml regression extraction',r'frozen js-yaml 4.1.0 regression extraction~\cite{jsyamlregressions}').replace('an disagreement','a disagreement').replace('The corpus has 91 inputs', 'The comparison uses js-yaml 3.14.1 and 4.1.0. The corpus has 91 inputs').replace('Expanded upstream assertion census','Upstream assertion census').replace('Expanded census:','Upstream census:')
rq1=rq1.replace('the two byte-finishing methods additionally receive','byte-finishing configurations additionally receive')

# RQ2: principal rendering comparisons and applicability; detailed attempts/features move to supplement.
rq2=r'''\subsection{RQ2: Representation and semantic applicability}
\label{sec:rq2}
\subsubsection{Canonical and extended rendering configurations}
\label{sec:instability}
Rendering can preserve a typed decoded value while losing the source representation that distinguishes consumers. On the 180-input benchmark, the Python reference rejects 123 inputs; canonical rendering is unstable on 37 and stable on 20. Across accepted references, 158 canonical-rendering witness pairs preserve an exactly typed reference tree but change the multi-consumer signature. The count is reference-specific and can include inputs stable under another reference; it is not a count of defects.

The extended configuration explores YAML styles and version directives, JSON escaping, layout and byte-order marks, and TOML line endings. Under the partition-only criterion, 42 inputs have a stable strictly typed rendering, versus 20 under the baseline configuration. With the same unlimited diagnostic-reason guard, the comparison is 17/180 versus 26/180 (Table~\ref{tab:format-applicability}). All 26 complete tree reduction with valid reason-preserving outputs and local certificates under a 2,000-request budget. A changed directive can preserve exception class while changing rejection reason; reason equality itself still does not establish a common mechanism.

Full-grid discovery starts fresh workers and empty caches, includes setup, observations, rendering and exact-tree checks, and excludes reduction and worker shutdown. Median discovery cost is 66.44\,ms for the baseline and 74.48\,ms for the extended configuration. These are one paired pass over the 180 inputs, not repeated latency estimates. Full attempt/invocation counts and the decoder-versus-feature failure classification are in Supplementary Methods.
'''
rq2+=table(read('revision6-rq2.tex'),'tab:format-applicability').replace('Original & Expanded & Anchored','Baseline & Extended & Anchored')+'\n'
anch=read('revision5-rq2.tex');anch=anch[:anch.index('A typed-edit check')]
anch=anch.replace('This separately selected producer complements the profile grid; the historical Hybrid comparisons use their original configurations.','Anchored-tree is a separate configuration; the matched Hybrid comparison retains the baseline rendering policy.')
rq2+=anch+r'''
A typed-edit task retains \texttt{keep="BUG"} while shrinking \texttt{value=12.3} to a shorter float spelling containing \texttt{0}. The UID and float type survive although no original \texttt{0} byte exists. This illustrates an edit available to a typed producer beyond original-byte deletion; it is a designed capability example, not evidence of better debugging outcomes.
'''
# RQ3: retain documented counterexample and method-independent mutation panel.
rq3=r'''\subsection{RQ3: Failure observations and regression assertions}
\label{sec:rq3}
\subsubsection{Documented mechanisms and a reason-guard counterexample}
\label{sec:additional-guard}
The documented project panel covers JSON5 prototype-key assignment, TOMLKit opening carriage-return/line-feed (CRLF) trimming and empty quoted table names, and MarkupSafe multiline-markup removal and whitespace normalization~\cite{json5advisory,tomlkit262,tomlkit258,markupsafe310,markupsafe417}. Pinned pairs are JSON5 2.2.1/2.2.2, TOMLKit 0.11.6/0.11.8, and MarkupSafe 2.1.1/2.1.5 or 2.1.4/2.1.5. Five base examples with two additional contexts each yield 15 inputs; partition, path and reason guards retain their specified witnesses on all 15, without caps. Four mechanisms have accepting consumers and no rejection reason. The supporting panels cover thirteen project-specific mechanisms in five projects; repeated contexts are not additional mechanisms.

'''
full=unit(m,'Additional projects and a reason-guard counterexample');rq3+=full[full.index('Fix MarkupSafe'):]
rq3+=r'''\subsubsection{Diagnostic observations and mutation validation}
\label{sec:assertion-proxies}
The failure-site guard fixes the last exception frame's file, function and line, when available. It retains 24/26 upstream assertions, the same as the reason guard, versus 23/26 for partition/path guards and 26/26 for direct assertions. Generated-code lines and shared messages remain imperfect proxies. The reducer-selected assertion matrix and path-cap sensitivity are in Supplementary Methods; the following panel avoids reducer-output selection. Its matrix distinguishes true positives (TP), false positives (FP), true negatives (TN) and false negatives (FN) for documented-witness retention.

'''
mutation=read('revision6-rq3.tex');mutation=mutation[:mutation.index('Unstable observations create')]
rq3+=mutation+r'''Instability detection is a separate obligation: finite repeated observations cannot prove determinism. Supplementary Methods reports the synthetic instability checks and the uncertified repeated-observation path.
'''
# RQ4: one coherent main cost narrative, plus the essential local/global result.
rq4=unit(m,'Direct Hybrid--CST comparison and uncertainty');rq4=r'''\subsection{RQ4: Reduction quality, verification and bounded cost}
\label{sec:rq4}
'''+rq4
rq4+=r'''\subsubsection{Cold execution and scalability}
\label{sec:scalability}
The 36-case size-stratified cold-process study runs Flat-K, CST-K and Hybrid twice with rotated order: 216 fresh Python processes, a 1,000-request budget, 216 valid results and ten capped searches. Case-median CST-K and Hybrid times are 116.0 and 124.2\,ms, with sampled process-tree RSS medians 92.5 and 162.4\,MB. The paired time ratio is 1.071 [95\% CI: 1.037,1.090]. Timings include interpreter startup, workers, discovery, validation, shutdown and monitoring; sampled RSS can double-count shared pages. This establishes a measured overhead trade-off, not a general speed advantage. Worker reuse and injected-cost sensitivity are secondary measurements in Supplementary Methods.

The bounded scalability study varies target size (1\,KiB--1\,MiB), depth (4,32,128), width, list length, duplicate count and required-witness count in JSON/YAML. Three production configurations carry an injected sentinel; these are designed tasks, not naturally occurring defects. Forty-one inputs receive six configurations and three process repeats under a 64-request base budget and five-second process limit. Endpoint budget sensitivity and trace trials bring the total to 798 executions. Different fidelity scopes are explicit; output sizes across those scopes are not an algorithm-superiority comparison.

End-to-end measurements include producer/trace setup, bounded baseline-profile discovery, oracle and constraint work, and independent certificate replay. Table~\ref{tab:scalability} preserves abstentions, timeouts, budget caps and certificates. Repeats are collapsed within input before 2,000 cluster-bootstrap draws over format/axis families or production repositories; intervals are conditional on this designed cohort. Time and Python-process RSS summaries condition on completion. Across all 798 runs, 38 time out. Timeout-aware summaries, memory and instrumentation details are in Supplementary Methods; a hard-killed process supplies neither a certificate nor a recorded intermediate best state.
'''
rq4+=table(read('revision5-rq4.tex'),'tab:scalability')+'\n'
fig=re.search(r'\\begin\{figure\*\}.*?\\end\{figure\*\}',read('revision5-rq4.tex'),re.S).group();rq4+=r'Figure~\ref{fig:scalability} shows the conditional size series; missing large-input completions remain represented by the timeout counts.'+'\n'+fig+'\n'
rq4+=r'''The six configurations do not establish scalable completion for arbitrary deep or megabyte inputs. Source auditing and discovery can dominate, while a stronger fidelity contract can require a larger output. Secondary caching, streaming and trace-representation trials retain both measured gains and negative results in Supplementary Methods.

\subsubsection{Exhaustive local certificates and replay}
A 32-line provenance-aware deletion control matches the framework on 24 short predicate/requirement tasks over four source strings. Exhaustive evaluation covers 32,640 task/state combinations: all 24 checked outputs are single-byte irreducible, eight reach the global optimum, and the maximum additive gap is 11 bytes. Simultaneous edits and nonmonotonic predicates explain why a local certificate is not a global optimum. Complete finite truth tables support an independent verifier that imports neither search implementation.

\label{sec:artifact-verification}
Verification is split between two replay processes. \path{scripts/verify_provenance_artifact.py} reconstructs the 144 outputs from Pair-source, Picireny-source and Picireny-source+bytes (48 tasks each); it checks 2,508 single-byte neighbors for the 96 byte-certified outputs from the two finishing configurations. Picireny-source has no byte certificate. Separately, \path{scripts/verify_revision6.py} reconstructs all 48 ProbDD+bytes (ported) outputs and independently checks their 48 certificates against 1,984 single-byte deletions. Thus Table~\ref{tab:expanded-occurrence} contains 192 configuration/task outputs and 144 byte certificates across the four configurations; these are not 192 distinct source inputs. The general verifier also replays 44 final tree neighbors and checks 79 generated operator neighbors. It exercises corrupted identities, bindings, types, traces, cache misuse and uncertified budget/verification states. Tree replay shares the neighborhood generator; these finite checks support conditional implementation conformance, not a machine-checked universal proof or causal certificate. Commands and verification scope are in Supplementary Methods.
'''
# Avoid reporting the same minimal-control task twice in detail.
rq1=rq1.replace('It matches the framework\'s outputs on all 24 short predicate/requirement tasks, with independent replay validating the local neighborhoods.','Its finite matched-output evaluation is reported in Section~\\ref{sec:rq4}.')
(A/'results-core.tex').write_text(clean('\n'.join([rq1,rq2,rq3,rq4])).replace('newly added','additional').replace('previously documented','documented'))
p=A/'principal-findings.tex';p.write_text(p.read_text().replace('newly added','additional'))
# Supplement: selected evidence only; archived development sources are not compiled.
parts=[r'''\section{Evidence map, API and reproducibility}
The main article reports eight principal evaluations. Controlled fixtures and occurrence tasks test contracts; upstream inputs and assertions supply regression observations; mutations test witness signals; exhaustive tasks test finite certificates; bounded carriers measure costs. Inputs, repeated contexts and operations overlap and are not summed as independent defects. Supplementary Material~1 contains the evaluated executable source, locks, checksums, raw records, exclusions and experiment drivers. Archived studies omitted from the article remain available for audit, but are not treated as evidence for unreported claims.
''']
cohort=unit(r6,'Cohort and configuration map');cohort=cohort[cohort.index(r'\begin{table}'):];parts.append(cohort)
parts.append(heading(unit(secondary,'Complete API example'),'Trace-aware API','subsection'))
parts.append(r'''\subsection{Execution boundaries}
The primary comparison uses PyYAML, Ruby Psych and js-yaml 4.3.2 for YAML; Python tomllib, tomlrb 2.0.4 and smol-toml 1.9.0 for TOML; and the three languages' JSON implementations. The pinned source, dependency hashes and runtime provenance identify exact package and runtime versions. Recorded-evidence reanalysis uses the Python standard library; fresh Python replay requires the pinned dependencies. The tested offline Linux ARM64 path rebuilds native regression targets, then runs under two CPU cores and 1\,GiB memory. It does not rerun the complete Node.js, Ruby, Java or Rust studies. Coverage can vary with native builds. The artifact README gives commands for installation, fresh replay, full experiment generation and paper regeneration. A permanent public archival identifier remains outstanding.
''')
proof=read('provenance-proofs.tex').replace(r'\subsection{Construction invariants and proof obligations}',r'\section{Extended contract proofs}').replace(r'\label{sec:proofs}',r'\label{sup:proofs}').replace(r'\label{sec:complexity}',r'\label{sup:complexity}')
parts.append(proof)
parts.append(heading(unit(m,'Attribution of rendering instability'),'Representation checks and discovery protocols'))
parts.append(heading(unit(m,'Cost and role of profile discovery'),'Full-grid discovery cost','subsection'))
features=read('revision6-rq2.tex');features=features[:features.index(r'\begin{table}')];parts.append(heading(features,'Native-parser features and failure-stage accounting','subsection'))
parts.append(heading(unit(secondary,'Documented defects and diagnostic validation'),'Documented witnesses and diagnostic sensitivity'))
parts.append(r'''\subsection{Additional documented mechanism scope}
Two further mechanisms are js-yaml issue 418's invalid block mapping and fastjsonschema's generation of invalid Python for empty subschemas~\cite{jsyaml418,fastschemafixes}. The panel has eight YAML and twelve schema inputs, including contexts; the three schema constructs share one empty-code-generation cause, not three defects. Initial earlier/fixed release differences are verified before reduction. Their trigger checks use the adjacent quoted-scalar/mapping-key syntax and empty schema with the earlier generator's \texttt{IndentationError}. Together with the six mechanisms above and the five mechanisms in the main article's three-project panel, these define the thirteen project-specific mechanisms, without counting context variants as independent defects.
''')
parts.append(heading(read('revision5-rq3.tex'),'Assertion-label and failure-site sensitivity','subsection'))
parts.append(heading(unit(r6,'Method-independent diagnostic validation details'),'Method-independent diagnostic metrics','subsection'))
parts.append(heading(unit(secondary,'Canonicalization sensitivity'),'Normalization-policy sensitivity'))
parts.append(heading(unit(secondary,'Equal-budget published-tool comparison'),'Published reducer comparisons'))
matched=unit(secondary,'Constraint-matched conformance comparison');matched=re.sub(r'\\begin\{figure\}.*?\\end\{figure\}','',matched,flags=re.S);parts.append(heading(matched,'Complete matched-configuration results','subsection'))
path=unit(r6,'Published-core path/type results');path=path.replace('The earlier probability-model ablation remains a separate implementation and experiment.','The independent probability-model prototype is archived separately and is not an evaluation of this core.');parts.append(heading(path,'Perses and GTR path/type panel','subsection'))
parts.append(heading(unit(secondary,'Oracle cost, size and worker reuse'),'Cost sensitivity and measurement protocols'))
parts.append(r'''\subsection{Caching and streaming}
Source auditing repeatedly decodes unchanged original value regions. The optional original-type cache memoizes types by interval under fixed source/parser context; it does not cache trace-dependent fidelity. In 246 balanced-order fresh-process runs, the completed-case median time ratio is 0.772 [0.709,0.994], with timeouts changing from 12 to 9. Hashes and requests agree on all 37 paired completed inputs; censored runs are not assigned zero time.

Streaming structural candidates preserves output hashes and request counts on paired completed cases. Its median time ratio is 0.996, with cluster interval [0.947,1.002], which does not establish a clear speed gain. Packed offsets reduce the initial trace payload estimate from approximately 36 to 4 bytes per source byte, but do not resolve the large strict-audit timeouts. These are optional implementation configurations rather than new reduction algorithms.
''')
parts.append(heading(unit(r6,'Timeout-aware cost, instrumentation and trace representation'),'Timeouts, profiling and trace representations','subsection'))
parts.append(heading(unit(r6,'Minimal control, exhaustive checks and unsupported assumptions'),'Certificate validation and unsupported assumptions'))
rr=read('revision6-rq3.tex');unstable=rr[rr.index('Unstable observations create'):];parts.append(r'\subsection{Repeated-observation checks}'+'\n'+unstable)
pre=read('revision6-rq4.tex');pre=pre[pre.index('A fixed requirement-driven preflight'):pre.index('Timeout-aware summaries')];parts.append(r'\subsection{Generated configuration-selection holdout}'+'\n'+pre)
parts.append(r'\subsection{Practical configuration guide}'+'\n'+r'Table~\ref{tab:configuration-guide} maps required observations to supported configurations; it does not forecast cost for new inputs.'+'\n'+read('configuration-guide.tex'))
s5=json.loads((R/'benchmarks/revision5/summary.json').read_text())['scalability']['methods']
mem=r'\subsection{Scalability memory and verification cost}'+'\n'+r'''RSS medians collapse process repeats within input and condition on applicable completed cases. Verification medians cover completed certified runs, with repeats retained as descriptive observations rather than independent inputs. RSS covers the isolated Python process, not the cold study's summed process tree; timeout RSS samples are lower bounds and are not included as completed-run peaks. Independent byte verification is part of the end-to-end timing, so its time is not an additional additive cost. Per-input sizes, distributions and censored runs remain in the artifact.
\begin{table}[htbp]\centering\small
\caption{Base-budget scalability memory and independent verification time on completed cases. MiB is $2^{20}$ bytes; certificate scope is stated per configuration.}
\begin{tabular}{@{}lrr@{}}\toprule Configuration & Median RSS MiB & Median verification ms\\\midrule
'''
for name in ['Flat-K','CST-K','Strict-source','Tree','Hybrid','Picireny-source']:
 v=s5[name];mem+=f"{name} & {v['median_case_rss_MB']:.2f} & {v['median_independent_verification_seconds']*1000:.3f}"+r'\\'+'\n'
mem+=r'\bottomrule\end{tabular}\end{table}'
parts.insert(next(i for i,x in enumerate(parts) if x.startswith(r'\section{Certificate validation')),mem)

# Consistent prose, local references, and normal article tables in the supplement.
supp=clean('\n\n'.join(parts))
supp=supp.replace('This supplement documents ablations','This supplement documents supporting evidence')
supp=supp.replace('The earlier outer-process experiment separately includes interpreter startup.','The cold-process experiment below includes interpreter startup.')
supp=supp.replace('the earlier outer-process experiment separately includes interpreter startup.','the cold-process experiment below includes interpreter startup.')
supp=supp.replace("rather than relying on the earlier twelve-case sample.",'under the stated process and sampling boundaries.')
supp=supp.replace('rather than relying on the baseline twelve-case sample.','under the stated process and sampling boundaries.')
supp=supp.replace('Cold here means fresh parser workers inside an already running Python process; the baseline outer-process experiment separately includes interpreter startup.','Cold here means fresh parser workers inside an already running Python process; the 216-run cold-process experiment below includes interpreter startup.')
supp=supp.replace('prior-revision tuning','configuration tuning').replace('Prior-revision holdout','Generated requirement holdout').replace('The new tool panel','The path-tool panel').replace('12 new generated inputs','12 generated inputs')
supp=supp.replace('The new cases do not increase','These cases do not increase').replace('The baseline safe original-type cache and negative streaming results remain separate experiments.','Original-type caching and streaming are measured separately above.')
supp=supp.replace('The earlier safe original-type cache and negative streaming results remain separate experiments.','Original-type caching and streaming are measured separately above.')
supp=supp.replace(r'\begin{table*}',r'\begin{table}').replace(r'\end{table*}',r'\end{table}')
supp=supp.replace(r'Figure~\mainref{fig:revision-paired} shows the paired size outcomes for Hybrid and Flat-K.','')
supp=supp.replace(r'Figure~\ref{fig:revision-paired} shows the paired size outcomes for Hybrid and Flat-K.','')
supp=supp.replace('On the broader ablation cohort hoisting is useful and hierarchy is no longer implied.','Hoisting may change parents under the formal contract; this cohort does not exercise that change.')
supp=supp.replace('why the new relaxed total 213 differs from the legacy 180','why the relaxed-policy total 213 differs from the fixed 180-input benchmark')
supp=supp.replace('The historical five-second','The five-second').replace('hard-killed historical process','hard-killed process').replace('historical five-second hard-kill protocol','five-second hard-kill protocol')
supp=supp.replace('Initial earlier/fixed release differences','Differences between the earlier and fixed releases')
supp=supp.replace('Original & 17/180','Baseline & 17/180').replace('Expanded & 26/180','Extended & 26/180')

supp=supp.replace("Official ProbDD(+bytes) & Authors' mechanically ported core over original offsets; same occurrence callback and byte finish", "ProbDD+bytes (ported) & Mechanically ported Python 3 implementation of the original ProbDD core, combined with byte-level finishing")
supp=supp.replace('Picireny-source(+bytes) & Published HDD core, lossless adapter, same callback; optional remaining-budget byte finish',r'''Picireny-source & Published HDD core and lossless adapter with the selected-occurrence callback; no byte finish\\
Picireny-source+bytes & Same HDD core, adapter and callback, with a remaining-budget byte finish''')
supp=supp.replace('Specificity and error rates are complements on this fixed labeled mutation universe.','Specificity equals one minus the false-positive rate; recall (sensitivity) equals one minus the false-negative rate, each on its stated labeled denominator.')
supp=supp.replace("The frozen authors' Python 2 core uses a recorded mechanical syntax translation for this adapter.", 'ProbDD+bytes (ported) combines a mechanical Python 3 port of the original ProbDD core with byte-level finishing; the frozen source and syntax translation are supplied.')
supp=supp.replace('The reusable verifier independently reconstructs the source trace and enumerates single-byte neighbors, including the empty neighbor.',r'The general verifier independently reconstructs 144 traces from the three Pair-source/Picireny configurations and tests 2,508 neighbors for their 96 byte certificates, including empty neighbors where applicable. A separate replay in \path{scripts/verify_revision6.py} reconstructs the 48 ProbDD+bytes (ported) outputs and checks all 48 byte certificates against 1,984 single-byte deletions. The Table~\mainref{tab:expanded-occurrence} totals are therefore 192 configuration/task outputs and 144 certificates; the underlying source-task cohort remains 48.')
supp=supp.replace('Flat-K and Hybrid both preserve vocabulary in 180/180 cases.', 'Flat-K, Flat-KR, CST-K, Hybrid and Guarded explicitly check vocabulary; Token checks only the differential signature. Tree and HDD-RS have no separate vocabulary predicate: their operators retain existing reference keys, and all 20 applicable outputs pass the post-hoc vocabulary audit. The eight-configuration panel therefore exposes different fidelity contracts; Token size comparisons do not establish superiority under equal constraints. Flat-K and Hybrid both preserve vocabulary in 180/180 cases.')
supp=supp.replace('The unexpected exceptions are Ruby TOML API errors outside the worker\'s declared parse-error class.', 'The unexpected exceptions are Ruby TOML API errors outside the worker\'s declared parse-error class. In contrast, the fixed 180-input benchmark uses canonical value equality and per-consumer rejection flags, collapsing parse exceptions, worker errors/crashes and ten-second worker response timeouts into rejection. It sorts string-normalized mapping keys, equates integers with integral floats below the recorded magnitude bound, assigns all temporal values a common time tag, and assigns accepted overly deep canonical values a shared sentinel. The richer statuses here are not retroactively assigned to that benchmark.')

supp=supp.replace('An expanded cold-process study additionally runs','The cold-process study runs').replace('These expanded cold results','The cold-process results')
supp=supp.replace('In the expanded census','In the upstream census').replace('No measured old/fixed disagreement','No disagreement observed between earlier and fixed releases')
supp=supp.replace('reported earlier','reported in the cost section').replace("GTR retains its built-in configuration caches; ProbDD retains its original-offset history/inference, and Perses query/edit/pass caches are disabled.","GTR retains its built-in configuration caches; Perses query, edit and pass caches are disabled.")

local=set(re.findall(r'\\label\{([^}]+)\}',supp))
supp=re.sub(r'\\(?:mainref|ref)\{([^}]+)\}',lambda x:(r'\ref{' if x[1] in local else r'\mainref{')+x[1]+'}',supp)
(A/'supporting-methods.tex').write_text(supp)
print('Built focused main evidence and selected supplementary methods from frozen records.')
