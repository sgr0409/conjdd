"""Reanalyze the frozen submission and replay its Python invariants/assertions.
Install requirements-revision.lock first. --full additionally executes new
studies and needs the external runtimes/targets listed in the artifact guide.
"""
import sys,subprocess,os,argparse
from pathlib import Path
R=Path(__file__).resolve().parents[1];parser=argparse.ArgumentParser();parser.add_argument('--full',action='store_true');parser.add_argument('--paper',type=Path);args=parser.parse_args();env=dict(os.environ,PYTHONPATH=str(R/'src'),CONJDD_SOFTWARE=str(R))
if args.full:
 for required in [R/'.tools/node/bin/node',R/'.tools/revision2-py/old',R/'.tools/revision4-py',R/'.tools/revision5-upstream']:
  if not required.exists():raise SystemExit('Missing declared runtime/target: '+str(required)+'; see artifact guide.')
 for script in ['revision5_cache_case.py','revision5_anchored.py','revision5_assertions.py','revision5_perses.py','revision5_scalability.py','revision5_optimization.py','revision5_timeout_memory.py']:
  subprocess.run([sys.executable,str(R/'benchmarks'/script)],cwd=R,env=env,check=True)
 subprocess.run([sys.executable,str(R/'benchmarks/revision5_optimization.py'),'type-cache'],cwd=R,env=env,check=True)
for script in ['analyze_revision.py','revision_report.py','revision2_analysis.py','revision2_summary.py','revision3_summary.py','revision4_summary.py','revision5_summary.py']:
 subprocess.run([sys.executable,str(R/'benchmarks'/script)],cwd=R,env=env,check=True,stdout=subprocess.DEVNULL)
for script in ['verify_provenance_artifact.py','verify_revision5.py']:
 subprocess.run([sys.executable,str(R/'scripts'/script)],cwd=R,env=env,check=True)
if args.paper:subprocess.run([sys.executable,str(args.paper/'scripts/rebuild_ieee_evidence.py')],env=env,check=True)
print('Recorded-evidence reanalysis and Python replay passed.')
