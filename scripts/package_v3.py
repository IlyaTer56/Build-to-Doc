from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import shutil,re,xml.etree.ElementTree as ET,io
r=Path('reports/skill-tree')
for ext in ['docx','md']:
    shutil.copy2(r/f'feature-document.{ext}',r/f'skill-tree-feature-v3.{ext}')
with ZipFile('reports/feature-doc-v3.skill','w',ZIP_DEFLATED) as z:
    z.write('skills/feature-doc/SKILL.md','feature-doc/SKILL.md')
shutil.copy2('reports/feature-doc-v3.skill','reports/feature-doc.skill')
with ZipFile('reports/feature-doc-v3.zip','w',ZIP_DEFLATED) as z:
    z.write(r/'skill-tree-feature-v3.docx','skill-tree-feature-v3.docx')
    z.write(r/'skill-tree-feature-v3.md','skill-tree-feature-v3.md')
    z.write(r/'ranks-reader.csv','ranks.csv')
    z.write('reports/feature-doc-v3.skill','feature-doc-v3.skill')
    for name in ['t0000.000.jpg','t0054.000.jpg']:z.write(r/'video'/name,'video/'+name)
for name in ['feature-doc-updated.zip','skill-tree-materials.zip']:
    old=Path('reports')/name
    shutil.copy2(old,Path('work')/('previous-'+name))
    shutil.copy2('reports/feature-doc-v3.zip',old)
def inspect(blob):
    z=ZipFile(io.BytesIO(blob))
    texts=[]
    for name in z.namelist():
        if name.startswith('word/') and name.endswith('.xml'):
            root=ET.fromstring(z.read(name))
            texts.extend(e.text or '' for e in root.iter() if e.tag.endswith('}t'))
    t='\n'.join(texts)
    bad=re.findall(r'0x[0-9a-fA-F]+|OEIGNPEANAJ|PGMFNDNIOKI|SHA-256|XPath|\[Н |\[К[1-5]|Il2Cpp|coroutine|HitPreCrit',t)
    assert not bad,bad
    for heading in ['Концепт','Цель фичи','Глоссарий','Связанные фичи','Общая часть','Миграция','Аналитика','Читы','User Flow']:
        assert heading in t,heading
    return len(t)
print('Main document checked:',inspect((r/'skill-tree-feature-v3.docx').read_bytes()))
for name in ['feature-doc-v3.zip','feature-doc-updated.zip','skill-tree-materials.zip']:
    with ZipFile(Path('reports')/name) as z:
        assert z.testzip() is None
        for f in z.namelist():
            if f.endswith('.docx'):inspect(z.read(f))
    print('Archive checked:',name)
