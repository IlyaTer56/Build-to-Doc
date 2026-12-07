"""Package the user-facing skill together with its analysis runtime."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root=Path(__file__).resolve().parents[1]
skill=root/'skills/build-to-doc'
out=root/'dist/build-to-doc.skill'
out.parent.mkdir(parents=True,exist_ok=True)
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for p in sorted(skill.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            z.write(p,'build-to-doc/'+p.relative_to(skill).as_posix())
    for p in sorted((root/'fr').rglob('*.py')):
        z.write(p,'build-to-doc/scripts/runtime/'+p.relative_to(root).as_posix())
    for name in ['requirements.txt','README.md']:
        z.write(root/name,'build-to-doc/scripts/runtime/'+name)
with ZipFile(out) as z:
    assert z.testzip() is None
    names=set(z.namelist())
    for name in ['SKILL.md','references/agent-workflow.md','scripts/runtime/fr/ingest.py','scripts/runtime/requirements.txt']:
        assert 'build-to-doc/'+name in names,name
    assert all(name.startswith('build-to-doc/') for name in names)
    assert 'name: "build-to-doc"' in z.read('build-to-doc/SKILL.md').decode('utf8')
print(out)
print('Packaged files:',len(names))
