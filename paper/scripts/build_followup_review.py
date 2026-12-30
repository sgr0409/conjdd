"""Generate manuscript follow-up tables from recorded evidence."""
from pathlib import Path
import json,os
D=Path(__file__).resolve().parents[1];A=D/'ieee-access'
R=Path(os.environ.get('CONJDD_SOFTWARE',str(D.parents[1]/'conjdd')))
s=json.loads((R/'benchmarks/revision3/summary.json').read_text())
parts=[r'''\subsection{Nested source selection and regression localization}
\label{sec:expanded-source}
We extend occurrence selection to 48 designed tasks: four shapes, three harmless context variations, two selections, and two formats. The shapes are nested duplicate fields, duplicated parent fields, equal fields inside sequence elements, and simultaneous selection of two fields in different branches. JSON and YAML include block and flow mappings. Each task starts with a sentinel-containing accepted document; source constraints additionally require the selected key spans, unchanged original parent-key spans, and the complete original selected scalar bytes. Sequence-element indices are not certified: original parent identity here means the nearest original mapping key. These tasks test source identities and associations, not independently occurring parser failures.

An optional recursive whole-pair deletion prepass handles nested JSON and YAML; it is evaluated only in this added study. Pair-K and Pair-source use exactly that same prepass, token/byte finish, and 3,000-request budget. Pair-source additionally checks the source contract before the consumer predicate. CST-K uses the existing token/byte configuration. Table~\ref{tab:expanded-occurrence} reports requested-occurrence retention. All 144 runs complete without caps and receive single-byte neighborhood certificates under their own constraints. Retention is the measured outcome; it does not assert globally minimal output or exclusive capabilities over other trace-enabled reducers.
\begin{table*}[t]\centering\small
\caption{Requested source selection on 24 tasks per format. Context variants are correlated. Bytes and requests are medians; the stricter contract intentionally changes feasible outputs.}
\label{tab:expanded-occurrence}
\begin{tabular}{@{}llrrr@{}}\toprule Format & Configuration & Retained / tasks & Bytes & Requests\\\midrule
''']
for fmt,group in s['occurrence'].items():
 for mode,v in group['methods'].items():parts.append(f"{fmt.upper()} & {mode} & {v['retained']}/{group['n']} & {v['median_bytes']:g} & {v['median_calls']:g}\\\\\n")
parts.append(r'''\bottomrule\end{tabular}\end{table*}

For practical localization, we separately use four independently sourced js-yaml regressions: prototype-key assignment, empty-anchor binding, trailing numeric underscore handling, and invalid block mapping~\cite{jsyamlregressions,jsyaml418}. Each has one base input and two added comment contexts; the underscore field name is adapted, while its problematic scalar is retained. These are 12 location tasks from four documented regressions, not 12 independent defects. The author selects an original witness region from each regression before reduction. Both configurations preserve the same old/fixed outcome partition with a 2,000-request budget; the source-witness configuration additionally requires all bytes of that region to survive contiguously with their original offsets. This byte-region contract works even when the CST has error nodes; it does not establish semantic association for such a CST or resolve YAML aliases.

Table~\ref{tab:source-localization} reports source-witness retention. Ordinary reduction retains 3/12 selected regions, while the source-witness constraint retains 12/12; no run is capped. In the prototype test, ordinary reduction returns \texttt{\{\_\_proto\_\_:\{\}\}}, retaining the old/fixed disagreement but deleting the original \texttt{foo: bar} payload. The constrained output retains that original field and reproduces the inherited-\texttt{foo} observation exercised by the upstream regression. This demonstrates a concrete additional inspection witness, rather than only an identical accept/reject signature. The anchor test already preserves its selected region without an extra constraint. We have not measured developer diagnosis time, patch quality, or debugging success, and these selected regression witnesses do not estimate population-wide benefit.
\begin{table*}[t]\centering\small
\caption{Original witness-region retention on upstream regression inputs and comment variants. The mapping input has an error CST; its guarantee is exact witness bytes, not semantic association.}
\label{tab:source-localization}
\begin{tabular}{@{}lrrrrr@{}}\toprule Regression & Tasks & Partition retained & Source retained & Partition bytes & Source bytes\\\midrule
''')
for name,group in s['source'].items():
 a=group['methods']['partition'];b=group['methods']['source-witness'];parts.append(f"{name.capitalize()} & {group['n']} & {a['retained']} & {b['retained']} & {a['median_bytes']:g} & {b['median_bytes']:g}\\\\\n")
parts.append(r'''\bottomrule\end{tabular}\end{table*}

\subsection{Additional mechanisms for the reason guard}
\label{sec:additional-guard}
We apply the existing reason normalizer unchanged to two mechanisms absent from the earlier six-mechanism evaluation: js-yaml's invalid block mapping (issue 418), and fastjsonschema's generation of invalid Python for empty subschemas~\cite{jsyaml418,fastschemafixes}. The latter uses \texttt{if}, \texttt{propertyNames}, and schema \texttt{dependencies}; these share one empty-code-generation cause and are not counted as three independent mechanisms. The panel contains eight YAML inputs and twelve schema inputs, including context/value variants. We verify each initial old/fixed discrepancy before reduction. Mechanism witnesses use the adjacent quoted-scalar/mapping-key syntax and the empty schema construct with the old generator's \texttt{IndentationError}, respectively. Statuses distinguish ordinary schema rejection from generator crashes.

Partition-only, unlimited class/path, and unlimited class/path plus reason each preserve the independently specified witness on all 20 added inputs; all 60 searches finish without caps. Median outputs for the twelve schema inputs are 63, 68, and 68 bytes, respectively. The two guards give the same outputs on this panel, so it provides no evidence of an incremental reason-guard benefit here. This is a prospective extension relative to the earlier guard definition, but not a randomized or project-independent validation: both libraries already appear in the earlier cohort. Together the panels cover eight documented mechanisms in two projects. Correlated input repetitions cannot support a general causal-preservation rate. A normalized message identifies a diagnostic class; neither this added agreement nor the earlier four avoided drifts proves preservation of the executing failure site. A mechanism-specific witness remains preferable when available.
''')
(A/'followup-evidence-previous.tex').write_text(''.join(parts))
print('Generated follow-up evidence from recorded summaries')
