"""Пересчёт меток по структуре текста: таблица «Ключ», абзацы «Предъявление», «Ответ участника», «Дополнительные каналы».
Запуск: python -I facets.py series.json facets_fixed.json report.txt"""
import json, re, sys

src, outp, rep = sys.argv[1:4]
d = json.load(open(src, encoding='utf-8'))
Wl = [(v['id'], w) for v in d['volumes'] for s in v['sections'] for w in s['works']]


def sec(w, name):
    for s in w['sections']:
        if s['title'].strip('*') == name:
            return s['text_md'] or ''
    return ''


def para(t, lead):
    m = re.search(r'\*\*' + lead + r'[^*]*\*\*\.?:?\s*(.*?)(?=\n\n\*\*|\n\n[#|]|\Z)', t, re.S)
    return m.group(1).strip() if m else None


KEY = re.compile(r'`([^`\n]+)`')
TK = re.compile(r'[A-Za-z_][A-Za-z0-9_%]*')
known = set(d['glossary']) | {'fix_t', 'visit_t', 'MeanPupil_mm', 'GTE_pooled', 'SGE_pooled', 'flag_low_data', 'AU6', 'AU12',
                              '__outside', 'n_transitions', 'n_aoi_active', 'sacc_l_cv', 'H_max_bits', 'ENTROPY_BY_AOI'}
for v, w in Wl:
    known |= set(w['facets_auto']['metrics'])
known -= {'p'}


def table_rows(t):
    rows = []
    for m in re.finditer(r'^\|[^\n]*\|\s*\n\|[-| :]+\|\s*\n((?:\|[^\n]*\n?)+)', t, re.M):
        head = t[m.start():t.index('\n', m.start())]
        if not re.search(r'\*\*(Ключ|Источник)\*\*', head):
            continue
        hc = [c.strip() for c in head.strip().strip('|').split('|')]
        ci = [i for i, c in enumerate(hc) if re.search(r'Ключ|Источник', c)][0]
        for row in m.group(1).strip().split('\n'):
            cells = [c.strip() for c in row.strip().strip('|').split('|')]
            rows.append((cells, ci))
    return rows


PUPIL = {'PDR_amplitude_mm', 'PDR_ratio', 'PDR_z', 'MeanPupil_mm', 'BaseMean_mm', 'BaseSd_mm', 'AUC_mm_s', 'PeakLatency_s',
         'RiseTime_s', 'HalfRecovery_s'}
BLINK = {'BlinkRate_perMin', 'BlinkCount', 'BlinkDurMean_ms', 'BlinkRateRatio', 'FirstBlinkLatency_ms', 'BSI', 'PERCLOS_%'}
FACE = {'AU4', 'AU6', 'AU12'}
CH_KW = {'КГР': r'КГР|кожно-гальван|проводимост', 'мимика': r'мимик|\bAU\d|видео лица|видеозапис\w* лица',
         'голос': r'голос|звук|речь|транскрипт|микрофон', 'ЭМГ': r'ЭМГ|электромиограф', 'пульс': r'пульс|ЧСС|сердечн'}
NEG = r'не анализир|не нужн|не входит|не использ|не предусмотр|в анализ не|не требу|не берут|без отдельной'
OPT = r'желающ|по желанию|если подключ|если хотите|можно|пригодится|полезн|уместен|можете|проверить|посмотреть|сопоставить'

# ручные уточнения после чтения текстов
M_OVR = {'III-9.2': ['fix_d', 'sacc_l', 'scanpath_l']}
FT, FR, G2, GR, PH, BL, VD, RP, SC, TSK = ('фиксированное время', 'свободная длительность', 'два изображения', 'сетка', 'фазовое',
                                          'блочное', 'видео', 'повторное', 'сетка', 'разные задачи на одной сцене')
PRES_OVR = {'II-3.2': [RP], 'II-4.1': [FR, BL], 'II-4.2': [FT], 'II-4.3': [FR], 'II-6.1': [RP, VD], 'IV-8.1': [],
            'I-1.1': [FT, TSK], 'V-15.1': [VD], 'II-3.1': [GR, FT], 'II-7.1': [G2, FT], 'III-1.2': [TSK, FT],
            'III-6.1': [FT, RP], 'IV-7.1': [FT], 'IV-6.2': [FT, FR, GR], 'V-3.1': [TSK, VD, RP],
            'I-4.3': [PH, FR], 'I-13.1': [PH, FR], 'I-8.3': [PH, FR], 'I-12.3': [RP], 'I-7.1': [G2, FT],
            'III-9.1': [VD, FT], 'III-9.2': [VD, FT], 'III-10.1': [VD, FT], 'III-10.2': [VD, FT], 'IV-5.2': [G2, FT],
            'V-9.1': [FT, BL]}
RESP_OVR = {'II-3.2': ['устный ответ', 'вынужденный выбор', 'время реакции'], 'II-4.1': ['шкала', 'повторная шкала'],
            'II-4.2': ['шкала', 'повторная шкала'], 'II-4.3': ['без ответа'], 'II-6.1': ['шкала', 'повторная шкала'],
            'II-1.1': ['без ответа'], 'IV-8.1': [], 'II-2.2': ['устный ответ'],
            'I-8.1': ['вынужденный выбор'], 'I-7.2': ['щелчок по элементу', 'ранжирование'], 'I-7.3': ['вынужденный выбор', 'шкала'],
            'I-12.2': ['вынужденный выбор', 'шкала уверенности'], 'I-12.3': ['повторная шкала'], 'I-12.1': ['распределение баллов'],
            'I-9.3': ['семантический дифференциал'], 'II-1.2': ['парные сравнения'], 'II-2.3': ['семантический дифференциал'],
            'II-6.3': ['шкала', 'шкала уверенности'], 'II-7.1': ['парные сравнения'], 'II-7.2': ['вынужденный выбор', 'устный ответ'],
            'II-7.3': ['шкала'], 'IV-1.2': ['вынужденный выбор'], 'IV-2.1': ['устный ответ', 'щелчок по элементу'],
            'IV-2.2': ['вынужденный выбор', 'шкала уверенности'], 'IV-4.2': ['вынужденный выбор'], 'IV-7.2': ['щелчок по элементу', 'устный ответ'],
            'V-4.1': ['ранжирование'], 'V-6.1': ['шкала', 'повторная шкала'], 'V-7.1': ['повторная шкала'],
            'V-12.1': ['вынужденный выбор', 'шкала уверенности'], 'III-7.2': ['семантический дифференциал'],
            'III-12.2': ['вынужденный выбор', 'шкала уверенности'], 'IV-3.2': ['ранжирование']}
CH_OVR = {'V-3.2': ['движения глаз', 'моргания'], 'V-9.2': ['движения глаз', 'мимика'], 'V-14.2': ['движения глаз', 'диаметр зрачка'],
          'V-16.2': ['движения глаз', 'КГР']}


def pres_of(proc):
    p = para(proc, 'Предъявление') or para(proc, 'Предъявление одиночное') or ''
    head = re.split(r'[:.]', p, 1)[0][:220].lower() if p else ''
    full = p[:420].lower()
    r = []

    def add(x):
        if x not in r:
            r.append(x)
    if re.search(r'фиксированн\w* (времен|длительн)|с фиксированн', head): add('фиксированное время')
    if re.search(r'свободн\w* длительн|со свободн|до ответа|свободная', head): add('свободная длительность')
    if re.search(r'два изображения|двух изображений|парн|пара\b|пары\b', head): add('два изображения')
    if re.search(r'сетк|столбц', head): add('сетка')
    if re.search(r'фазов', head): add('фазовое')
    if re.search(r'повторн', head): add('повторное')
    if re.search(r'блок|блочн', head): add('блочное')
    if re.search(r'одна сцена с разными', head): add('разные задачи на одной сцене')
    if re.search(r'видео|ролик|фрагмент', head): add('видео')
    if not r or ('фазовое' not in r and 'фиксированное время' not in r and 'свободная длительность' not in r):
        if re.search(r'свободная длительность|длительность свободная|со свободной длительностью', full): add('свободная длительность')
        elif re.search(r'\d+ секунд|\w+ секунд', head): add('фиксированное время')
    if not r:
        if re.search(r'до нажатия|пока участник|не нажмёт', full): add('свободная длительность')
        elif re.search(r'секунд', full): add('фиксированное время')
        if re.search(r'три столбца|сетк', full): add('сетка')
        if re.search(r'каждая пара|пара ', full): add('два изображения')
    if 'блочное' in r and 'фиксированное время' not in r and 'свободная длительность' not in r and re.search(r'\d+ секунд|по \w+ секунд', full): add('фиксированное время')
    return r


def resp_of(proc):
    a = para(proc, 'Ответ участника') or para(proc, 'Ответа участника') or ''
    low = a.lower()
    head = low[:260]
    if low.startswith('двойной') or low.startswith('первый'):
        head = low[:650]
    r = []

    def add(x):
        if x not in r:
            r.append(x)
    if re.search(r'ответа нет|отсутствует|ответа участника нет|без ответа', head): add('без ответа')
    if re.search(r'вынужденный выбор', head): add('вынужденный выбор')
    if re.search(r'парные сравнения', head): add('парные сравнения')
    if re.search(r'последовательность щелчков', head): add('последовательность щелчков')
    elif re.search(r'щелчок|щёлкн|щелч', head): add('щелчок по элементу')
    if re.search(r'множественный выбор', head): add('множественный выбор')
    if re.search(r'шкала ликерта|по шкале|одной шкале|шкал[аы]|от 1 до \d|клавишей с цифрой|клавишами от', head) and not re.search(r'шкала уверенности', head): add('шкала')
    if re.search(r'семантическ|пар\w* прилагательных', head): add('семантический дифференциал')
    if re.search(r'уверенност', head): add('шкала уверенности')
    if re.search(r'ранжирован|расставьте', head): add('ранжирование')
    if re.search(r'распределение ста|заданной суммы', head): add('распределение баллов')
    if re.search(r'время реакции|в момент появления', head): add('время реакции')
    if re.search(r'устн|вслух|пересказ|расска|опиш|описани', head): add('устный ответ')
    if re.search(r'повторение одной шкалы|до и после', head): add('повторная шкала')
    if ('вынужденный выбор' in r or 'множественный выбор' in r) and 'щелчок по элементу' in r: r.remove('щелчок по элементу')
    return r


out = {}
lines = []
for vid, w in Wl:
    proc = sec(w, 'Процедура')
    obr = sec(w, 'Обработка данных')
    a = w['facets_auto']
    rows = table_rows(obr)
    keys = []
    for cells, ci in rows:
        if len(cells) > ci:
            for c in KEY.findall(cells[ci]):
                for k in TK.findall(c):
                    if k in known and k not in keys:
                        keys.append(k)
    keys = M_OVR.get(w['id'], keys)
    lab = w['type'] == 'lab'
    pres = PRES_OVR.get(w['id'], pres_of(proc)) if lab else []
    resp = RESP_OVR.get(w['id'], resp_of(proc)) if lab else []
    ch = ['движения глаз']
    if set(keys) & PUPIL: ch.append('диаметр зрачка')
    if set(keys) & BLINK: ch.append('моргания')
    if set(keys) & FACE: ch.append('мимика')
    optrows = []
    for name in ['КГР', 'ЭМГ', 'пульс']:
        for cells, _ci in rows:
            r_ = ' '.join(cells)
            if re.search(CH_KW[name], r_):
                if re.search(r'если подключ|по желанию', r_, re.I):
                    optrows.append(name)
                elif name not in ch:
                    ch.append(name)
    if 'устный ответ' in resp:
        allt = ' '.join(s_['text_md'] or '' for s_ in w['sections'][:5])
        tr = len(re.findall('транскрипт', allt)) + len(re.findall(r'модул\w* голоса|модул\w* мимики и голоса', allt))
        snd = len(re.findall(r'звук[^.]{0,30}запис|запис[^.]{0,30}звук|речь[^.]{0,20}запис', allt))
        prot = len(re.findall('протоколист|наблюдатель записывает', allt))
        if (tr > 0 or (snd > 0 and prot == 0)) and 'голос' not in ch:
            ch.append('голос')
    opt = [n for n in optrows if n not in ch]
    extra = (para(proc, 'Дополнительные каналы') or '') + '\n' + (para(obr, 'Дополнительные каналы') or '')
    for s_ in re.split(r'(?<=[.!?])\s+', extra):
        if re.search(NEG, s_, re.I) or not re.search(OPT, s_, re.I):
            continue
        for name, kw in CH_KW.items():
            if name == 'голос':
                continue
            if re.search(kw, s_, re.I) and name not in ch and name not in opt:
                if name == 'мимика' and not re.search(r'AU\d|индекс|мышц|лиц', s_):
                    continue
                opt.append(name)
    ch = CH_OVR.get(w['id'], ch)
    star = bool(re.search(r'звёздочк|★', sec(w, 'Задания для самостоятельной работы') + sec(w, 'Задания')))
    out[w['id']] = {'metrics': keys, 'response': resp, 'presentation': pres, 'channels': ch, 'channelsOpt': opt,
                    'star': star, 'clustering': a['clustering'], 'exports': a['exports']}
    lines.append('%-7s %s | P:%s | R:%s | CH:%s | OPT:%s | auto: P=%s R=%s CH=%s' % (
        w['id'], w['type'], ','.join(pres), ','.join(resp), ','.join(ch), ','.join(opt),
        ','.join(a['presentation']), ','.join(a['response']), ','.join(a['channels'])))
json.dump(out, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
open(rep, 'w', encoding='utf-8').write('\n'.join(lines))
