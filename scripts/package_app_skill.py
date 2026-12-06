"""Package the user-facing skill together with its analysis runtime."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parents[1]
skill=root/'skills/feature-doc'
out=root/'reports/feature-reverse.skill'
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for p in sorted(skill.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            z.write(p,'feature-doc/'+p.relative_to(skill).as_posix())
    for p in sorted((root/'fr').rglob('*.py')):
        z.write(p,'feature-doc/scripts/runtime/'+p.relative_to(root).as_posix())
    for name in ['requirements.txt','README.md']:
        z.write(root/name,'feature-doc/scripts/runtime/'+name)
with ZipFile(out) as z:
    assert z.testzip() is None
    names=set(z.namelist())
    for name in ['SKILL.md','references/agent-workflow.md','scripts/runtime/fr/ingest.py','scripts/runtime/requirements.txt']:
        assert 'feature-doc/'+name in names,name
print(out)
print('Packaged files:',len(names))
