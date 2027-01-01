# -*- coding: utf-8 -*-
"""データ品質チェック。python3 tools/test_checks.py で実行。

再計算ロジックの検証（依頼書§25）:
  各itemのpoints <= max_points ／ 21項目合計100点 ／ raw一致 ／ adjusted一致
  確認済み0点を未確認扱いしていない ／ 未確認率一致 ／ 30%閾値判定一致
  dx_info_staff と dx_staff の混入なし ／ Pearson・Spearman再計算一致
  同順位処理 ／ n・除外数一致 ／ 特定の市だけ特別な評価分岐がない（注目する市は閲覧者が選択）
"""
import csv, io, math, os, sys, re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT,'tools'))
def rd(p):
    with io.open(os.path.join(ROOT,p),encoding='utf-8') as f: return list(csv.DictReader(f))
def txt(p):
    with io.open(os.path.join(ROOT,p),encoding='utf-8') as f: return f.read()

FAIL=[]
def check(name, cond, detail=''):
    print(('  PASS  ' if cond else '  FAIL  ')+name+(('  → '+detail) if detail and not cond else ''))
    if not cond: FAIL.append(name)

MISS={'','-','—','–','不明','未評価','未採点','未確認','確認不能','該当なし','未調査','未取得','算出不能'}
def num(v):
    v=(v or '').strip().replace(',','')
    if v in MISS or not re.match(r'^-?\d+(\.\d+)?$', v): return None
    return float(v)

mu=rd('data/municipalities.csv'); ev=rd('data/evidence.csv')
rb=rd('data/scoring_rubric.csv'); sc=rd('data/scoring_results.csv'); an=rd('data/analysis_results.csv')
CITIES=['那覇市','宜野湾市','石垣市','浦添市','名護市','糸満市','沖縄市','豊見城市','うるま市','宮古島市','南城市']
RMAX={r['item_id']:float(r['max_points']) for r in rb}
CONFIRMED_ZERO='0点（確認済み）'
STATUSES={'満点','部分点',CONFIRMED_ZERO,'未確認'}

print('\n[1] 基本構造')
check('11市が欠落していない', [r['municipality'] for r in mu]==CITIES,
      str([r['municipality'] for r in mu]))
check('採点結果は 11市 × %d項目 = %d行'%(len(rb),len(rb)*11), len(sc)==len(rb)*11, '%d行'%len(sc))
check('ルーブリックは21項目・100点満点（凍結）',
      len(rb)==21 and abs(sum(RMAX.values())-100)<1e-9,
      '%d項目/%g点'%(len(rb),sum(RMAX.values())))
check('status の語彙が4種類に限定されている',
      all(s['status'] in STATUSES for s in sc),
      str(sorted({s['status'] for s in sc}-STATUSES)))
check('ルーブリックは本統合で変更されていない（配点表のハッシュ固定）',
      ','.join('%s:%g'%(k,RMAX[k]) for k in sorted(RMAX)) ==
      'I-1:6,I-2:4,I-3:5,I-4:5,II-1:5,II-2:5,II-3:5,II-4:5,III-1:5,III-2:5,III-3:5,III-4:5,'
      'IV-1:5,IV-2:5,V-1:5,V-2:5,V-3:5,VI-1:4,VI-2:4,VI-3:4,VI-4:3')

print('\n[2] 配点超過は1件でも失敗')
over=[(s['municipality'],s['item_id'],s['points'],s['max_points']) for s in sc
      if float(s['points'])>float(s['max_points'])+1e-9]
check('すべての項目で points <= max_points', not over, str(over))
check('scoring_results の max_points がルーブリックと一致',
      all(abs(float(s['max_points'])-RMAX[s['item_id']])<1e-9 for s in sc))
neg=[(s['municipality'],s['item_id']) for s in sc if float(s['points'])<0]
check('負の得点が無い', not neg, str(neg))
check('各市の配点合計が100点', all(
      abs(sum(float(s['max_points']) for s in sc if s['municipality']==m)-100)<1e-9 for m in CITIES))

print('\n[3] 未確認 と 確認済み0点 の区別')
bad=[(s['municipality'],s['item_id']) for s in sc
     if s['status']=='未確認' and (s['source_url'] or s['evidence'])]
check('未確認の項目に根拠が付いていない', not bad, str(bad))
bad=[(s['municipality'],s['item_id']) for s in sc
     if s['status']==CONFIRMED_ZERO and not s['source_url'].startswith('http')]
check('確認済み0点はすべて出典URLを持つ', not bad, str(bad))
bad=[(s['municipality'],s['item_id']) for s in sc if s['status']==CONFIRMED_ZERO and float(s['points'])!=0]
check('確認済み0点の得点は0', not bad, str(bad))
bad=[(s['municipality'],s['item_id']) for s in sc if s['status']=='未確認' and float(s['points'])!=0]
check('未確認の得点は0', not bad, str(bad))
# 確認済み0点を未確認配点へ算入していないこと
errs=[]
for m in CITIES:
    rows=[s for s in sc if s['municipality']==m]
    unc=sum(RMAX[s['item_id']] for s in rows if s['status']=='未確認')
    cz =sum(RMAX[s['item_id']] for s in rows if s['status']==CONFIRMED_ZERO)
    r=[x for x in mu if x['municipality']==m][0]
    if abs(num(r['unconfirmed_points'])-unc)>1e-9: errs.append('%s 未確認配点'%m)
    if cz>0 and num(r['unconfirmed_points'])>=unc+cz: errs.append('%s 確認済み0点を未確認に算入'%m)
check('確認済み0点を未確認配点に算入していない', not errs, str(errs))
cz_total=sum(1 for s in sc if s['status']==CONFIRMED_ZERO)
check('確認済み0点が実際に存在する（区別が機能している）', cz_total>0, '%d件'%cz_total)
# 名指しで「無い／未実施」と報告された項目のみが確認済み0点。補集合からの導出は禁止。
def st(m,i): return [s for s in sc if s['municipality']==m and s['item_id']==i][0]['status']
# 確認済み0点は、R06・R07 の両時点の自治体別セルで否定され、かつ否定の範囲が満点・部分点の条件すべてに及ぶ3件だけ。
DIRECT_NEG = {('糸満市','III-1'),('石垣市','III-1'),('糸満市','V-1')}
NAMED = DIRECT_NEG
check('糸満市 III-1（電子決裁機能なし）は確認済み0点', st('糸満市','III-1')==CONFIRMED_ZERO, st('糸満市','III-1'))
check('石垣市 III-1（電子決裁機能なし）は確認済み0点', st('石垣市','III-1')==CONFIRMED_ZERO, st('石垣市','III-1'))
check('糸満市 V-1（2024年度調査で未実施と明示）は確認済み0点', st('糸満市','V-1')==CONFIRMED_ZERO, st('糸満市','V-1'))
_n12=[s for s in sc if s['municipality']=='名護市' and s['item_id']=='I-2'][0]
check('名護市 I-2 は改定版（令和8年7月）の公表確認により 4点（旧・確認済み0点から変更、履歴あり）',
      float(_n12['points'])==4 and st('名護市','I-2')!=CONFIRMED_ZERO and
      any(e['municipality']=='名護市' and e['field'].startswith('I-2') and '変更履歴（Issue #10）' in e['note']
          for e in ev), st('名護市','I-2'))
actual_zero={(x['municipality'],x['item_id']) for x in sc if x['status']==CONFIRMED_ZERO}
check('確認済み0点は原Excelを直接確認した3件のみ（補集合からの導出が無い）',
      actual_zero==NAMED, str(sorted(actual_zero-NAMED))+' / 不足:'+str(sorted(NAMED-actual_zero)))
check('旧・導出規則R3（補集合からの否定推定）が採点ファクト表から除去されている',
      'DERIVED' not in txt('tools/scoring_facts.py') and
      '非選択＝確認済み0点として確定' not in txt('tools/scoring_facts.py'))
# 旧R3で差し戻した項目は、補集合ではなく自治体別の一次資料で確定した場合にだけ未確認から動かす。
#   得点あり: 自市名義の肯定根拠（URL付き）があること
#   確認済み0点: DIRECT_NEG に含まれ、R06・R07 の両時点の自治体別セル参照を根拠に持つこと
import re as _re
def _row(m,i): return [s for s in sc if s['municipality']==m and s['item_id']==i][0]
bad=[]
for m,i in [('石垣市','II-3'),('豊見城市','II-4'),('南城市','V-2'),('沖縄市','V-3')]:
    r=_row(m,i)
    if r['status']=='未確認': continue
    if not r['source_url'].startswith('http'): bad.append('%s %s 出典なし'%(m,i))
    if r['status']==CONFIRMED_ZERO and (m,i) not in DIRECT_NEG: bad.append('%s %s 直接確認リスト外の0点'%(m,i))
check('旧R3で差し戻した項目は、未確認のままか、自治体別の一次資料で確定している（補集合推定の復活なし）',
      not bad, str(bad))
bad=[]
for m,i in sorted(DIRECT_NEG):
    r=_row(m,i); t=r['evidence']+r['note']
    if r['status']!=CONFIRMED_ZERO: bad.append('%s %s status=%s'%(m,i,r['status'])); continue
    if not ('R06' in t and 'R07' in t): bad.append('%s %s 2時点の確認なし'%(m,i))
    if not _re.search(r'D17\d\d=○', r['evidence']): bad.append('%s %s 自治体別セル参照なし'%(m,i))
    if r['confidence']!='A': bad.append('%s %s 確度A以外'%(m,i))
check('確認済み0点3件は、R06・R07両時点の自治体別セル（D列=○）を根拠に持つ',
      not bad, str(bad))
check('補集合からの否定推定に使う語（非選択・記載なしを否定とみなす）が新規の確認済み0点に無い',
      not any(k in (_row(m,i)['evidence']+_row(m,i)['note']) for m,i in DIRECT_NEG
              for k in ['非選択','記載が無いため0点','選択していないため']))
# 「任用なし」「採用区分なし」はアドバイザー派遣・専門職配置・募集の否定ではない。全市同じく未確認
check('V-2（任用なし4市）・V-3（採用区分なし7市）を、別条件が未確認のまま0点にしていない',
      all(st(m,'V-2')=='未確認' for m in ['名護市','糸満市','うるま市','南城市']) and
      all(st(m,'V-3')=='未確認' for m in ['那覇市','石垣市','名護市','沖縄市','豊見城市','宮古島市','南城市']))
check('II-3 の満点は対象窓口を確認できた市だけで、対応手続数を根拠にしていない',
      {m for m in CITIES if st(m,'II-3')=='満点'}=={'石垣市'} and '市民課' in _row('石垣市','II-3')['evidence'] and
      not any('手続数から' in _row(m,'II-3')['note'] for m in CITIES))
# R06（2024-04-01）が肯定・R07（2025-04-01）が否定で、基準日時点の別資料が無い項目は全市同じく未確認
check('新旧の総務省回答が食い違う項目（浦添・南城 II-3、うるま V-3）に同じ規則を適用している',
      all(st(m,i)=='未確認' for m,i in [('浦添市','II-3'),('南城市','II-3'),('うるま市','V-3')]))
# 組織記述 bpr_department と採点 IV-1 の水準を揃える（満点＝専管組織名、半点＝「兼務：」）
bad=[]
for r in mu:
    b=(r['bpr_department'] or '').strip(); q=st(r['municipality'],'IV-1')
    if q=='満点' and (b in MISS or b.startswith('兼務')): bad.append('%s 満点なのに %s'%(r['municipality'],b))
    if q=='部分点' and not b.startswith('兼務：'): bad.append('%s 半点なのに %s'%(r['municipality'],b))
check('bpr_department が IV-1 の採点と同じ水準になっている', not bad, str(bad))
# 採点で未確認に戻した事実を、組織比較の記述列で「無」と断定していないこと
# （採点では推測禁止・記述では推測可、という二重基準を作らない）
bad=[]
for r in mu:
    m=r['municipality']; ee=(r['external_expert'] or '').strip()
    v2=st(m,'V-2')
    if v2=='未確認' and ee not in MISS and not (ee.startswith('任用なし（総務省R06・R07') and '未確認' in ee):
        bad.append('%s: V-2=未確認 なのに external_expert=%s'%(m,ee))
    if v2!='未確認' and float([x for x in sc if x['municipality']==m and x['item_id']=='V-2'][0]['points'])>0 \
       and not ee.startswith('有'):
        bad.append('%s: V-2に得点があるのに external_expert=%s'%(m,ee))
check('external_expert が V-2 の採点と同一の根拠水準になっている', not bad, str(bad))
check('external_expert に補集合推定（「無（2024年度時点）」）が残っていない',
      not any('無（2024年度時点）' in (r['external_expert'] or '') for r in mu) and
      '無（2024年度時点）' not in txt('tools/build_analysis.py'),
      str([r['municipality'] for r in mu if '無（2024' in (r['external_expert'] or '')]))

print('\n[4] raw / adjusted / 未確認率の再計算一致')
errs=[]
for m in CITIES:
    rows=[s for s in sc if s['municipality']==m]
    raw=sum(float(s['points']) for s in rows)
    judge=sum(RMAX[s['item_id']] for s in rows if s['status']!='未確認')
    unc=sum(RMAX[s['item_id']] for s in rows if s['status']=='未確認')
    r=[x for x in mu if x['municipality']==m][0]
    if abs(num(r['dx_score'])-raw)>1e-9: errs.append('%s raw(%g≠%s)'%(m,raw,r['dx_score']))
    if abs(num(r['judgeable_points'])-judge)>1e-9: errs.append('%s judgeable'%m)
    if abs(unc+judge-100)>1e-9: errs.append('%s 配点合計'%m)
    rate=unc/100.0*100
    if abs(num(r['unconfirmed_rate'])-rate)>0.05: errs.append('%s 未確認率'%m)
    adj=num(r['dx_score_adjusted'])
    if judge>0 and (adj is None or abs(adj-raw/judge*100)>0.05): errs.append('%s adjusted'%m)
    if judge==0 and adj is not None: errs.append('%s adjusted should be 算出不能'%m)
    n_unc=sum(1 for s in rows if s['status']=='未確認')
    if int(num(r['unconfirmed_items']))!=n_unc: errs.append('%s 未確認項目数'%m)
    n_cz=sum(1 for s in rows if s['status']==CONFIRMED_ZERO)
    if int(num(r['confirmed_zero_items']))!=n_cz: errs.append('%s 確認済み0点件数'%m)
check('raw / adjusted / 判定可能配点 / 未確認率 / 件数が整合', not errs, str(errs[:6]))

# 実装成果スコア（主分析の被説明変数）の再計算
OUT_AXES={'行政手続DX','内部業務DX','住民サービス・データ活用'}
def is_out(row): return row['axis_name'] in OUT_AXES or row['item_id']=='IV-2'
OUT_MAX=sum(RMAX[r['item_id']] for r in rb if is_out(r))
check('実装成果スコアの満点は60点（II 20 + III 20 + IV-2 5 + VI 15）', abs(OUT_MAX-60)<1e-9, '%g'%OUT_MAX)
check('実装成果スコアは13項目で構成', sum(1 for r in rb if is_out(r))==13)
check('実装成果スコアに体制側の項目（I-3・IV-1・V-1〜V-3）が入っていない',
      not any(is_out(r) for r in rb if r['item_id'] in ('I-1','I-2','I-3','I-4','IV-1','V-1','V-2','V-3')))
check('scoring_results の scale 列が実装成果／体制を正しく区分している',
      all((x['scale']=='実装成果')==is_out(x) for x in sc),
      str([(x['municipality'],x['item_id'],x['scale']) for x in sc if (x['scale']=='実装成果')!=is_out(x)][:4]))
errs=[]
for m in CITIES:
    rows=[x for x in sc if x['municipality']==m and is_out(x)]
    o_raw=sum(float(x['points']) for x in rows)
    o_judge=sum(RMAX[x['item_id']] for x in rows if x['status']!='未確認')
    o_unc=sum(RMAX[x['item_id']] for x in rows if x['status']=='未確認')
    r=[x for x in mu if x['municipality']==m][0]
    if abs(num(r['impl_score'])-o_raw)>1e-9: errs.append('%s impl raw'%m)
    if abs(num(r['impl_judgeable_points'])-o_judge)>1e-9: errs.append('%s impl judgeable'%m)
    if abs(num(r['impl_unconfirmed_points'])-o_unc)>1e-9: errs.append('%s impl unconf'%m)
    if abs(o_judge+o_unc-OUT_MAX)>1e-9: errs.append('%s impl 配点合計'%m)
    if abs(num(r['impl_unconfirmed_rate'])-o_unc/OUT_MAX*100)>0.05: errs.append('%s impl rate'%m)
    a=num(r['impl_score_adjusted'])
    if o_judge>0 and (a is None or abs(a-o_raw/o_judge*100)>0.05): errs.append('%s impl adjusted'%m)
    if (o_unc/OUT_MAX*100<=30.0)!=r['impl_main_analysis_eligible'].startswith('該当'):
        errs.append('%s impl 30%%閾値'%m)
    if o_raw>num(r['dx_score'])+1e-9: errs.append('%s impl>total'%m)
check('実装成果スコアの raw / adjusted / 未確認率 / 30%閾値が整合', not errs, str(errs[:6]))

print('\n[5] 30%閾値判定')
errs=[]
for r in mu:
    rate=num(r['unconfirmed_rate']); elig=r['main_analysis_eligible'].startswith('該当')
    if (rate<=30.0)!=elig: errs.append(r['municipality'])
check('未確認率30%超の市だけが主分析から除外されている', not errs, str(errs))
elig=[r['municipality'] for r in mu if r['main_analysis_eligible'].startswith('該当')]
print('        （参考）主分析対象 %d市: %s'%(len(elig),'／'.join(elig) or 'なし'))

print('\n[6] 広義／狭義の分離')
SOUMU={'那覇市':36,'宜野湾市':12,'石垣市':5,'浦添市':14,'名護市':14,'糸満市':6,'沖縄市':13,
       '豊見城市':8,'うるま市':10,'宮古島市':8,'南城市':6}
ok=True; bad=[]
for r in mu:
    m=r['municipality']; dxi=num(r['dx_info_staff']); dxs=num(r['dx_staff'])
    if m in SOUMU and dxi!=SOUMU[m]: ok=False; bad.append('%s dx_info=%s'%(m,r['dx_info_staff']))
    if m in SOUMU and dxs is not None and dxs==SOUMU[m]: ok=False; bad.append('%s 広義値が dx_staff に混入'%m)
check('総務省広義値が11市で正しく格納されている', ok and len(SOUMU)==11, ';'.join(bad))
check('那覇市の狭義 dx_staff は 8（総務省値ではない）',
      num([r for r in mu if r['municipality']=='那覇市'][0]['dx_staff'])==8)
# 那覇市・宜野湾市・浦添市は Issue #10 で原Excelのセル（C1753・C1754・C1756）を直接確認して格納。
# 推測・按分ではないことを、evidence.csv の D010〜D012 が値・セル参照・確度Aを持つことで検証する。
_d={e['evidence_id']:e for e in ev}
check('那覇市・宜野湾市・浦添市の dx_info_staff は原Excelのセル参照つきで格納されている（推測・按分なし）',
      all(_d[i]['municipality']==c and _d[i]['field']=='dx_info_staff' and _d[i]['value']==str(v)
          and ('C%d'%row) in _d[i]['note'] and _d[i]['confidence']=='A'
          for i,c,v,row in [('D010','那覇市',36,1753),('D011','宜野湾市',12,1754),('D012','浦添市',14,1756)]))
check('宜野湾市の狭義 dx_staff は広義値12に置き換えられていない',
      num([r for r in mu if r['municipality']=='宜野湾市'][0]['dx_staff'])!=12)
# 人口・普通会計職員数は11市とも同一統計・同一基準日（2024-04-01）・確度A
POP={'那覇市':310431,'宜野湾市':99904,'石垣市':47231,'浦添市':115094,'名護市':64006,'糸満市':61062,
       '沖縄市':141625,'豊見城市':64851,'うるま市':126730,'宮古島市':52448,'南城市':45734}
STAFF={'那覇市':2160,'宜野湾市':683,'石垣市':473,'浦添市':749,'名護市':573,'糸満市':422,
         '沖縄市':955,'豊見城市':440,'うるま市':828,'宮古島市':613,'南城市':313}
check('人口は11市とも沖縄県推計人口 2024-04-01（確度A）で、別統計の値が混ざっていない',
      all(num(r['population'])==POP[r['municipality']] and r['population_source_date']=='2024-04-01'
          and r['population_confidence']=='A' for r in mu) and
      not any(r['population']=='311916' for r in mu))
check('普通会計職員数は11市とも定員管理調査 2024-04-01（確度A）',
      all(num(r['total_staff'])==STAFF[r['municipality']] and r['total_staff_source_date']=='2024-04-01'
          and r['total_staff_confidence']=='A' for r in mu))
check('人口・職員数の各値に evidence.csv の根拠行（セル参照つき）がある',
      all(any(e['municipality']==m and e['field']=='population' and e['value']==str(POP[m]) and 'C' in e['note'] for e in ev)
          and any(e['municipality']==m and e['field']=='total_staff' and e['value']==str(STAFF[m]) and 'J' in e['note'] for e in ev)
          for m in POP))
check('浦添市は dx_staff へ按分していない（統合部署5人を別列で保持）',
      num([r for r in mu if r['municipality']=='浦添市'][0]['dx_staff']) is None and
      num([r for r in mu if r['municipality']=='浦添市'][0]['dx_bpr_combined_staff'])==5)
# 増員ヒアリング専用の要素（庁内情報ベースの実働体制・専用ブリーフ）は本比較研究から除去済み
check('field_team_* 列が municipalities.csv に残っていない',
      not any(c.startswith('field_team') for c in mu[0].keys()),
      str([c for c in mu[0].keys() if c.startswith('field_team')]))
check('docs/itoman-staffing-brief.md が存在しない',
      not os.path.exists(os.path.join(ROOT,'docs/itoman-staffing-brief.md')))
leftover=[]
for fpath in ['docs/okinawa-city-dx-report.md','docs/methodology.md','README.md',
              'index.html','assets/app.js','tools/build_analysis.py']:
    body=txt(fpath)
    for kw in ['field_team','itoman-staffing-brief','DX推進実働体制','増員ヒアリング']:
        if kw in body: leftover.append('%s:%s'%(fpath,kw))
check('公開一次資料でない庁内情報への参照が残っていない', not leftover, str(leftover))

print('\n[7] 欠損を0として扱っていない')
zero=[]
for r in mu:
    for k in ['population','total_staff','dx_info_staff','dx_staff','dx_dedicated_staff',
              'dx_info_staff_per_10000_population','dx_info_staff_per_100_staff']:
        if (r[k] or '').strip()=='0': zero.append((r['municipality'],k))
check('人員・人口列に 0 埋めが無い', not zero, str(zero))
check('分母未取得の市では per_10000 / per_100 を算出していない',
      all(r['dx_info_staff_per_10000_population'] in MISS for r in mu if num(r['population']) is None))
errs=[]
for r in mu:
    dxi=num(r['dx_info_staff']); pop=num(r['population']); tot=num(r['total_staff'])
    p10=num(r['dx_info_staff_per_10000_population']); p100=num(r['dx_info_staff_per_100_staff'])
    if dxi is not None and pop:
        if p10 is None or abs(p10-dxi/pop*10000)>0.01: errs.append('%s per10k'%r['municipality'])
    if dxi is not None and tot:
        if p100 is None or abs(p100-dxi/tot*100)>0.01: errs.append('%s per100'%r['municipality'])
check('人口補正・職員数補正の計算が正しい', not errs, str(errs))
n=[r for r in mu if r['municipality']=='那覇市'][0]
check('那覇市 狭義 per10k = 8/310431*10000 ≒ 0.26',
      abs(num(n['dx_staff_per_10000_population']) - 8/310431*10000) < 0.005,
      str(n['dx_staff_per_10000_population']))

print('\n[8] 相関計算の再計算一致（独立実装と突合）')
def pear(x,y):
    k=len(x)
    if k<3: return None
    mx=sum(x)/k; my=sum(y)/k
    sxy=sum((a-mx)*(b-my) for a,b in zip(x,y))
    sxx=sum((a-mx)**2 for a in x); syy=sum((b-my)**2 for b in y)
    if sxx==0 or syy==0: return None
    return sxy/math.sqrt(sxx*syy)
def rank(a):
    idx=sorted(range(len(a)),key=lambda i:a[i]); r=[0.0]*len(a); i=0
    while i<len(idx):
        j=i
        while j+1<len(idx) and a[idx[j+1]]==a[idx[i]]: j+=1
        rk=(i+j)/2.0+1
        for k2 in range(i,j+1): r[idx[k2]]=rk
        i=j+1
    return r
SCOL={('impl','raw'):'impl_score', ('impl','adjusted'):'impl_score_adjusted',
      ('total','raw'):'dx_score',  ('total','adjusted'):'dx_score_adjusted'}
ECOL={'impl':'impl_main_analysis_eligible','total':'main_analysis_eligible'}
def fisher(coef,n,kind):
    if coef is None or n<4: return (None,None)
    c=max(min(coef,0.999999),-0.999999); z=math.atanh(c)
    # Bonett–Wright (2000): SE = sqrt((1 + rho^2/2)/(n-3))。1.06/(n-3) は Fieller の別式。
    se=(1.0/math.sqrt(n-3)) if kind=='pearson' else math.sqrt((1.0+c*c/2.0)/(n-3))
    return (math.tanh(z-1.959964*se), math.tanh(z+1.959964*se))
errs=[]; checked=0; ci_checked=0
for row in an:
    mk=row['metric']; sk=SCOL[(row['outcome'],row['score_type'])]; main=row['scope'].startswith('主分析')
    xs=[];ys=[];nex=0
    for r in mu:
        if main and not r[ECOL[row['outcome']]].startswith('該当'): nex+=1; continue
        x=num(r[mk]); y=num(r[sk])
        if x is None or y is None: nex+=1; continue
        xs.append(x); ys.append(y)
    if int(row['n'])!=len(xs): errs.append('%s/%s/%s n'%(mk,row['outcome'],row['scope']))
    if int(row['excluded'])!=nex: errs.append('%s/%s/%s excluded'%(mk,row['outcome'],row['scope']))
    if int(row['n'])+int(row['excluded'])!=11: errs.append('%s/%s 合計11'%(mk,row['scope']))
    pr=pear(xs,ys); sp=pear(rank(xs),rank(ys)) if len(xs)>=3 else None
    for label,calc,stored,kind in (('pearson',pr,row['pearson'],'pearson'),
                                   ('spearman',sp,row['spearman'],'spearman')):
        if calc is None:
            if stored!='算出不能': errs.append('%s/%s %s should be 算出不能'%(mk,row['scope'],label))
        else:
            if abs(float(stored)-calc)>0.001: errs.append('%s/%s %s %s≠%.3f'%(mk,row['scope'],label,stored,calc))
            checked+=1
        lo,hi=fisher(calc,len(xs),kind)
        slo,shi=row[label+'_ci_low'],row[label+'_ci_high']
        if lo is None:
            if slo!='算出不能' or shi!='算出不能': errs.append('%s/%s %s CI should be 算出不能'%(mk,row['scope'],label))
        else:
            if abs(float(slo)-lo)>0.001 or abs(float(shi)-hi)>0.001:
                errs.append('%s/%s %s CI [%s,%s]≠[%.3f,%.3f]'%(mk,row['scope'],label,slo,shi,lo,hi))
            else: ci_checked+=1
            if float(slo)>float(stored) or float(shi)<float(stored):
                errs.append('%s/%s %s 係数がCIの外'%(mk,row['scope'],label))
    used=[x for x in row['included_municipalities'].split('／') if x and x!='—']
    if len(used)!=int(row['n']): errs.append('%s/%s 使用自治体数'%(mk,row['scope']))
check('n・除外数・Pearson・Spearman・95%%CI・使用自治体が全%d行で一致'%len(an), not errs, str(errs[:6]))
check('95%信頼区間を実際に突合できている（事前登録 §9.2）', ci_checked>0, 'CI突合0件')
# Bonett–Wright (2000): SE = sqrt((1 + rho^2/2)/(n-3))。
# Fieller et al. の sqrt(1.06/(n-3)) と取り違えていないことを、既知値で確認する。
def bw_se(rho,n): return math.sqrt((1.0+rho*rho/2.0)/(n-3))
check('Spearman の SE が Bonett–Wright 式（ρ=0 で 1/√(n-3)）',
      abs(bw_se(0.0,8)-1/math.sqrt(5))<1e-12, '%.6f'%bw_se(0.0,8))
check('Spearman の SE が Fieller 近似（√(1.06/(n-3))）ではない',
      abs(bw_se(0.0,8)-math.sqrt(1.06/5))>1e-6)
check('Spearman の SE が ρ に依存する（Bonett–Wright の特徴）',
      abs(bw_se(0.8,8)-bw_se(0.0,8))>1e-6)
# 保存されている Spearman CI が Bonett–Wright と一致し、Fieller 版とは一致しないこと
def ci_with(se_fn, rho, n):
    z=math.atanh(max(min(rho,0.999999),-0.999999)); se=se_fn(rho,n)
    return (math.tanh(z-1.959964*se), math.tanh(z+1.959964*se))
row=[a for a in an if a['metric']=='dx_info_staff' and a['outcome']=='impl'
     and a['score_type']=='raw' and a['scope'].startswith('感度')][0]
rho=float(row['spearman']); nn=int(row['n'])
bw=ci_with(bw_se,rho,nn); fi=ci_with(lambda r,n: math.sqrt(1.06/(n-3)),rho,nn)
check('保存済み Spearman CI が Bonett–Wright と一致する',
      abs(float(row['spearman_ci_low'])-bw[0])<0.001 and abs(float(row['spearman_ci_high'])-bw[1])<0.001,
      '保存[%s,%s] BW[%.3f,%.3f]'%(row['spearman_ci_low'],row['spearman_ci_high'],bw[0],bw[1]))
check('保存済み Spearman CI が Fieller 近似とは一致しない（取り違えていない）',
      abs(float(row['spearman_ci_low'])-fi[0])>0.001 or abs(float(row['spearman_ci_high'])-fi[1])>0.001,
      'Fieller[%.3f,%.3f]'%(fi[0],fi[1]))
for f in ['tools/build_analysis.py','assets/app.js','tools/test_checks.py','docs/methodology.md']:
    pass
check('SE の式がコード3箇所と methodology で一致している（1.06 版が残っていない）',
      all('1.06/(n-3)' not in txt(f).replace(' ','') or 'Fieller' in txt(f)
          for f in ['tools/build_analysis.py','assets/app.js','tools/test_checks.py']) and
      '(1 + ρ²/2)/(n−3)' in txt('docs/methodology.md'))
check('少なくとも1組の係数を実際に突合できている', checked>0, '突合0件')
check('n+除外=11 がすべての行で成立', all(int(a['n'])+int(a['excluded'])==11 for a in an))

print('\n[9] 同順位（タイ）処理')
check('rank_avg の同順位処理が正しい ([1,2,2,3] → [1,2.5,2.5,4])',
      rank([1,2,2,3])==[1.0,2.5,2.5,4.0], str(rank([1,2,2,3])))
check('rank_avg の3連タイ ([5,5,5] → [2,2,2])', rank([5,5,5])==[2.0,2.0,2.0], str(rank([5,5,5])))
check('Pearson が完全相関で 1.0', abs(pear([1,2,3,4],[2,4,6,8])-1.0)<1e-9)
check('Pearson が完全逆相関で -1.0', abs(pear([1,2,3,4],[8,6,4,2])+1.0)<1e-9)
check('Spearman は単調非線形で 1.0', abs(pear(rank([1,2,3,4]),rank([1,4,9,100]))-1.0)<1e-9)
sens=[a for a in an if a['metric']=='dx_info_staff' and a['score_type']=='raw'
      and a['outcome']=='impl' and a['scope'].startswith('感度')][0]
xs=[num(r['dx_info_staff']) for r in mu if num(r['dx_info_staff']) is not None]
check('感度分析の説明変数に同順位が存在し平均順位で処理されている（14人が2市・8人が2市・6人が2市）',
      len(set(rank(xs)))<len(xs) and int(sens['n'])==len(xs), str(sorted(xs)))

print('\n[10] 主分析と感度分析の分離／被説明変数の設計')
check('主分析と感度分析の両方の行がある',
      any(a['scope'].startswith('主分析') for a in an) and any(a['scope'].startswith('感度') for a in an))
check('感度分析の行に「主結論には用いない」旨の注記がある',
      all('主結論' in a['note'] for a in an if a['scope'].startswith('感度')))
check('主分析の被説明変数は実装成果スコアのみ（総合100点スコアは感度分析限定）',
      all(a['outcome']=='impl' for a in an if a['scope'].startswith('主分析')),
      str(sorted({a['outcome'] for a in an if a['scope'].startswith('主分析')})))
check('総合DXスコアの行はすべて感度分析',
      all(a['scope'].startswith('感度') for a in an if a['outcome']=='total'))
check('総合DXスコアの行に構成概念の重複を明示する注記がある',
      all('重複' in a['note'] for a in an if a['outcome']=='total'))
check('主分析は実装成果スコアの未確認率で除外判定している',
      all(a['excluded']==str(11-int(a['n'])) for a in an if a['scope'].startswith('主分析')))
# n<6 を「主分析」と呼ばない
for a in an:
    pass
bad=[a['scope'] for a in an if a['scope'].startswith('主分析') and 0<int(a['n'])<6 and '探索的' not in a['tier']]
check('n<6 の行は tier が「探索的」になっている（主分析と呼ばない）', not bad, str(bad))
check('tier の語彙が3種類に限定されている',
      all(a['tier'] in ('算出不能','探索的（n<6）','成立（n>=6）') for a in an),
      str(sorted({a['tier'] for a in an})))
check('MIN_N_MAIN=6 が methodology に根拠として明記されている',
      'n ≥ 6' in txt('docs/methodology.md') or 'n≥6' in txt('docs/methodology.md'))
check('n≥6 を「§9.1 が当初から望ましいとした水準」と誤記していない',
      '§9.1 は当初から' not in txt('docs/methodology.md') and
      '§9.1 が望ましいとした' not in (txt('assets/app.js')+txt('index.html')),
      '凍結時の §9.1 に必要標本数の記述は無い')
check('n≥6 が2026-09-17に新設した運用基準であると明記されている',
      '運用上の判定基準' in txt('docs/methodology.md'))
main_rows=[a for a in an if a['scope'].startswith('主分析')]
mn=set(int(a['n']) for a in main_rows)
if mn=={0}:
    check('主分析n=0の行に理由（対象市の指標未取得）が明記されている',
          all('未取得' in a['note'] or '主分析対象' in a['note'] for a in main_rows),
          str([a['note'][:40] for a in main_rows[:2]]))
else:
    # 主分析が算出された場合: 対象市の内訳・除外数が municipalities.csv と一致し、因果否定の注記を持つ
    _el=[r['municipality'] for r in mu if r['impl_main_analysis_eligible'].startswith('該当')]
    check('主分析の対象市が実装成果未確認率30%以下の市と一致している',
          all(a['included_municipalities']=='／'.join(_el) and int(a['n'])==len(_el) for a in main_rows),
          str(sorted({a['included_municipalities'] for a in main_rows})))
    check('主分析の行に「相関は因果を意味しない」注記がある',
          all('因果を意味しない' in a['note'] for a in main_rows))

print('\n[11] UIの表示規律')
js=txt('assets/app.js'); html=txt('index.html')
check('広義指標を「DX担当人数」と表示していない',
      'DX・情報関係業務担当職員数' in js and "label:'DX担当人数'" not in js)
check('広義指標に注釈（DX専任人数とは異なる）がある',
      'DX専任人数とは異なる' in js or 'DX専任人数とは異なる' in html)
check('狭義指標は「参考：DX専任・主担当」と区別表示',
      '参考：DX専任・主担当人数（狭義）' in js)
check('相関は因果を意味しない旨の注記がある', '相関は因果を意味しない' in html)
check('「有意でない＝関係がない」と書いていない',
      not re.search(r'有意でない(ため|ので)?(、)?関係(が|は)(ない|無い)', js+html))
check('外部ライブラリ/CDN参照が無い',
      not re.search(r'<script[^>]+src="https?://', html) and not re.search(r'<link[^>]+href="https?://', html))
check('ファーストビューに11市・広義人員確認数・主分析対象数・Pearson・Spearman・結論がある',
      all(k in js for k in ['調査対象','広義人員データ 確認済み','主分析 対象',
                            'Pearson r','Spearman ρ','現時点の結論']))
check('散布図は対が3件以上のときだけ描画する', 'MIN_N_CALC' in js)
check('n<6 を「主分析」と呼ばず「探索的」と表示する分岐がある',
      'MIN_N_MAIN' in js and '探索的' in js)
check('参考値自治体を主分析対象と混同しない表示分岐がある', 'refOnly' in js or 'is-ref' in js)
check('95%信頼区間を画面に表示している（Fisher z）',
      'fisherCI' in js and '95%CI' in js and 'Bonett' in js)
check('信頼区間が0をまたぐことを明示する表示がある', '0をまたぐ' in js)
check('Spearman を主指標として先に表示している',
      js.index('Spearman ρ<small>（主指標）') < js.index('Pearson r<small>（併記）'))
check('被説明変数に実装成果スコアと総合DXスコアの2層がある',
      '実装成果スコア' in js and '総合DXスコア' in js and 'OUTCOMES' in js)
check('総合DXスコアを主分析に使わない旨がUIに明示されている',
      '構成概念が重複' in js or '構成概念の重複' in js)
check('解釈に重要な注意（未確認≠未実施・有意でない≠関係がない）が常時表示されている',
      '未確認は「取り組んでいない」ことを意味しない' in html and
      '有意でないことは「関係がない」ことを意味しない' in html)
check('ファーストビューで主分析が判定不能であることと、その理由（データ不足）を示す',
      '主分析では判定できない' in js and '判定に必要なデータが揃っていない' in js and '主分析の対' in js)
check('並べ替えはキーボード操作できるボタンで、aria-sort を設定している',
      'class="sortbtn"' in js and 'aria-sort' in js)
check('本文へのスキップリンクとページ内目次がある',
      'class="skip' in html and 'aria-label="ページ内目次"' in html)
check('印刷時に展開式の補足説明を開いて出力する',
      "'beforeprint'" in js and 'details.more' in js and '@media print' in txt('assets/style.css'))
check('index.html に実装成果スコアの定義が書かれている',
      'II 行政手続DX' in html and 'IV-2' in html and '60点' in html)

print('\n[12] 特定の市に特別扱いが無い（注目する市は閲覧者が選択）')
check('強調表示する市をJSに固定していない（FOCUS_CITY・_isFocus の廃止）',
      'FOCUS_CITY' not in js and '_isFocus' not in js and 'function isFocus(' in js)
check('注目する市の判定を評価・統計ロジックに使っていない（JS）',
      not re.search(r'isFocus\([^\n]*(points|\+=|weight|pearson|spearman|fisherCI|pairsFor)', js) and
      'isFocus' not in js[js.index('function pairsFor('):js.index('function strengthWord(')])
# PRESET_PAIRS 以外に市名を直書きしていない
js_wo_pairs=js[:js.index('var PRESET_PAIRS')]+js[js.index('var STATE'):]
check('JSに糸満市の直書きが PRESET_PAIRS 以外に無い', '糸満市' not in js_wo_pairs)
check('事前登録ペア4組が変更されていない',
      re.findall(r"\{a:'([^']+)',\s*b:'([^']+)'", js)==
      [('糸満市','豊見城市'),('沖縄市','うるま市'),('浦添市','宜野湾市'),('石垣市','宮古島市')],
      str(re.findall(r"\{a:'([^']+)',\s*b:'([^']+)'", js)))
check('比較ペアに特別扱い（featured・人員配置検討の主要比較）が無い',
      'featured' not in js and '人員配置検討' not in js+html)
m_sel=re.search(r'<select id="focusSel">(.*?)</select>', html, re.S)
check('「注目する市」セレクトがあり、初期値は全市（強調なし）、市の選択肢はCSVから生成',
      bool(m_sel) and m_sel.group(1).count('<option')==1 and 'value=""' in m_sel.group(1) and
      '全市（強調なし）' in m_sel.group(1) and not any(c in m_sel.group(1) for c in CITIES) and
      'STATE.muni.forEach' in js[js.index('function initFocusPicker('):])
check('旧「糸満市を強調表示」チェックボックスが廃止されている',
      'focusToggle' not in html+js and '糸満市を強調表示' not in html)
check('特定市を前提にした表示文言（本庁・利用主体・糸満市の位置）が無い',
      not any(k in html+js for k in ['本庁','利用主体','糸満市の相対的位置','糸満市の位置']))
check('相対的位置セクションが選択市向けに汎用化されている',
      '選択市の相対的位置' in html and '市を選択すると' in js)
check('URLの city パラメータ（自治体コード）で選択状態を共有できる',
      "FOCUS_PARAM = 'city'" in js and 'pushState' in js and 'popstate' in js and
      'searchParams.delete(FOCUS_PARAM)' in js and 'u.hash' in js)
fa=txt('tools/scoring_facts.py'); ba=txt('tools/build_analysis.py')
check('採点ロジックに糸満市専用の分岐が無い',
      not re.search(r"if\s+.*==\s*'糸満市'.*:\s*\n\s+.*points", fa+ba))
ito_rows=[s for s in sc if s['municipality']=='糸満市']
check('糸満市も他市と同じ21項目・同じmax_pointsで採点されている',
      len(ito_rows)==21 and all(abs(float(s['max_points'])-RMAX[s['item_id']])<1e-9 for s in ito_rows))
check('糸満市のstatus語彙が他市と同一', {s['status'] for s in ito_rows} <= STATUSES)

print('\n[13] 根拠の追跡可能性')
ab=[e for e in ev if e['confidence'] in ('A','B')]
check('確度A・Bの根拠が100件以上', len(ab)>=100, '%d件'%len(ab))
check('確認済み0点の根拠は名指し報告に限る旨が scoring_facts に明記されている',
      '名指し' in txt('tools/scoring_facts.py'))
check('総務省8市の根拠にURLがある',
      all(any(e['municipality']==m and e['field']=='dx_info_staff' and e['source_url'].startswith('http')
              for e in ev) for m in SOUMU))
scored_rows=[s for s in sc if s['status']!='未確認']
check('採点した%d項目すべてに出典URLがある'%len(scored_rows),
      all(s['source_url'].startswith('http') for s in scored_rows),
      str([s['municipality']+s['item_id'] for s in scored_rows if not s['source_url'].startswith('http')][:5]))
check('採点した項目すべてに確度A・Bが付いている',
      all(s['confidence'] in ('A','B') for s in scored_rows),
      str(sorted({s['confidence'] for s in scored_rows})))
check('採点した項目すべてに判定理由（ルーブリック条件への当てはめ）がある',
      all(s['note'].strip() for s in scored_rows))
check('未確認項目は「非実施」と表現していない',
      all('実施していない' not in s['note'] for s in sc))
sev=[e for e in ev if e['evidence_id'].startswith('S')]
retracted=[e for e in sev if e['value'].startswith('未確認（')]
check('採点根拠が evidence.csv へ統合されている（得点%d件＋未確認へ変更した経緯%d件）'%(len(sev)-len(retracted),len(retracted)),
      len(sev)-len(retracted)==len(scored_rows), '%d vs %d'%(len(sev)-len(retracted),len(scored_rows)))
check('未確認へ変更した項目は、採点結果でも未確認・0点で、変更理由が残っている',
      {(e['municipality'],e['field'].split('_')[0]) for e in retracted}=={('うるま市','V-3'),('南城市','II-3'),('那覇市','V-3')} and
      all(st(e['municipality'],e['field'].split('_')[0])=='未確認' and '判定理由' in e['note'] for e in retracted),
      str([(e['municipality'],e['field']) for e in retracted]))
check('evidence_id が一意で、S系の点数が採点結果と一致している',
      len({e['evidence_id'] for e in ev})==len(ev) and
      all(e['value'].startswith('%s/%s点'%(s['points'],s['max_points'])) for s in scored_rows for e in sev
          if e['municipality']==s['municipality'] and e['field'].split('_')[0]==s['item_id']))
check('原資料を確認した行の確認日が、公表日より前になっていない（確認日と公表日の区別）',
      all(e['confirmed_date']=='2027-01-01' for e in ev if 'Issue #10' in e['verification_status']))
check('Deep Research の圧縮CSV表記（S1/S5等のsource_id）をそのまま持ち込んでいない',
      not any(re.match(r'^S\d$', (e['source_name'] or '').strip()) for e in ev))

print('\n[14] 定量実績CSV・採否ログ（採点と別管理）')
om=rd('data/dx_outcome_metrics.csv'); lg=rd('docs/adoption-log.csv')
OM_COLS=['municipality','municipality_code','metric_name','value','unit','period','scope','denominator',
         'measurement_type','source_name','source_url','sheet_or_page','confidence','note']
check('dx_outcome_metrics.csv は所定の14列を先頭に持つ', list(om[0].keys())[:14]==OM_COLS, str(list(om[0].keys())[:14]))
check('dx_outcome_metrics.csv の市名・団体コードが municipalities.csv と一致',
      all(any(m['municipality']==r['municipality'] and m['municipality_code']==r['municipality_code'] for m in mu) for r in om))
check('dx_outcome_metrics.csv の全行に一次資料URL・参照位置・確度A/Bがある',
      all(r['source_url'].startswith('http') and r['sheet_or_page'].strip() and r['confidence'] in ('A','B') for r in om))
check('定量実績CSVを採点・分析の生成元が読み込んでいない（採点と別管理）',
      all('dx_outcome_metrics' not in txt(f) for f in ('tools/build_analysis.py','tools/scoring_facts.py','tools/merge_evidence.py','assets/app.js')))
cand=[r for r in lg if r['report']=='採点候補']
check('採否ログは 事前調査の132候補すべてに判断と理由を持つ',
      len(cand)==132 and all(r['decision'] in ('採用','保留','未確認へ変更') and r['reason'].strip() for r in cand), '%d件'%len(cand))
check('採否ログで保留とした候補は採点結果で未確認または既存点のまま（得点に反映していない）',
      all(r['score_before']==r['score_after'] for r in cand if r['decision']=='保留'),
      str([r['municipality']+r['target'] for r in cand if r['decision']=='保留' and r['score_before']!=r['score_after']]))

check('採否ログの変更後の点数が、採点結果と全件一致している',
      all(r['score_after']=='%s（%s）'%(s['points'],s['status']) for r in lg if r['score_after']
          for s in sc if s['municipality']==r['municipality'] and s['item_id']==r['target']),
      str([(r['municipality'],r['target']) for r in lg if r['score_after'] for s in sc
           if s['municipality']==r['municipality'] and s['item_id']==r['target'] and r['score_after']!='%s（%s）'%(s['points'],s['status'])]))
import hashlib
# 本文・READMEの数値が生成CSVとずれていないこと（手作業の転記漏れ・旧数値の残存を検出する）
_g=lambda v:v.replace('-','−')
def _ci(a,k): return _g('%s [%s, %s]'%(a[k],a[k+'_ci_low'],a[k+'_ci_high']))
rep=txt('docs/okinawa-city-dx-report.md'); rdm=txt('README.md')
bad=[(a['metric'],a['outcome'],a['score_type'],k) for a in an for k in ('pearson','spearman')
     if _ci(a,k).replace('**','') not in rep]
check('レポート本文に相関18通りの係数・信頼区間が現在の値で載っている', not bad, str(bad))
bad=[(a['metric'],k) for a in main_rows if a['score_type']=='raw' for k in ('pearson','spearman') if _ci(a,k) not in rdm]
check('README の主分析の値が現在の値と一致している', not bad, str(bad))
_cnt={k:sum(1 for s in sc if s['status']==k) for k in STATUSES}
check('本文・READMEの得点件数・未確認件数が採点結果と一致している',
      all('| 未確認 | 118件 | **%d件** |'%_cnt['未確認'] in rep and
          '%d件（満点%d・部分点%d・**確認済み0点 %d件**）'%(len(sc)-_cnt['未確認'],_cnt['満点'],_cnt['部分点'],_cnt[CONFIRMED_ZERO]) in d
          for d in (rdm,)) and '未確認%d件を'%_cnt['未確認'] in rep and '未確認%d件を'%_cnt['未確認'] in rdm)
bad=[r['municipality'] for r in mu if '| %s | %s人 | A | %s人 | %s人 | %s | %s |'%(r['municipality'],r['dx_info_staff'],
     format(int(r['population']),','),format(int(r['total_staff']),','),r['dx_info_staff_per_10000_population'],r['dx_info_staff_per_100_staff']) not in rep]
check('本文の人員・人口・職員数の表が municipalities.csv と11市とも一致している', not bad, str(bad))
check('凍結ルーブリックのSHA-256が不変',
      hashlib.sha256(open(os.path.join(ROOT,'data','scoring_rubric.csv'),'rb').read()).hexdigest()=='ecb95d994977eae2401bd8fd66aba2b9b72d8b736c34e64a0fd5d40e952a89e5')
check('公開ファイルに非公開の作業番号・調査用URLが残っていない',
      not any(re.search(r'Issue #5\d|cms\.city|claude\.ai/(?!code)|chatgpt\.com',txt(f)) for f in
              ('README.md','docs/methodology.md','docs/okinawa-city-dx-report.md','docs/sources.md','docs/adoption-log.csv',
               'data/evidence.csv','data/scoring_results.csv','data/dx_outcome_metrics.csv','tools/scoring_facts.py','tools/merge_evidence.py','assets/app.js')))

print('\n' + ('='*60))
if FAIL:
    print('FAILED %d件: %s'%(len(FAIL), FAIL)); sys.exit(1)
print('すべてのチェックに合格しました')
