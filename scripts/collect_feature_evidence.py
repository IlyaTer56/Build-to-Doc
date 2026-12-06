"""Collect reproducible, bounded native evidence for the feature report."""
from pathlib import Path
from fr.native import disassemble
from fr.query import Build
import json

root = Path('cache/com.nekki.shadowfight/2.36.0')
out = Path('reports/skill-tree/evidence')
rvas = [0x2b58f9c, 0x2b591f0, 0x2b5913c, 0x2b58950,
        0x2e479d8, 0x2e47348, 0x2b68cc4, 0x2b6968c,
        0x2b68aa8, 0x2b68974, 0x2b686d0, 0x29a4d98,
        0x2d8dac0, 0x2d8dbc0, 0x2d8f554, 0x2d9d1f8]
(out/'native-code.txt').write_text('\n\n'.join(disassemble(root, r, 1400) for r in rvas), encoding='utf8')
with Build(root) as b:
    data = {name:b.get_class(name) for name in ['ProfileScene','PerkCell','PerkSubItem',
            'UserPerksPanel','OGAKCJHHJBN.MPJAADENHMN','LGIFLILKGDH','BEGJKHIHDAK','MenuExpPanel']}
    (out/'classes.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
print('Native code and class evidence saved')
