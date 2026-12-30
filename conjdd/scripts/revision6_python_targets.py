"""Recreate pinned old/fixed Python targets for another OS/architecture.
Refuses nonempty targets unless --replace is explicitly requested.
"""
from pathlib import Path
import argparse,sys,subprocess,shutil
R=Path(__file__).resolve().parents[1];p=argparse.ArgumentParser();p.add_argument('--replace',action='store_true');a=p.parse_args()
for folder,pin in [('revision2-py/old','fastjsonschema==2.21.2'),('revision2-py/fixed','fastjsonschema==2.22.0'),('revision4-py/ms211','MarkupSafe==2.1.1'),('revision4-py/ms214','MarkupSafe==2.1.4'),('revision4-py/ms215','MarkupSafe==2.1.5'),('revision4-py/tk116','tomlkit==0.11.6'),('revision4-py/tk118','tomlkit==0.11.8')]:
 target=R/'.tools'/folder
 if target.exists():
  if not a.replace:raise SystemExit('Nonempty target: '+str(target)+'; use --replace only on an extracted artifact/container copy')
  shutil.rmtree(target)
 subprocess.run([sys.executable,'-m','pip','install','--no-deps','--target',str(target),pin],check=True)
