# -*- coding: utf-8 -*-
"""3回のDeep Researchで一次資料から確認された根拠を evidence.csv へ統合する。
   - 確度A/Bとして引き継ぐのは「一次資料を直接確認し、URLと具体的記載がある」ものに限る
   - 「所在を特定した」「要確認」段階のものはA/Bにしない
   - 既存の同一事項の行は重複追加せず、supersede 注記で新行を指す
"""
import csv, io, os, re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P=os.path.join(ROOT,'data','evidence.csv')
_all=list(csv.DictReader(io.open(P,encoding='utf-8')))
H=list(_all[0].keys())
# 冪等化: 本スクリプトが生成する D/S 系の行は毎回作り直す
rows=[r for r in _all if not re.match(r'^[DS]\d+$', r['evidence_id'])]
CD='2026-09-16'
SZIP='https://www.soumu.go.jp/main_content/001048599.zip'
SNAME='令和6年度 自治体DX・情報化推進概要 個別資料【R06個別資料】（１）自治体DXの推進体制等（市区町村）.xlsx'
NAHA_ORG='https://www.city.naha.okinawa.jp/_res/projects/default_project/_page_/001/003/945/soshikizu.pdf'
NAHA_DX='https://www.city.naha.okinawa.jp/admin/kaikaku/1008233/1004100/1004101.html'
GINO='https://www.city.ginowan.lg.jp/material/files/group/7/r7ginowansisosikizu.pdf'
URA='https://www.city.urasoe.lg.jp/doc/609e70973d59ae2434bfd8c2/file_contents/file_20266291134315_1.pdf'

def R(i,m,f,v,sn,pub,url,st,pd,conf,vs,note):
    return dict(evidence_id=i,municipality=m,field=f,value=v,source_name=sn,publisher=pub,
                source_url=url,source_type=st,published_date=pd,confirmed_date=CD,
                confidence=conf,verification_status=vs,note=note)

new=[]
# --- 総務省 共通指標（広義）: 11市確定 ---
#     D001〜D008（8市）は第3回DRで確認済み。D010〜D012（那覇市・宜野湾市・浦添市）は
#     Issue #10 で原Excelのセルを直接確認し、「不明」から値へ更新した（IDは変えない）。
soumu={'石垣市':(5,1755),'名護市':(14,1757),'糸満市':(6,1758),'沖縄市':(13,1759),
       '豊見城市':(8,1760),'うるま市':(10,1761),'宮古島市':(8,1762),'南城市':(6,1763)}
for i,(m,(v,row)) in enumerate(sorted(soumu.items(), key=lambda kv: kv[1][1]), start=1):
    new.append(R('D%03d'%i, m, 'dx_info_staff', str(v), SNAME, '総務省', SZIP, '8_公的資料',
      '2025-12', 'A', '検証済（第3回DR・一次資料直接確認）',
      'シート1_組織体制（８）DX推進担当課室・情報政策担当課室の職員数。Excel %d行「沖縄県／%s／%d」。基準日2024-04-01。DX専任人数ではなく情報政策担当を含む広義値'%(row,m,v)))
new.append(R('D009','共通','dx_info_staff定義','DX推進担当課室・情報政策担当課室の職員数',
  '令和6年度 自治体DX・情報化推進概要（本文）','総務省','https://www.soumu.go.jp/main_content/001048571.pdf',
  '8_公的資料','2025-12','A','検証済（第3回DR）',
  '基準日2024年4月1日。DX推進専任部署は「企画立案、部門間調整、全体方針・取組の進捗管理等を担う部署」と定義。情報政策担当課室も集計対象のためDX専任人数として扱えない'))
V_CHECKED='検証済（Issue #10・原ファイルのセルを直接確認）'
for i,(m,v,row,extra) in enumerate([('那覇市',36,1753,''),
        ('宜野湾市',12,1754,'デジタル推進係4人等の狭義値（dx_staff）とは定義が異なり、置き換えない'),
        ('浦添市',14,1756,'行政改革推進課5人（DX・BPR統合部署）とは定義が異なり、按分・置き換えをしない')], start=10):
    new.append(R('D%03d'%i, m, 'dx_info_staff', str(v), SNAME, '総務省', SZIP, '8_公的資料','2025-12','A', V_CHECKED,
      ('シート1_組織体制（８）C%d「（５）個別又は全庁的なDX・情報関係業務担当職員数」。Excel %d行「沖縄県／%s／%d」。基準日2024-04-01。DX専任人数ではなく情報政策担当を含む広義値'%(row,row,m,v))
      + (('。'+extra) if extra else '')))
new.append(R('D013','石垣市','external_dx_staff','3',SNAME,'総務省',SZIP,'8_公的資料','2025-12','A',
  '検証済（第3回DR）','シート1_組織体制（４）「CIO、CIO補佐官、CISO以外の外部デジタル人材」に「任用している／人数3」。dx_info_staff 5人との重複有無は資料から不明のため合算しない'))

# --- 那覇市（第2回DR：令和8年度組織図で直接確認） ---
new += [
 R('D020','那覇市','dx_staff','8','令和8年度那覇市組織図','那覇市',NAHA_ORG,'3_組織機構図','2026年度','A',
   '検証済（第2回DR・PDF本文確認）','p.1 市長事務部局「企画調整課 32」「DX推進室 8」。DX専管室の配置人数。BPR主担当の内訳は未公表'),
 R('D021','那覇市','info_policy_dept_staff','23','令和8年度那覇市組織図','那覇市',NAHA_ORG,'3_組織機構図','2026年度','A',
   '検証済（第2回DR・PDF本文確認）','「情報政策課23」「情報化推進G8」「業務管理G8」「標準化G5」。情報システム運用専任23人とは扱わない'),
 R('D022','那覇市','bpr_staff','不明','令和8年度那覇市組織図','那覇市',NAHA_ORG,'3_組織機構図','2026年度','不明',
   '未確認','DX推進室8人のうちBPR主担当が何人かを示す配置表は未公表。按分しない'),
 R('D023','那覇市','population','311916','DXの推進 概要（フッター人口統計）','那覇市',NAHA_DX,'1_自治体公式サイト','2026-08-31','A',
   '検証済（第1回DR）','総人口311,916（うち外国人10,159）令和8年8月末時点。定義（住民基本台帳）と基準日が他市の系列と異なるため、Issue #10 以降は分析に使わない。分析用の人口は D081〜D091（沖縄県推計人口 2024-04-01）'),
 R('D024','那覇市','external_dx_staff','有（人数不明）','DXの推進 概要','那覇市',NAHA_DX,'1_自治体公式サイト','2025-12-24','B',
   '検証済（第1回DR）','「DX推進室にデジタル民間専門人材を受け入れています」。人数記載なし。V-2の採点根拠'),
 R('D025','那覇市','推進本部','那覇市デジタル化推進本部（2021年4月設置）','DXの推進 概要','那覇市',NAHA_DX,'1_自治体公式サイト','2025-12-24','A',
   '検証済（第1回DR）','公式ページで全庁推進体制として言及。設置要綱本文は未確認のためI-3は半点'),
 R('D026','那覇市','オンライン化手続','31手続','DXの推進 概要','那覇市',NAHA_DX,'1_自治体公式サイト','2025-12-24','A',
   '検証済（第1回DR）','情報政策課が情報システム標準化・共通化および行政手続オンライン化31手続を所掌。件数のみのためII-2は半点'),
]
# --- 宜野湾市（第2回DR：令和7年度組織図） ---
new += [
 R('D030','宜野湾市','dx_staff','4','令和7年度宜野湾市行政組織図','宜野湾市',GINO,'3_組織機構図','2025年度','A',
   '検証済（第2回DR・PDF本文確認）','p.1 企画部「デジタル推進課（11）」「デジタル推進係（4）」。2026年度組織図は未公開確認のため前年値を現在値としない'),
 R('D031','宜野湾市','infra_staff','6','令和7年度宜野湾市行政組織図','宜野湾市',GINO,'3_組織機構図','2025年度','A',
   '検証済（第2回DR）','「システム管理係（6）」。情報システム運用・インフラに該当'),
 R('D032','宜野湾市','bpr_staff','4','令和7年度宜野湾市行政組織図','宜野湾市',GINO,'3_組織機構図','2025年度','A',
   '検証済（第2回DR）','「行政経営室（5）」「行政改革推進班（4）」。DX・情シス・BPRを分離できる県内唯一の事例'),
]
# --- 浦添市（第2回DR：令和8年度行政機構図（人数あり）） ---
new += [
 R('D040','浦添市','dx_bpr_combined_staff','5','令和8年度浦添市行政機構図（人数あり）','浦添市',URA,'3_組織機構図','2026年度','A',
   '検証済（第2回DR・PDF本文確認）','p.1 企画部「行政改革推進課5」「行政改革推進係4」。DX・BPR統合部署の総数であり、DX実人数とBPR実人数へ按分してはならない'),
 R('D041','浦添市','info_policy_dept_staff','10','令和8年度浦添市行政機構図（人数あり）','浦添市',URA,'3_組織機構図','2026年度','A',
   '検証済（第2回DR）','「情報政策課10」「情報政策係9」'),
 R('D042','浦添市','dx_org_established','2025-04-01','行政改革推進課','浦添市',
   'https://www.city.urasoe.lg.jp/soshiki/kikakubu/gyoseikaikakusuishinka/','1_自治体公式サイト','2026-04-09','A',
   '検証済（第1回DR）','「組織機構改革により財務部行財政改革推進課と企画部デジタルシティ推進室を統合して令和7年度に設置」。旧evidence E402の不確実性を解消'),
]
# --- うるま市・石垣市・糸満市・名護市ほか（第1回DR） ---
new += [
 R('D050','うるま市','推進本部','DX推進本部（本部長＝CIO）','うるま市DX推進本部設置要綱','うるま市',
   'https://www1.g-reiki.net/uruma/reiki_honbun/r170RG00002011.html','1_自治体公式サイト','不明','A',
   '検証済（第1回DR・要綱本文確認）','第4条「本部長は最高情報統括責任者(CIO)」第9条「庶務は総務部DX推進課において処理」。I-3満点の根拠'),
 R('D051','うるま市','bpr_department','行政マネジメント課／事務事業イノベーション推進室','各課のご案内','うるま市',
   'https://www.city.uruma.lg.jp/1001004000/contents/863.html','1_自治体公式サイト','不明','A',
   '検証済（第1回DR）','行政マネジメント課が定員管理・行革を分離所管。第2回DRで令和8年度機構図に事務事業イノベーション推進室を確認'),
 R('D052','石垣市','dx_department','企画部 DX推進課','令和8年度組織機構図','石垣市',
   'https://www.city.ishigaki.okinawa.jp/soshiki/index.html','3_組織機構図','2026-06-25','A',
   '検証済（第1回DR）','企画部内にDX推進課を確認（旧DX課）。ただし機構図に人数記載なしを第2回DRで確認'),
 R('D053','石垣市','dx_plan','石垣市デジタル化推進計画（令和4年4月）','石垣市デジタル化推進計画','石垣市',
   'https://www.city.ishigaki.okinawa.jp/material/files/group/1/dx_plan.pdf','2_DX推進計画','2022-04','A',
   '検証済（第1回DR）','企画部DX課名義で策定。計画期間は未確認のためI-2（現行性）は未確認'),
 R('D054','糸満市','dx_plan','糸満市ＤＸ推進方針','糸満市ＤＸ推進方針','糸満市',
   'https://www.city.itoman.lg.jp/soshiki/8/22449.html','2_DX推進計画','不明','A',
   '検証済（第1回DR）','企画部情報政策課が策定・公表。I-1満点の根拠'),
 R('D055','名護市','bpr_department','総務部 業務改善推進室','業務改善推進室','名護市',
   'https://www.city.nago.okinawa.jp/soshiki/soumubu/gyoumukaizensuishin/','1_自治体公式サイト','不明','B',
   '検証済（第1回DR）','業務改善・庁内DX推進・個人番号制度総括を所掌。配置人数は未公表（内線番号は人数根拠に採用しない）'),
 R('D056','沖縄市','dx_department','DX戦略室（DX推進課／情報システム課）','組織一覧','沖縄市',
   'https://www.city.okinawa.okinawa.jp/k010-003/shiseijouhou/gaiyou/soshikiannai/organize/index.html','3_組織機構図','不明','A',
   '検証済（第1回DR）','DX推進と情報システム運用を組織的に分離。第2回DRで令和8年度組織図に人数記載なしを確認'),
 R('D057','南城市','dx_org_established','2022-04-01','《令和4年4月より》DX推進課の新設','南城市',
   'https://www.city.nanjo.okinawa.jp/shisei/gyoukaku/1648425409/1648424956/','1_自治体公式サイト','2022-04','A',
   '検証済（第1回DR）','基幹システム・ネットワーク・DX推進・マイナンバーを一課で所管（情報システム運用一体型）'),
]
# --- 人数記載が「無い」ことを確認した否定的証拠（重要：未調査と区別する） ---
neg=[('石垣市','令和8年度組織機構図','https://www.city.ishigaki.okinawa.jp/material/files/group/4/R8d_ippan_yosan.pdf'),
     ('沖縄市','令和8年度沖縄市組織図','https://www.city.okinawa.okinawa.jp/documents/1742/r08soshikizu.pdf'),
     ('豊見城市','令和8年度豊見城市行政機構','https://www.city.tomigusuku.lg.jp/material/files/group/4/R80401-gyouseikikou.pdf'),
     ('宮古島市','令和8年度宮古島市行政機構図','https://www.city.miyakojima.lg.jp/soshiki/files/R8kikouzu.pdf'),
     ('南城市','南城市組織図','https://www.city.nanjo.okinawa.jp/userfiles/files/R6soshiki_1.pdf')]
for i,(m,t,u) in enumerate(neg, start=60):
    new.append(R('D%03d'%i, m, '課別職員数（自治体資料）','記載なし（確認済）', t, m, u, '3_組織機構図','不明','A',
      '検証済（第2回DR・本文確認）','当該機構図の本文に課・係別の人数記載が無いことを確認した。未調査ではない。過年度版からの転用・推計は行わない'))

# --- Issue #10: 普通会計職員数・人口（11市・同一統計・同一基準日） ---
TEIIN='https://www.soumu.go.jp/main_content/000983633.xlsx'
POPX='https://www.pref.okinawa.jp/toukeika/estimates/2024/pop202404.xls'
ORDER11=['那覇市','宜野湾市','石垣市','浦添市','名護市','糸満市','沖縄市','豊見城市','うるま市','宮古島市','南城市']
staff=[2160,683,473,749,573,422,955,440,828,613,313]
popu=[310431,99904,47231,115094,64006,61062,141625,64851,126730,52448,45734]
for i,(m,v) in enumerate(zip(ORDER11,staff)):
    new.append(R('D%03d'%(70+i), m, 'total_staff', str(v), '令和6年地方公共団体定員管理調査 市区町村別データ（000983633.xlsx）',
      '総務省', TEIIN, '8_公的資料', '2024-12', 'A', V_CHECKED,
      'シート「掲載データ」J%d（普通会計計）。基準日2024-04-01。公営企業等会計部門の職員を含まない。掲載ページ https://www.soumu.go.jp/main_sosiki/jichi_gyousei/c-gyousei/teiin/251225data.html'%(1688+i)))
for i,(m,v) in enumerate(zip(ORDER11,popu)):
    new.append(R('D%03d'%(81+i), m, 'population', str(v), '沖縄県推計人口（令和6年4月1日現在）市町村別人口（pop202404.xls）',
      '沖縄県企画部統計課', POPX, '8_公的資料', '2024-04', 'A', V_CHECKED,
      'C%d（総数）。基準日2024-04-01。国勢調査を基礎とする推計人口であり、住民基本台帳人口とは一致しない。11市を同一統計・同一基準日で取得'%(15+i)))
new.append(R('D092','共通','population定義','沖縄県推計人口（2024-04-01）を11市共通の人口として採用',
  '沖縄県推計人口（令和6年4月1日現在）','沖縄県企画部統計課', POPX, '8_公的資料','2024-04','A', V_CHECKED,
  '広義人員・普通会計職員数の基準日（2024-04-01）に合わせた。別案の住民基本台帳人口（2024-01-01、総務省 000959256.xlsx F2242〜F2252）は基準日が3か月ずれるため採用せず、系列を混ぜない'))

# 旧行の supersede 注記
sup={'E402':'D042','E101':'D020','E102':'D021','E701':'D056','E903':'D050','E902':'D051',
     'E301':'D052','E302':'D053','E602':'D054','E501':'D055','E1101':'D057','E107':'D024'}
for r in rows:
    if r['evidence_id'] in sup:
        mark='※%s で一次資料確認済（確度更新）'%sup[r['evidence_id']]
        if mark not in r['note']:
            r['note']=(r['note']+' ／ ').strip()+mark

# --- 採点根拠（S系）: 凍結ルーブリックで確定した項目を evidence へ正式統合 --------
#     Deep Research 本文の得点候補は使わず、tools/scoring_facts.py で
#     証拠 → ルーブリック条件 → 点数 の順に正式化した結果だけを取り込む。
import sys
sys.path.insert(0, os.path.join(ROOT,'tools'))
from scoring_facts import FACTS, MUNIS
rubric=list(csv.DictReader(io.open(os.path.join(ROOT,'data','scoring_rubric.csv'),encoding='utf-8')))
RMAX={r['item_id']:float(r['max_points']) for r in rubric}
RNAME={r['item_id']:r['item_name'] for r in rubric}
ORDER=[r['item_id'] for r in rubric]
# S系のID互換: 既存113件（BASE_KEYS）は従来どおり 市×項目 の順に S001〜 を振り、
# Issue #10 で新たに確定した項目はその後ろに同じ順序で続ける。既存IDは動かない。
from scoring_facts import BASE_KEYS, CHANGES, RETRACTED
V_OLD='検証済（第1〜5回DRの証拠をルーブリックで再判定）'
sn=0
for batch in (True, False):
    for m in MUNIS:
        for iid in ORDER:
            if ((m,iid) in BASE_KEYS) != batch: continue
            f=FACTS.get((m,iid))
            if f is None and (m,iid) in RETRACTED:
                # 得点を取り消した項目も、IDと経緯を残すため行を消さない
                f=RETRACTED[(m,iid)]; sn+=1
                new.append(R('S%03d'%sn, m, '%s_%s'%(iid,RNAME[iid]), '未確認（%g/%g点から変更）'%(f['old_points'],RMAX[iid]),
                    f['source_title'], '総務省・デジタル庁等', f['source_url'], '9_採点根拠', f['published'], '不明', f['verified'],
                    '%s ／ 判定理由: %s' % (f['evidence'], f['note'])))
                continue
            if f is None: continue
            sn+=1
            pts=f['points']; mx=RMAX[iid]
            st='満点' if pts>=mx else ('部分点' if pts>0 else '確認済み0点')
            note='%s ／ 判定理由: %s' % (f['evidence'], f['note'])
            if (m,iid) in CHANGES: note += ' ／ 変更履歴（Issue #10）: ' + CHANGES[(m,iid)]
            new.append(R('S%03d'%sn, m, '%s_%s'%(iid,RNAME[iid]), '%g/%g点・%s'%(pts,mx,st),
                f['source_title'], m if not f['source_url'].startswith('https://www.soumu') and
                not f['source_url'].startswith('https://www.digital') and
                not f['source_url'].startswith('https://www.lg-waps') else '総務省・デジタル庁等',
                f['source_url'], '9_採点根拠', f.get('published','不明'), f['confidence'],
                f.get('verified', V_OLD), note))

# 確認日: 2027-01-01 に原資料を開いて確認した行は、その日付を入れる（公表日・基準日とは別）
CD_CHECKED='2027-01-01'
for r in new:
    if r['verification_status'].startswith('検証済（Issue #10'): r['confirmed_date']=CD_CHECKED

out=rows+new
with io.open(P,'w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=H); w.writeheader(); w.writerows(out)
print('evidence.csv: %d行 → %d行（+%d）'%(len(rows),len(out),len(new)))
import collections
print('確度分布:',dict(collections.Counter(r['confidence'] for r in out)))
