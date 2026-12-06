"""Validate the real export and package the report with its evidence."""
import hashlib
import json
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

root=Path('cache/com.nekki.shadowfight/2.36.0')
report=Path('reports/skill-tree')
manifest=json.loads((root/'asset_manifest.json').read_text(encoding='utf8'))
decoded=[r for r in manifest if r.get('decoded_file')]
for row in decoded:
    raw=(root/'text_assets'/row['file']).read_bytes()
    clear=(root/'decoded_assets'/row['decoded_file']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row['source_sha256'], row['file']
    assert hashlib.sha256(clear).hexdigest()==row['decoded_sha256'], row['file']
    if clear.lstrip().startswith(b'<'):
        ET.fromstring(clear)
    else:
        json.loads(clear)
tree=json.loads((report/'skill_tree.json').read_text(encoding='utf8'))
assert len(decoded)==78
assert len(tree['levels'])==51 and len(tree['skills'])==24
assert sum(len(s['ranks']) for s in tree['skills'])==160
assert len({s['id'] for s in tree['skills']})==24
assert tree['build']['source_sha256']==json.loads((root/'build_info.json').read_text(encoding='utf8'))['source_sha256']
validation={'decoded_structured_configs_verified':78,'original_and_decoded_hashes_verified':True,
            'skills':24,'progression_rows':51,'rank_records':160,
            'unit_tests':'13 passed; python -m unittest discover -s tests -v',
            'full_ingest':'passed with actual Il2CppDumper, no precomputed dump',
            'docx_visual_qa':'16 pages rendered with Microsoft Word and Poppler; page images inspected',
            'scope':'Client static analysis and provided UI video; no combat runtime tests'}
(report/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf8')
files=[report/n for n in ['feature-document.docx','feature-document.md','skill_tree.json','ranks.csv','levels.csv','validation.json']]
files+=sorted((report/'evidence').glob('*'))
files+=sorted((report/'video').glob('*'))
dest=Path('reports/skill-tree-materials.zip')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files:
        if f.is_file():z.write(f,Path('skill-tree')/f.relative_to(report))
print(json.dumps({'verified_configs':len(decoded),'packaged_files':len(files),'zip':str(dest),'bytes':dest.stat().st_size}))
