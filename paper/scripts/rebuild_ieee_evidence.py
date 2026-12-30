"""Rebuild every numeric table/plot from frozen records, preserving curated prose.
CONJDD_SOFTWARE selects the extracted software root. No experiment is rerun.
"""
from pathlib import Path
import os,re,json,subprocess,sys
D=Path(__file__).resolve().parents[1];A=D/'ieee-access';R=Path(os.environ.get('CONJDD_SOFTWARE',str(D.parents[1]/'conjdd')))
for script in ['build_review_revision.py','build_second_review.py','build_rejection_revision.py','build_revision5.py','build_revision5_figures.py','build_revision6.py']:
 subprocess.run([sys.executable,str(D/'scripts'/script)],check=True)
def sections(text,level):
 matches=list(re.finditer(r'\\'+level+r'\{([^}]+)\}',text));return {m.group(1):text[m.start():matches[i+1].start() if i+1<len(matches) else len(text)] for i,m in enumerate(matches)}
updates={}
for name in ['second-review-evidence.tex','followup-evidence.tex']:updates.update(sections((A/name).read_text(),'subsection'))
main=(A/'results-main.tex').read_text()
for title,block in updates.items():
 pattern=r'\\subsubsection\{'+re.escape(title)+r'\}.*?(?=\\subsubsection\{|\\subsection\{|\\input\{revision5-|\Z)'
 if re.search(pattern,main,re.S):main=re.sub(pattern,lambda _:block.replace(r'\subsection{',r'\subsubsection{',1)+'\n',main,flags=re.S)
(A/'results-main.tex').write_text(main)
secondary=(A/'secondary-results-body.tex').read_text()
for title in ['Documented defects and diagnostic validation','Oracle cost, size and worker reuse','Equal-budget published-tool comparison']:
 block=updates[title].replace(r'\subsection{',r'\section{',1).replace(r'\begin{table*}',r'\begin{table}').replace(r'\end{table*}',r'\end{table}')
 secondary=re.sub(r'\\section\{'+re.escape(title)+r'\}.*?(?=\\section\{|\Z)',lambda _:block+'\n',secondary,flags=re.S)
s=json.loads((R/'benchmarks/revision/summary.json').read_text())
def replace_rows(text,label,rows):
 pattern=r'(\\begin\{table\}(?:(?!\\end\{table\}).)*?\\label\{'+re.escape(label)+r'\}(?:(?!\\end\{table\}).)*?\\midrule\s*).*?(?=\\bottomrule)'
 return re.sub(pattern,lambda m:m.group(1)+'\n'+'\n'.join(rows)+'\n',text,flags=re.S)
rows=[]
for key,name in [('flat-key','Flat-K'),('flat-key-profile','Flat-KR'),('token','Token'),('cst-provenance','CST-K'),('tree-full','Tree'),('hdd-render-scalar','HDD-RS'),('hybrid','Hybrid'),('cause-hybrid','Guarded')]:
 v=s['matched']['reducers'][key];rows.append(f"{name} & {v['applicable']} & {v['key_vocabulary']} & {v['bytes']['median']:g} & {v['calls']['median']:g} & {v['cause_proxy_preserved']} & {v['certified']}"+r'\\')
secondary=replace_rows(secondary,'tab:matched',rows)
rows=[]
for key,name in [('strict','Wire-strict'),('semantic','Semantic'),('relaxed','Relaxed')]:
 vals=[s['canonicalization'][fmt]['policies'][key] for fmt in ['yaml','toml','json']];rows.append(name+' & '+' & '.join(f"{v['disagreements']} / {v['render_stable']}" for v in vals)+' & '+str(sum(v['disagreements'] for v in vals))+r'\\')
secondary=replace_rows(secondary,'tab:policies',rows)
labels=[('okf-rejection','OKF rejection','Target validator defect under fixed controls'),('okf-transport','OKF transport','Scalar-resolution interoperability discrepancy'),('contextual-decision','Contextual decision','Expected response to different observation dates; not a defect'),('jsonschema-const','JSON Schema const','Implementation bug in the pinned validator release'),('jsonschema-draft','JSON Schema draft','Draft-selection/API error handling; not an unambiguous specification violation'),('toml-range','TOML integer range','Documented default representation/configuration limitation')]
rows=[]
for key,label,interpretation in labels:
 p=R/'benchmarks/revision/headline-inputs';a=len((p/(key+'-original.txt')).read_text());b=len((p/(key+'-reduced.txt')).read_text());rows.append(f'{label} & {a:,} & {b:,} & {interpretation}'+r'\\')
secondary=replace_rows(secondary,'tab:examples',rows)
local=set(re.findall(r'\\label\{([^}]+)\}',secondary))
for name in re.findall(r'\\input\{([^}]+)\}',secondary):
 path=A/(name+'.tex')
 if path.is_file():local.update(re.findall(r'\\label\{([^}]+)\}',path.read_text()))
secondary=re.sub(r'\\ref\{([^}]+)\}',lambda m:m.group(0) if m.group(1) in local else r'\mainref{'+m.group(1)+'}',secondary)
(A/'secondary-results-body.tex').write_text(secondary)
subprocess.run([sys.executable,str(D/'scripts/refine_ieee_positioning.py')],check=True)
subprocess.run([sys.executable,str(D/'scripts/refine_ieee_language.py')],check=True)
subprocess.run([sys.executable,str(D/'scripts/consolidate_ieee_submission.py')],check=True)
subprocess.run([sys.executable,str(D/'scripts/refine_ieee_presentation.py')],check=True)
print('Rebuilt evidence and selected the current scientific presentation')

subprocess.run([sys.executable,str(D/'scripts/refine_ieee_final.py')],check=True)

subprocess.run([sys.executable,str(D/'scripts/apply_ieee_language_report.py')],check=True)

subprocess.run([sys.executable,str(D/'scripts/apply_ieee_release.py')],check=True)
