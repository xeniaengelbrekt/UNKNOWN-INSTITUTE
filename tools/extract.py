import json,re,sys,collections
src=sys.argv[1]; out=sys.argv[2]
d=json.load(open(src,encoding='utf-8'))
Wl=[(v['id'],w) for v in d['volumes'] for s in v['sections'] for w in s['works']]
def sec(w,name):
  for s in w['sections']:
    if s['title'].strip('*')==name: return s['text_md'] or ''
  return ''
def para(t,lead):
  m=re.search(r'\*\*'+lead+r'[^*]*\*\*\.?:?\s*(.*?)(?=\n\n\*\*|\n\n[#|]|\Z)',t,re.S)
  return m.group(1).strip() if m else None
KEY=re.compile(r'`([^`\n]+)`')
TK=re.compile(r'[A-Za-z_][A-Za-z0-9_%]*')
known=set(d['glossary'])|{'fix_t','visit_t','MeanPupil_mm','GTE_pooled','SGE_pooled','flag_low_data','AU6','AU12','__outside','n_transitions','n_aoi_active','sacc_l_cv','H_max_bits','ENTROPY_BY_AOI'}
for v,w in Wl: known|=set(w['facets_auto']['metrics'])
known-={'p'}
def table_keys(t):
  keys=[]
  for m in re.finditer(r'^\|[^\n]*\|\s*\n\|[-| :]+\|\s*\n((?:\|[^\n]*\n?)+)',t,re.M):
    head=t[m.start():t.index('\n',m.start())]
    if not re.search(r'\*\*(Ключ|Источник)\*\*',head): continue
    hc=[c.strip() for c in head.strip().strip('|').split('|')]
    ci=[i for i,c in enumerate(hc) if re.search(r'Ключ|Источник',c)][0]
    for row in m.group(1).strip().split('\n'):
      cells=[c.strip() for c in row.strip().strip('|').split('|')]
      if len(cells)>ci:
        for c in KEY.findall(cells[ci]):
          for k in TK.findall(c):
            if k in known and k not in keys: keys.append(k)
  return keys
res={}
rep=[]
for vid,w in Wl:
  proc=sec(w,'Процедура'); obr=sec(w,'Обработка данных')
  keys=table_keys(obr)
  res[w['id']]={'metrics':keys}
  pres=para(proc,'Предъявление'); ans=para(proc,'Ответ участника')
  rep.append('%s|%s|T=%d|auto=%s|MK=%s\n   P: %s\n   A: %s'%(w['id'],w['type'],len(keys),','.join(w['facets_auto']['metrics']),','.join(keys),(pres or 'НЕТ')[:230].replace('\n',' '),(ans or 'НЕТ')[:230].replace('\n',' ')))
json.dump(res,open(out+'.json','w',encoding='utf-8'),ensure_ascii=False)
open(out+'.txt','w',encoding='utf-8').write('\n'.join(rep))
