"""Keep repository availability wording consistent after evidence regeneration."""
from pathlib import Path
import json
D=Path(__file__).resolve().parents[1];A=D/'ieee-access';config=A/'release-availability.json'
if not config.exists():raise SystemExit(0)
c=json.loads(config.read_text());url=c['release_url']
p=A/'declarations.tex';t=p.read_text();start=t.index('\\section*{Data and Code Availability}');end=t.index('\\section*{Declarations}')
t=t[:start]+r'''\section*{Data and Code Availability}
The evaluated implementation, tests, experiment-generation drivers, frozen inputs, and recorded results are available in the fixed repository release at \url{'''+url+r'''}. Download the release's reproduction ZIP; its README provides recorded-evidence reanalysis, dependency installation, experiment-generation, and manuscript-reproduction commands. The release identifies the source commit, and the artifact's SHA-256 manifest identifies the evaluated files. Pinned Python dependencies, distribution checksums, runtime provenance, and a digest-pinned container recipe specify the supported replay environment. Recorded-evidence reanalysis uses Python's standard library; fresh replay requires the pinned dependencies, and complete search reruns of the reported studies additionally require the documented Node.js, Ruby, and Java runtimes and external consumer builds. Supplementary Methods is supplied separately with the submission.

'''+t[end:];p.write_text(t)
replacements={
 'review-revision.tex':{
 'The recorded configurations and evaluated source are frozen in Supplementary Material~1.':'The recorded configurations and evaluated source are frozen in the repository release identified in Data and Code Availability.',
 'The evaluated source, consumer versions, dependency locks, inputs, exclusions, and checksums accompany the submission.':'The fixed repository release contains the evaluated source, consumer versions, dependency locks, inputs, exclusions, and checksums.'},
 'secondary-methods.tex':{
 'The machine-readable source records, generators and checksums are in Supplementary Material~1.':r'The machine-readable source records, generators, and checksums are available in the fixed reproduction release at \url{'+url+'}.'},
 'cover-letter.tex':{
 'Supplementary Material~1\nfreezes source, inputs, exclusions, measurements, checksums and reproduction\ncommands,':'The fixed repository release\nfreezes source, inputs, exclusions, measurements, checksums and reproduction\ncommands,'}
}
for name,pairs in replacements.items():
 p=A/name
 if not p.exists() and name=='cover-letter.tex':continue
 t=p.read_text()
 for old,new in pairs.items():t=t.replace(old,new)
 p.write_text(t)
