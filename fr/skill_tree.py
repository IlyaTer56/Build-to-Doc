"""Export the SF2 skill tree with full ranks and traceable XML evidence."""
import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from .query import Build


def describe(value, words):
    if not value: return ''
    key = value.split('{', 1)[0]
    text = words.get(key, key)
    for i, arg in enumerate(re.findall(r'\{([^{}]*)\}', value)):
        text = text.replace('{'+str(i)+'}', arg)
    return text.replace('%%', '%')


def export(build_dir, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    with Build(build_dir) as b:
        progress = ET.parse(b.config_path('CharacterProgress')).getroot()
        combat = ET.parse(b.config_path('perks')).getroot()
        configs = b.list_configs()
        words = {}; locale_file = None
        for item in configs:
            if item['name'] != 'rus' or item['status'] != 'text': continue
            r = ET.parse(b.config_path(item['file'])).getroot()
            if r.tag == 'Localization':
                words = {e.get('Title'): e.text or '' for e in r.findall('.//Word')}
                locale_file = item['file']; break
        if not words: raise ValueError('Russian Localization asset not found')
        def name(key):
            value = words.get(key, key)
            return words.get(value[1:], value) if value.startswith('%') else value
        combat_map = {e.get('Name'): e for e in combat.findall('Perk')}
        def inherited(key, visited=()):
            if key in visited: raise ValueError('Cyclic perk template')
            p = combat_map[key]; attrs = {}; triggers = []
            if p.get('Template'):
                attrs, triggers = inherited(p.get('Template'), (*visited,key))
            for s in p.findall('Set'): attrs.update(s.attrib)
            triggers += [ET.tostring(t,encoding='unicode') for t in p.findall('Trigger')]
            return attrs,triggers
        levels = []
        for e in progress.findall('./PerkTree/Level'):
            levels.append({'level':int(e.get('Value')), 'entries':[{'kind':p.tag,'id':p.get('Name'),'name_ru':name(p.get('Name'))} for p in e]})
        skills = []
        for p in progress.findall('./Perks/Perk'):
            key=p.get('Name'); base,triggers=inherited(key)
            ranks=[]
            for u in p.findall('UpgradeLevel'):
                effective=dict(base)
                for s in u.findall('Set'):effective.update(s.attrib)
                ranks.append({'rank':int(u.get('Value')),'description_key':u.get('Description'),
                              'description_ru':describe(u.get('Description'),words),'overrides':[s.attrib for s in u.findall('Set')],
                              'effective_parameters':effective,
                              'source_xpath':f"/Progress/Perks/Perk[@Name='{key}']/UpgradeLevel[@Value='{u.get('Value')}']"})
            skills.append({'id':key,'name_ru':name(key),'move':p.get('Move'),'ranks':ranks,
                           'base_parameters':base,'triggers_with_templates':triggers,
                           'introduced_at':[l['level'] for l in levels for x in l['entries'] if x['id']==key and x['kind']=='Perk'],
                           'upgrade_pool_at':[l['level'] for l in levels for x in l['entries'] if x['id']==key and x['kind']=='Upgrade']})
        sources=[]
        evidence=out/'evidence';evidence.mkdir(exist_ok=True)
        for n in ['CharacterProgress','perks',locale_file,'internalSettings','list','quests','usersDefaultWarrior']:
            original=b.config_path(n)
            tree=ET.parse(original);ET.indent(tree)
            dest=evidence/(n+'.xml');tree.write(dest,encoding='utf-8',xml_declaration=True)
            sources.append({'config_file':n,'original_path':str(original),'pretty_file':str(dest),'provenance':b.config_details(n)})
        result={'build':b.info(),'locale_file':locale_file,'levels':levels,'skills':skills,'sources':sources,
                'note':'Upgrade entries are candidate pools, not four simultaneously granted upgrades. Parameters are raw client values; descriptions are localized UI values.'}
        (out/'skill_tree.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
        with (out/'ranks.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['id','name_ru','rank','description_ru','effective_parameters','xpath'])
            for s in skills:
                for r in s['ranks']:w.writerow([s['id'],s['name_ru'],r['rank'],r['description_ru'],json.dumps(r['effective_parameters'],ensure_ascii=False),r['source_xpath']])
        with (out/'levels.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['level','kind','candidates_ru','candidates_ids'])
            for l in levels:w.writerow([l['level'],l['entries'][0]['kind'],' / '.join(x['name_ru'] for x in l['entries']),' / '.join(x['id'] for x in l['entries'])])
        return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('build');p.add_argument('--out',required=True);a=p.parse_args()
    r=export(a.build,a.out);print(json.dumps({'levels':len(r['levels']),'skills':len(r['skills']),'ranks':sum(len(s['ranks']) for s in r['skills'])}))
