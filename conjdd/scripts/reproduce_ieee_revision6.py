"""One-command reanalysis/replay; --full executes the added studies.
--full requires declared Node/Java targets, the GTR npm lock and optional tools.
"""
import sys,subprocess,os,argparse
from pathlib import Path
R=Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('--full',action='store_true');p.add_argument('--paper',type=Path);a=p.parse_args();env=dict(os.environ,PYTHONPATH=str(R/'src'),CONJDD_SOFTWARE=str(R))
if a.full:
 for script in ['revision6_checks.py','revision6_applicability.py','revision6_normalization.py','revision6_mechanisms.py','revision6_probdd.py','revision6_path_tools.py','revision6_profiles.py']:
  subprocess.run([sys.executable,str(R/'benchmarks'/script)],cwd=R,env=env,check=True)
subprocess.run([sys.executable,str(R/'scripts/reproduce_ieee_revision5.py')],cwd=R,env=env,check=True)
subprocess.run([sys.executable,str(R/'scripts/verify_revision6.py')],cwd=R,env=env,check=True)
subprocess.run([sys.executable,str(R/'benchmarks/revision6_summary.py')],cwd=R,env=env,check=True)
if a.paper:subprocess.run([sys.executable,str(a.paper/'scripts/rebuild_ieee_evidence.py')],cwd=a.paper,env=env,check=True)
print('Revision6 recorded reanalysis and fresh Python replay passed.')
