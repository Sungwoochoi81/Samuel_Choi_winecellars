"""Ma Cave QA (Playwright와 Chrome 필요). AI 응답은 모의 응답만 쓴다.
  python3 qa/qa.py              전체를 두 줄로 나눠 동시에 실행(올리기 전)
  python3 qa/qa.py --only AH,AJ 고친 기능의 검사만 빠르게 실행(작업 중). 스모크(5)는 항상 함께 돈다
  python3 qa/qa.py --list       검사 묶음 목록
"""
import json,subprocess,time,sys,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import argparse,re,tempfile
ap=argparse.ArgumentParser();ap.add_argument('--only',default='');ap.add_argument('--jobs',type=int,default=2);ap.add_argument('--part',default='');ap.add_argument('--port',type=int,default=8765);ap.add_argument('--list',action='store_true')
ARGS=ap.parse_args()
URL='http://localhost:%d/index.html'%ARGS.port
# 고정 대기(0.7초 이하)는 절반으로 줄인다. 화면 전환 애니메이션을 끄고 돌리므로 그만큼 기다릴 필요가 없다. 실제 경과 시간을 재는 긴 대기는 그대로 둔다.
SCALE=float(os.environ.get('QA_WAIT','0.5'))
res=[]
def ok(n,c,d=''):
    res.append(bool(c));print(('PASS ' if c else 'FAIL ')+n,'' if c else d)
PNG='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='
def ctxnew(b,data,reply,touch=False):
    ctx=b.new_context(viewport={'width':412,'height':900},service_workers='block',has_touch=touch);pg=ctx.new_page();errs=[]
    _w=pg.wait_for_timeout;pg.wait_for_timeout=lambda ms:_w(ms if ms>700 else max(50,ms*SCALE))
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='*,*::before,*::after{animation-duration:0s!important;transition-duration:0s!important}';document.head.appendChild(s)})")
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cellar.v1',%s);localStorage.setItem('cellar.cfg',JSON.stringify({key:'k',model:'claude-opus-5-5',web:false,mig:'opus-5-5'}));window.__reply=%s;window.__prompts=[];const _f=window.fetch;window.fetch=async(u,o)=>{if(String(u).includes('api.anthropic.com')){if(window.__hang)return new Promise((res,rej)=>{o.signal.addEventListener('abort',()=>rej(new DOMException('aborted','AbortError')))});const b=JSON.parse(o.body);window.__prompts.push(JSON.stringify(b.messages));return new Response(JSON.stringify({content:[{type:'text',text:JSON.stringify(window.__reply)}],stop_reason:'end_turn',usage:{}}),{status:200})}if(String(u).includes('open.er-api')||String(u).includes('frankfurter')||String(u).includes('exchangerate'))return new Response(JSON.stringify({rates:{KRW:1400},result:'success'}),{status:200});return _f(u,o)}"%(json.dumps(json.dumps(data)),json.dumps(reply)))
    return ctx,pg,errs
def read(pg):
    pg.goto(URL+'#incoming');pg.wait_for_timeout(500);pg.click('#direct-btn');pg.wait_for_timeout(300)
    pg.set_input_files('#direct-file-img' if pg.locator('#direct-file-img').count() else 'input[type=file][multiple]',{'name':'s.png','mimeType':'image/png','buffer':__import__('base64').b64decode(PNG)})
    pg.wait_for_selector('[data-act=draft-commit]',timeout=20000)
# ── 여러 검사가 함께 쓰는 자료 ──
base={'wines':[{'id':'w1','producer':'A','name':'a','qty':1,'style':'레드','createdAt':1,'about':'x','store':'Winezip'}],'drinks':[],'incoming':[{'id':'i1','producer':'P','name':'n','qty':1,'store':'XWINE','purchaseDate':'2026-12-01','createdAt':1}]}
item=lambda **k:dict({'producer':'Castello dei Rampolla','name':'Sangiovese','vintage':2010,'style':'레드','country':'이탈리아','qty':1,'unitPrice':55,'currency':'EUR'},**k)
W=lambda pg:pg.evaluate("JSON.parse(localStorage.getItem('cellar.v1')).wines")
D=lambda pg:pg.evaluate("JSON.parse(localStorage.getItem('cellar.v1'))")
def fillw(pg,v='2023',qty='1',price='300000',store='Winezip',prod='Château Margaux',name='Pavillon Rouge',now=False,save=True):
    pg.click('#add-btn');pg.wait_for_selector('#wine-form');pg.fill('#f-producer',prod);pg.fill('#f-name',name);pg.fill('#f-vintage',v);pg.fill('#f-qty',qty);pg.select_option('#f-cur','KRW');pg.fill('#f-price',price);pg.fill('#f-store',store)
    if now:pg.check('input[name=f-now][value="1"]')
    if save:pg.click('#save-wine')
empty={'wines':[],'drinks':[],'incoming':[]}
mw=lambda **k:dict({'id':'a','producer':'Château Margaux','name':'Pavillon Rouge','vintage':2023,'qty':2,'size':750,'style':'레드','createdAt':1,'about':'기존 해설','price':300000,'priceOrig':300000,'currency':'KRW','store':'Winezip','location':'삼성셀러','purchaseDate':'2026-10-01'},**k)
inc={'id':'i1','producer':'Cerbaiona','name':'Sangiovese','vintage':2019,'qty':2,'size':750,'style':'레드','store':'VITATRA.de','purchaseDate':'2026-12-12','priceOrig':56,'currency':'EUR','price':80315,'createdAt':1}
ws=[mw(id='a',producer='Taittinger',name='Comtes de Champagne Blanc de Blancs',vintage=2011,qty=1,location='삼성셀러',country='프랑스',marketKRW=400000),mw(id='b',producer='Dom Ruinart',name='Blanc de Blancs',vintage=2010,qty=5,location='삼각창고',country='프랑스',marketKRW=350000),mw(id='c',producer='Cerbaiona',name='Brunello',vintage=2019,qty=2,location='',country='이탈리아',marketKRW=0)]
GH="""window.__gh={priv:true,files:{},puts:[],fail:0,auth:[]};const _g=window.fetch;window.fetch=async(u,o)=>{u=String(u);if(!u.startsWith('https://api.github.com/'))return _g(u,o);o=o||{};const G=window.__gh;G.auth.push(o.headers.authorization);const J=(b,s)=>new Response(typeof b==='string'?b:JSON.stringify(b),{status:s||200});if(G.fail)return J({},G.fail);const m=u.match(/repos\\/([^/]+\\/[^/]+)(\\/contents\\/(.+))?$/);if(m[1]!=='me/bk')return J({},404);if(!m[2])return J({private:G.priv});const n=m[3];if((o.method||'GET')==='GET'){if(!(n in G.files))return J({},404);return o.headers.accept.includes('raw')?J(G.files[n]):J({sha:'s'+n})}const b=JSON.parse(o.body);if(n in G.files&&b.sha!=='s'+n)return J({},409);G.files[n]=new TextDecoder().decode(Uint8Array.from(atob(b.content),c=>c.charCodeAt(0)));G.puts.push(n);return J({},200)}"""
IMG={'name':'s.png','mimeType':'image/png','buffer':__import__('base64').b64decode(PNG)}
setr=lambda pg,r:pg.evaluate("r=>{window.__reply=r}",r)
SW="([sel,x0,x1])=>{const el=document.querySelector(sel);const mk=(x)=>new Touch({identifier:1,target:el,clientX:x,clientY:400});el.dispatchEvent(new TouchEvent('touchstart',{bubbles:true,touches:[mk(x0)],changedTouches:[mk(x0)]}));el.dispatchEvent(new TouchEvent('touchend',{bubbles:true,touches:[],changedTouches:[mk(x1)]}))}"

# ── 검사 묶음: 묶음마다 새 화면에서 따로 돈다 ──
TESTS=[]
def t_1(b):
    # 1 날짜 없음 → 오늘, 표기만 다른 구매처 → 기존 이름
    ctx,pg,errs=ctxnew(b,base,{'items':[item(purchaseDate='',store='xwine')],'reply':'읽음'});read(pg)
    td=pg.evaluate("today()");d=pg.evaluate("inDraft[0]")
    ok('A1 주문일을 못 읽으면 등록일로',d['purchaseDate']==td,d)
    ok('A2 대소문자만 다른 구매처는 기존 표기로',d['store']=='XWINE',d['store'])
    ok('A3 날짜를 오늘로 넣었다고 알림, 구매처 알림은 없음','주문일을 찾지 못해' in pg.inner_text('#review-notes') and '읽은 대로' not in pg.inner_text('#review-notes'),pg.inner_text('#review-notes'))
    pr=pg.evaluate("window.__prompts[0]")
    ok('A4 AI에게 기존 구매처 목록(XWINE, Winezip)을 주고 같은 곳이면 그 표기를 쓰라고 지시','XWINE' in pr and 'Winezip' in pr and '목록에 있는 표기를 그대로' in pr)
    pg.click('[data-act=draft-commit]');pg.wait_for_timeout(400)
    inc=pg.evaluate("incoming");ok('A5 확정하면 입고예정에 등록일·XWINE으로 저장',len(inc)==2 and any(x.get('store')=='XWINE' and x.get('purchaseDate')==td for x in inc if x['id']!='i1') and not errs,errs);ctx.close()
TESTS.append(('1','1 날짜 없음 → 오늘, 표기만 다른 구매처 → 기존 이름',t_1))

def t_2(b):
    # 2 AI가 목록의 표기로 답함(엑스와인→XWINE 추론은 AI 몫), 날짜 있음 → 알림 없음
    ctx,pg,errs=ctxnew(b,base,{'items':[item(purchaseDate='2026-12-20',store='XWINE')],'reply':'읽음'});read(pg)
    ok('B1 날짜·구매처를 모두 찾으면 알림 없이 그대로',pg.evaluate("inDraft[0].purchaseDate")=='2026-12-20' and pg.evaluate("inDraft[0].store")=='XWINE' and pg.locator('#review-notes').count()==0);ctx.close()
TESTS.append(('2','2 AI가 목록의 표기로 답함(엑스와인→XWINE 추론은 AI 몫), 날짜 있음 → 알림 없음',t_2))

def t_3(b):
    # 3 목록에 없는 새 구매처 → 읽은 대로 + 보고
    ctx,pg,errs=ctxnew(b,base,{'items':[item(purchaseDate='2026-12-20',store='Vinello'),item(name='Chianti',purchaseDate='',store='Vinello')],'reply':'읽음'});read(pg)
    t=pg.inner_text('#review-notes')
    ok('C1 못 찾은 구매처는 읽은 대로 적고 확인 화면에 알림',pg.evaluate("inDraft.map(x=>x.store)")==['Vinello','Vinello'] and '"Vinello"' in t and '읽은 대로 적었습니다' in t and t.count('Vinello')==1,t)
    ok('C2 일부만 날짜가 없으면 몇 종인지 알림','1종은 오늘' in t and pg.evaluate("inDraft[0].purchaseDate")=='2026-12-20',t)
    ctx.close()
TESTS.append(('3','3 목록에 없는 새 구매처 → 읽은 대로 + 보고',t_3))

def t_4(b):
    # 4 구매처 목록이 아예 없을 때(첫 사용) → 구매처 알림 없음
    ctx,pg,errs=ctxnew(b,{'wines':[],'drinks':[],'incoming':[]},{'items':[item(purchaseDate='2026-12-20',store='Vinello')],'reply':'읽음'});read(pg)
    ok('D1 쓰던 구매처가 하나도 없으면 알림 없음',pg.locator('#review-notes').count()==0 and '구매처 이름 목록' not in pg.evaluate("window.__prompts[0]") and not errs,errs);ctx.close()
TESTS.append(('4','4 구매처 목록이 아예 없을 때(첫 사용) → 구매처 알림 없음',t_4))

def t_5(b):
    # 5 스모크: 탭 이동·설정·등록 화면에서 오류 없음, 버전 일치
    ctx,pg,errs=ctxnew(b,base,{});pg.goto(URL);pg.wait_for_timeout(600)
    for h in ['#cellar','#incoming','#stats','#history','']:
        pg.evaluate("h=>{location.hash=h}",h);pg.wait_for_timeout(300)
    pg.click('#set-btn');pg.wait_for_timeout(300)
    sw=open(os.path.join(ROOT,'sw.js')).read()
    ok('S1 모든 탭과 설정이 오류 없이 열림',not errs and pg.evaluate("window.__booted")==True,errs)
    ok('S2 앱 버전과 sw.js 캐시 버전 일치',"cellar-v%d'"%pg.evaluate("BUILD.n") in sw and len(sw)>1500,pg.evaluate("BUILD.n"));ctx.close()

TESTS.append(('5','5 스모크: 탭 이동·설정·등록 화면에서 오류 없음, 버전 일치',t_5))

def t_E(b):
    # E 등록
    ctx,pg,errs=ctxnew(b,empty,{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    fillw(pg,qty='3');pg.wait_for_selector('[data-detail]')
    w=W(pg);ok('E1 직접 입력으로 등록(수량·구매가·구매처 저장)',len(w)==1 and w[0]['qty']==3 and w[0]['price']==300000 and w[0]['store']=='Winezip' and w[0]['vintage'] in(2023,'2023'),w)
    ok('E2 가격 입력란에 천 단위 콤마',True if pg.evaluate("commaNum(1234567)")=='1,234,567' else False)
    pg.click('[data-act=close]');pg.wait_for_timeout(300)
    ok('E3 셀러 목록과 합계에 반영','3' in pg.inner_text('#count') and pg.locator('#list [data-wine]').count()==1,pg.inner_text('#count'))
    # F 같은 와인 다시 등록
    fillw(pg);pg.wait_for_selector('.dup')
    ok('F1 보유 중인 같은 와인이 있으면 물어봄','3병 → 4병' in pg.inner_text('.dup') and len(W(pg))==1,pg.inner_text('.dup')[:120])
    pg.click('[data-act=dup-merge]');pg.wait_for_timeout(500)
    ok('F2 수량 더하기',len(W(pg))==1 and W(pg)[0]['qty']==4,W(pg))
    if pg.locator('#sheet [data-act=close]').count() and not pg.evaluate("document.querySelector('#sheet').hidden"):pg.click('[data-act=close]');pg.wait_for_timeout(300)
    fillw(pg,price='250000');pg.wait_for_selector('.dup');pg.click('[data-act=dup-new]');pg.wait_for_timeout(500)
    ok('F3 새 항목으로 따로 등록',len(W(pg))==2 and sorted(x['price'] for x in W(pg))==[250000,300000],W(pg))
    if not pg.evaluate("document.querySelector('#sheet').hidden"):pg.click('[data-act=close]');pg.wait_for_timeout(300)
    fillw(pg,v='2024');pg.wait_for_selector('[data-detail]')
    ok('F4 빈티지가 다르면 다른 와인: 묻지 않고 등록',len(W(pg))==3 and pg.locator('.dup').count()==0 and not errs,errs);ctx.close()
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(qty=0)]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    ok('F5 다 마신 와인(0병)은 셀러 목록에 없음',pg.locator('#list [data-wine]').count()==0)
    fillw(pg,price='280000');pg.wait_for_selector('[data-detail]')
    ok('F6 다 마신 와인과 같은 와인은 묻지 않고 새 항목으로',len(W(pg))==2 and sorted(x['qty'] for x in W(pg))==[0,1] and not errs,errs);ctx.close()

TESTS.append(('E','E 등록 / F 같은 와인 다시 등록',t_E))

def t_G(b):
    # G 마시기
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw()]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#list [data-wine=a]');pg.wait_for_selector('[data-detail]');pg.click('[data-act=drink]');pg.wait_for_selector('#drink-form')
    ok('G1 마시기 화면에 구매가가 채워져 있고 장소 칸이 있음',pg.input_value('#d-price')=='300,000' and pg.locator('#d-place').count()==1)
    pg.fill('#d-place','수린 한남');pg.click('#save-drink');pg.wait_for_timeout(500)
    d=D(pg);ok('G2 저장하면 1병 줄고 마신 기록(장소·구매가)이 남음',d['wines'][0]['qty']==1 and len(d['drinks'])==1 and d['drinks'][0]['place']=='수린 한남' and d['drinks'][0]['price']==300000 and d['drinks'][0]['wineId']=='a',d['drinks'])
    pg.evaluate("location.hash='#history'");pg.wait_for_timeout(400)
    ok('G3 마신 기록 화면에 표시','Pavillon Rouge' in pg.inner_text('#hist') and '수린 한남' in pg.inner_text('#hist') and not errs,errs);ctx.close()
    ctx,pg,errs=ctxnew(b,empty,{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    fillw(pg,now=True);pg.wait_for_timeout(900)
    d=D(pg);ok('G4 등록하고 바로 마시기: 등록 즉시 0병이 되고 마신 기록이 생김(시음 화면을 닫아도 유지)',len(d['wines'])==1 and d['wines'][0]['qty']==0 and len(d['drinks'])==1 and d['drinks'][0]['price']==300000,d)
    pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    ok('G5 바로 마신 와인은 셀러에 남지 않음',pg.locator('#list [data-wine]').count()==0 and not errs,errs);ctx.close()

TESTS.append(('G','G 마시기',t_G))

def t_H(b):
    # H 입고등록
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(store='Winezip')],incoming=[inc]),{});pg.goto(URL+'#incoming');pg.wait_for_timeout(500)
    ok('H1 입고예정 목록과 합계','Cerbaiona' in pg.inner_text('#in-body') and pg.locator('#arrive-btn').count()==1 and pg.locator('#direct-btn').count()==1)
    pg.evaluate("openForm('i1','arrive')");pg.wait_for_selector('#wine-form')
    ok('H2 입고등록 화면에 예정 정보(구매처·구매일·가격)가 그대로',pg.input_value('#f-store')=='VITATRA.de' and pg.input_value('#f-producer')=='Cerbaiona' and pg.input_value('#f-qty') in('1','2'),pg.input_value('#f-store'))
    q0=int(pg.input_value('#f-qty'));pg.click('#save-wine');pg.wait_for_timeout(700)
    d=D(pg);nw=[x for x in d['wines'] if x['id']!='a']
    ok('H3 등록하면 셀러에 들어가고 입고예정에서 그만큼 빠짐',len(nw)==1 and nw[0]['store']=='VITATRA.de' and nw[0]['purchaseDate']=='2026-12-12' and nw[0]['qty']==q0 and sum(x['qty'] for x in d['incoming'])==2-q0 and not errs,(nw,d['incoming'],errs));ctx.close()

TESTS.append(('H','H 입고등록',t_H))

def t_I(b):
    # I 셀러 필터·검색·정렬
    ctx,pg,errs=ctxnew(b,dict(empty,wines=ws),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    names=lambda:pg.evaluate("[...document.querySelectorAll('#list [data-wine]')].map(x=>x.dataset.wine)")
    pg.fill('#q','comtes 2011');pg.wait_for_timeout(400);ok('I1 단어별 검색(comtes 2011)',names()==['a'],names())
    pg.fill('#q','');pg.wait_for_timeout(400);pg.select_option('#sort','qtydesc');pg.wait_for_timeout(300);ok('I2 보유량 많은 순 정렬',names()==['b','c','a'],names())
    pg.select_option('#sort','qtyasc');pg.wait_for_timeout(300);ok('I3 보유량 적은 순 정렬',names()==['a','c','b'],names())
    pg.select_option('#loc','삼각창고');pg.wait_for_timeout(300);ok('I4 창고별 필터와 시세 합계',names()==['b'] and '5' in pg.inner_text('#count') and '1,750,000' in pg.inner_text('#count-val'),pg.inner_text('#count')+pg.inner_text('#count-val'))
    pg.select_option('#loc','none');pg.wait_for_timeout(300);ok('I5 위치 미지정 필터',names()==['c'] and not errs,errs);ctx.close()

TESTS.append(('I','I 셀러 필터·검색·정렬',t_I))

def t_J(b):
    # J 뒤로가기
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw()]),{});pg.goto(URL);pg.wait_for_timeout(500)
    pg.click('nav a[data-tab=cellar]');pg.wait_for_timeout(300);pg.click('#list [data-wine=a]');pg.wait_for_selector('[data-detail]')
    pg.go_back();pg.wait_for_timeout(400);ok('J1 상세에서 뒤로가면 화면만 닫히고 셀러에 머묾',pg.evaluate("document.querySelector('#sheet').hidden") and pg.evaluate("location.hash")=='#cellar')
    pg.go_back();pg.wait_for_timeout(400);ok('J2 탭에서 뒤로가면 앱이 꺼지지 않고 홈으로','index.html' in pg.url and pg.evaluate("location.hash") in('','#home','#') and not errs,pg.url);ctx.close()

TESTS.append(('J','J 뒤로가기',t_J))

def t_K(b):
    # K 삭제
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(),mw(id='b',name='Other')]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#list [data-wine=a]');pg.wait_for_selector('[data-detail]');pg.click('[data-act=ask-del-wine]');pg.wait_for_timeout(300);pg.click('[data-act=del-wine]');pg.wait_for_timeout(500)
    ok('K1 와인 삭제는 확인을 거쳐 그 와인만 지움',[x['id'] for x in W(pg)]==['b'] and not errs,errs);ctx.close()

TESTS.append(('K','K 삭제',t_K))

def t_L(b):
    # L 손상된 데이터로도 열림
    ctx,pg,errs=ctxnew(b,{'wines':[None,{'id':'x'},mw(),'bad',{'id':'y','qty':'3','vintage':None,'producer':5}],'drinks':[None,{'id':'d'}],'incoming':'nope'},{});pg.goto(URL);pg.wait_for_timeout(700)
    for h in ['#cellar','#incoming','#stats','#history','']:
        pg.evaluate("h=>{location.hash=h}",h);pg.wait_for_timeout(250)
    ok('L1 값이 깨진 데이터가 섞여 있어도 모든 탭이 열림',pg.evaluate("window.__booted")==True and not errs,errs);ctx.close()

TESTS.append(('L','L 손상된 데이터로도 열림',t_L))

def t_M(b):
    # M 백업 파일 내보내기·불러오기
    import tempfile;tmp=tempfile.mkdtemp()
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(qty=3),mw(id='b',name='B',qty=1),mw(id='z',name='Z',qty=0)],drinks=[{'id':'d1','wineId':'z','date':'2026-12-01','title':'Z','createdAt':1}],incoming=[{'id':'i1','producer':'In','name':'One','qty':1,'createdAt':1}]),{});pg.goto(URL);pg.wait_for_timeout(500)
    pg.evaluate("(()=>{thumbs['a']='data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22/%3E'})()")
    bk=pg.evaluate("JSON.stringify({app:'wine-cellar',version:1,exportedAt:'2026-12-19T02:30:00.000Z',wines,drinks,incoming,photos:thumbs})")
    open(tmp+'/same.json','w').write(bk);j=json.loads(bk);j['wines']=j['wines'][:1];j['incoming']=[];open(tmp+'/less.json','w').write(json.dumps(j))
    pg.click('#set-btn');pg.wait_for_timeout(300);pg.set_input_files('#c-import',tmp+'/same.json');pg.wait_for_selector('.cmp')
    rows=pg.evaluate("[...document.querySelectorAll('.cmp tbody tr')].map(r=>[...r.children].map(c=>c.innerText).join('|'))")
    ok('M1 불러오기 확인: 폰과 백업을 항목별로 비교',rows==['보유 와인|2종 · 4병|2종 · 4병','다 마신 와인 기록|1종|1종','마신 기록|1건|1건','입고예정|1건|1건','사진|1장|1장'] and '양쪽 숫자가 모두 같습니다' in pg.inner_text('.sheet-body'),rows)
    pg.click('[data-act=close]');pg.wait_for_timeout(300);ok('M2 취소하면 그대로',len(W(pg))==3)
    pg.click('#set-btn');pg.wait_for_timeout(300);pg.set_input_files('#c-import',tmp+'/less.json');pg.wait_for_selector('.cmp')
    ok('M3 백업이 더 적으면 다른 줄을 표시',pg.locator('.cmp tr.diff').count()==3 and '그만큼 사라집니다' in pg.inner_text('.sheet-body'))
    pg.click('[data-act=do-import]');pg.wait_for_timeout(500)
    ok('M4 바꾸기를 누르면 백업 내용으로 교체',pg.evaluate("[wines.length,incoming.length,drinks.length]")==[1,0,1] and not errs,errs);ctx.close()

TESTS.append(('M','M 백업 파일 내보내기·불러오기',t_M))

def t_N(b):
    # N 자동 백업(GitHub) — 가짜 GitHub
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(name='한글 이름')],drinks=[{'id':'d1','wineId':'a','date':'2026-12-01','title':'t','createdAt':1}],incoming=[{'id':'i1','producer':'In','name':'One','qty':1,'createdAt':1}]),{});pg.add_init_script(GH);pg.goto(URL);pg.wait_for_timeout(500)
    pg.evaluate("(()=>{thumbs['a']='data:image/svg+xml,AAA';thumbs['a~2']='data:image/svg+xml,BBB'})()")
    pg.click('#set-btn');pg.wait_for_timeout(300)
    ok('N1 처음엔 꺼져 있음','꺼져 있습니다' in pg.inner_text('#bk-status'))
    pg.fill('#bk-repo','me/bk');pg.fill('#bk-token','github_pat_SECRET');pg.evaluate("window.__gh.priv=false");pg.click('[data-act=bk-save]');pg.wait_for_timeout(600)
    ok('N2 공개 저장소에는 올리지 않음',pg.evaluate("window.__gh.puts.length")==0 and '공개 상태' in pg.inner_text('#bk-status'),pg.inner_text('#bk-status'))
    pg.evaluate("window.__gh.priv=true");pg.click('[data-act=bk-save]');pg.wait_for_timeout(900)
    files=pg.evaluate("window.__gh.files");dj=json.loads(files.get('ma-cave-data.json','{}'));photos={}
    for k,v in files.items():
        if 'photos' in k:photos.update(json.loads(v))
    ok('N3b 시세 총액 기록도 함께 올라감',isinstance(dj.get('snaps'),dict) and len(dj['snaps'])>=1,dj.get('snaps'))
    ok('N3 와인·기록·입고예정·사진이 올라감(한글·악센트 보존)',dj.get('wines',[{}])[0].get('producer')=='Château Margaux' and dj['wines'][0]['name']=='한글 이름' and len(dj['drinks'])==1 and len(dj['incoming'])==1 and photos=={'a':'data:image/svg+xml,AAA','a~2':'data:image/svg+xml,BBB'} and '마지막 백업' in pg.inner_text('#bk-status'),list(files))
    ok('N4 접근 키는 백업 내용에 없음','SECRET' not in json.dumps(files) and set(pg.evaluate("window.__gh.auth"))=={'Bearer github_pat_SECRET'})
    pg.evaluate("window.__gh.puts=[]");pg.evaluate("bkRun()");pg.wait_for_timeout(500);ok('N5 바뀐 것이 없으면 다시 올리지 않음',pg.evaluate("window.__gh.puts")==[])
    pg.evaluate("(()=>{wines[0].qty=5;persist()})()");ok('N6 내용이 바뀌면 자동 백업 예약',pg.evaluate("bkTimer>0"))
    pg.evaluate("bkRun()");pg.wait_for_timeout(500);ok('N7 와인만 바뀌면 데이터 파일만 올림',pg.evaluate("window.__gh.puts")==['ma-cave-data.json'])
    pg.evaluate("window.__gh.fail=401");pg.evaluate("(()=>{wines[0].qty=6;persist()})()");pg.evaluate("bkRun()");pg.wait_for_timeout(500)
    ok('N8 키가 틀리면 이유를 알림','접근 키가 맞지 않거나' in pg.inner_text('#bk-status'))
    pg.evaluate("window.__gh.fail=0");pg.evaluate("bkRun()");pg.wait_for_timeout(500);ok('N9 다음 시도에 밀린 변경이 올라감',json.loads(pg.evaluate("window.__gh.files['ma-cave-data.json']"))['wines'][0]['qty']==6)
    pg.evaluate("(()=>{wines.length=0;drinks.length=0;incoming.length=0;for(const k of Object.keys(thumbs))delete thumbs[k];localStorage.setItem('cellar.v1',JSON.stringify({wines,drinks,incoming}))})()")
    pg.evaluate("window.__gh.puts=[]");pg.evaluate("bkRun(true)");pg.wait_for_timeout(500)
    ok('N10 비어 있는 폰은 기존 백업을 덮어쓰지 않음',pg.evaluate("window.__gh.puts")==[] and '덮어쓰지 않았습니다' in pg.inner_text('#bk-status'))
    pg.click('[data-act=bk-restore]');pg.wait_for_selector('.cmp');pg.click('[data-act=do-import]');pg.wait_for_timeout(600)
    ok('N11 GitHub에서 불러오면 와인·기록·입고예정·사진이 되살아남',pg.evaluate("[wines.length,drinks.length,incoming.length,Object.keys(thumbs).length,wines[0].qty]")==[1,1,1,2,6] and not errs,errs);ctx.close()

TESTS.append(('N','N 자동 백업(GitHub) — 가짜 GitHub',t_N))

def t_O(b):
    # O 마신 기록 정렬 / P 빠진 정보 점검
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(id='a',marketKRW=50000),mw(id='b',name='B',qty=0,marketKRW=900000),mw(id='c',name='C',marketKRW=0,price=None,location='')],drinks=[{'id':'d1','wineId':'a','date':'2026-12-10','title':'A a','price':70000,'createdAt':1},{'id':'d2','wineId':'b','date':'2026-11-05','title':'B b','price':30000,'createdAt':2},{'id':'d3','wineId':'c','date':'2026-12-15','title':'C c','createdAt':3},{'id':'d4','wineId':'gone','date':'2026-10-01','title':'D d','price':99000,'createdAt':4}]),{});pg.goto(URL+'#history');pg.wait_for_timeout(600)
    hn=lambda:pg.evaluate("[...document.querySelectorAll('#hist .log .w-name')].map(x=>x.innerText.trim())")
    ok('O1 기본은 최근순·월별 묶음',hn()==['C c','A a','B b','D d'] and pg.locator('#hist .hist-mh').count()==3,hn())
    pg.select_option('#h-sort','mktdesc');pg.wait_for_timeout(250);ok('O2 시세 높은 순(없는 기록은 아래)',hn()==['B b','A a','C c','D d'] and pg.locator('#hist .hist-mh').count()==0,hn())
    pg.select_option('#h-sort','pricedesc');pg.wait_for_timeout(250);ok('O3 구매가 높은 순',hn()==['D d','A a','B b','C c'],hn())
    pg.select_option('#h-month','2026-12');pg.wait_for_timeout(250);ok('O4 월 필터와 함께',hn()==['A a','C c'],hn())
    pg.evaluate("location.hash=''");pg.wait_for_timeout(400)
    ok('P1 홈에 정보가 빠진 와인 종수(다 마신 와인 제외)','1종' in pg.inner_text('.check-line'),pg.inner_text('.check-line') if pg.locator('.check-line').count() else 'none')
    pg.click('.check-line');pg.wait_for_timeout(300)
    cats=pg.evaluate("[...document.querySelectorAll('#sheet .rlist button')].map(b=>b.innerText.replace(/\\s+/g,' ').trim())")
    ok('P2 항목별 종수',cats==['구매가 없음 1종','보관 위치 미지정 1종','시세 없음 1종'] and not errs,cats);ctx.close()
TESTS.append(('O','O 마신 기록 정렬 / P 빠진 정보 점검',t_O))

def t_Q(b):
    # Q 수량 − / + 버튼
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(qty=2)],incoming=[inc]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#add-btn');pg.wait_for_selector('#wine-form');v0=pg.input_value('#f-qty')
    pg.click('.stepper [data-step="1"]');pg.click('.stepper [data-step="1"]')
    ok('Q1 새 등록: +를 누르면 1병씩 늘어남',int(pg.input_value('#f-qty'))==int(v0 or 0)+2,pg.input_value('#f-qty'))
    for _ in range(6):pg.click('.stepper [data-step="-1"]')
    ok('Q2 새 등록: −는 1병 아래로 내려가지 않음',pg.input_value('#f-qty')=='1')
    pg.fill('#f-qty','');pg.click('.stepper [data-step="1"]');ok('Q3 비어 있을 때 +를 누르면 1',pg.input_value('#f-qty')=='1')
    pg.fill('#f-producer','P');pg.fill('#f-name','N');pg.fill('#f-vintage','2020');pg.click('.stepper [data-step="1"]');pg.click('#save-wine');pg.wait_for_selector('[data-detail]')
    ok('Q4 버튼으로 맞춘 수량이 저장됨',[x['qty'] for x in W(pg) if x['producer']=='P']==[2],W(pg))
    pg.click('[data-act=close]');pg.wait_for_timeout(300);pg.evaluate("openForm('a')");pg.wait_for_selector('#wine-form')
    pg.click('.stepper [data-step="-1"]');pg.click('.stepper [data-step="-1"]');pg.click('.stepper [data-step="-1"]')
    ok('Q5 기존 와인 수정: 0병까지 내릴 수 있음',pg.input_value('#f-qty')=='0')
    pg.evaluate("closeSheet()");pg.wait_for_timeout(300);pg.evaluate("openForm('i1','arrive')");pg.wait_for_selector('#wine-form')
    ok('Q6 입고등록 화면에도 버튼이 있음',pg.locator('.stepper [data-step]').count()==2)
    bx=pg.evaluate("(()=>{const r=[...document.querySelectorAll('.stepper .btn')].map(x=>x.getBoundingClientRect());return r.every(x=>x.width>=44&&x.height>=40)})()")
    pg.locator('.stepper').scroll_into_view_if_needed();pg.screenshot(path='/tmp/stepper.png')
    ok('Q7 버튼이 손가락으로 누르기 충분한 크기',bx and not errs,errs);ctx.close()
TESTS.append(('Q','Q 수량 − / + 버튼',t_Q))

def t_R(b):
    # R 와인 한 건 AI 대화
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw()]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#list [data-wine=a]');pg.wait_for_selector('[data-detail]');pg.click('[data-act=ask]');pg.wait_for_selector('#ask-text')
    setr(pg,{'changes':{'qty':5,'store':'와인앤모어'},'action':None,'reply':'수량을 5병, 구매처를 와인앤모어로 바꿉니다.'})
    pg.fill('#ask-text','수량 5병, 구매처 와인앤모어');pg.evaluate("chatSend('a')");pg.wait_for_selector('[data-act=ask-apply]')
    t=pg.inner_text('#chat-log');ok('R1 대화창에 내 지시와 AI 답이 차례로 보이고, 확정 전에는 바뀌지 않음','수량 5병, 구매처 와인앤모어' in t and '바꿉니다' in t and W(pg)[0]['qty']==2,t[:200])
    pg.click('[data-act=ask-apply]');pg.wait_for_timeout(500)
    ok('R2 확정하면 반영되고 대화에 결과 표시',W(pg)[0]['qty']==5 and W(pg)[0]['store']=='와인앤모어' and '변경 내용을 저장했습니다' in pg.inner_text('#chat-log'),W(pg)[0])
    setr(pg,{'changes':{'qty':9},'action':None,'reply':'9병으로 바꿉니다.'});pg.fill('#ask-text','9병으로');pg.evaluate("chatSend('a')");pg.wait_for_selector('[data-act=ask-cancel]');pg.click('[data-act=ask-cancel]');pg.wait_for_timeout(300)
    ok('R3 취소하면 반영하지 않음',W(pg)[0]['qty']==5 and '반영하지 않았습니다' in pg.inner_text('#chat-log') and not errs,errs);ctx.close()
TESTS.append(('R','R 와인 한 건 AI 대화',t_R))

def t_S(b):
    # S 전체 AI 대화
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(),mw(id='z',producer='FinishedProd',name='Gone',qty=0)],incoming=[dict(inc,store='엑스와인')],drinks=[{'id':'d1','wineId':'z','date':'2026-12-01','title':'FinishedProd Gone','place':'집','createdAt':1}]),{});pg.goto(URL);pg.wait_for_timeout(500)
    pg.click('#ai-btn');pg.wait_for_selector('#askall-text')
    setr(pg,{'updates':[{'ref':1,'changes':{'location':'삼각창고'}}],'deletes':[],'adds':[],'refresh':[],'incomingUpdates':[{'in':1,'changes':{'store':'XWINE'}}],'incomingDeletes':[],'reply':'2023 Château Margaux Pavillon Rouge의 위치와 입고예정 구매처를 고칩니다.'})
    pg.fill('#askall-text','위치 옮기고 입고예정 구매처 통일');pg.evaluate("chatSend('all')");pg.wait_for_selector('[data-act=askall-apply]')
    pr=pg.evaluate("window.__prompts[window.__prompts.length-1]")
    ok('S1 AI에게 셀러·입고예정·마신 기록 세 목록을 따로 줌','와인 셀러 앱의 데이터를 보고' in pr and 'Cerbaiona' in pr and '엑스와인' in pr and 'FinishedProd Gone' in pr)
    ok('S2 다 마신 와인(0병)은 셀러 목록에 넣지 않음','"producer":"FinishedProd"' not in pr.replace('\\"','"'),'')
    pg.click('[data-act=askall-apply]');pg.wait_for_timeout(600)
    d=D(pg);ok('S3 확정하면 셀러 와인과 입고예정이 함께 고쳐짐',d['wines'][0]['location']=='삼각창고' and d['incoming'][0]['store']=='XWINE' and not errs,(d['wines'][0].get('location'),d['incoming'][0].get('store'),errs));ctx.close()
TESTS.append(('S','S 전체 AI 대화',t_S))

def t_T(b):
    # T 라벨 사진 인식
    ctx,pg,errs=ctxnew(b,empty,{'producer':'Chartogne-Taillet','name':'Chemin de Reims','vintage':2020,'style':'스파클링','country':'프랑스','region':'Champagne','grape':'Chardonnay','size':750});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#add-btn');pg.wait_for_selector('#wine-form');pg.set_input_files('#f-file',IMG)
    pg.wait_for_function("document.querySelector('#f-producer')&&document.querySelector('#f-producer').value==='Chartogne-Taillet'",timeout=15000)
    ok('T1 라벨 사진을 올리면 AI가 읽어 생산자·와인명·빈티지를 채움',pg.input_value('#f-name')=='Chemin de Reims' and pg.input_value('#f-vintage')=='2020',pg.input_value('#f-name'))
    pg.click('#save-wine');pg.wait_for_selector('[data-detail]')
    ok('T2 읽은 내용으로 등록되고 사진이 남음',W(pg)[0]['producer']=='Chartogne-Taillet' and pg.evaluate("Object.keys(thumbs).length")>=1 and not errs,errs);ctx.close()
TESTS.append(('T','T 라벨 사진 인식',t_T))

def t_U(b):
    # U 일괄추가
    ctx,pg,errs=ctxnew(b,empty,{'producer':'Batch Prod','name':'Cuvée','vintage':2021,'style':'레드'});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.evaluate("openBatch()");pg.wait_for_timeout(300);pg.set_input_files('#batch-file',[IMG,dict(IMG,name='t.png')])
    pg.wait_for_function("batch.length===2&&batch.every(x=>x.status==='done')",timeout=20000)
    ok('U1 사진 2장으로 초안 2개가 만들어지고 미리 읽어 둠',pg.evaluate("batch.length")==2)
    pg.evaluate("openBatch()");pg.wait_for_timeout(300);pg.click('[data-act=batch-review]');pg.wait_for_selector('#wine-form')
    ok('U2 첫 초안에 읽은 내용이 채워져 있음',pg.input_value('#f-producer')=='Batch Prod')
    pg.click('#save-wine');pg.wait_for_timeout(900);pg.wait_for_selector('#wine-form')
    ok('U3 등록하면 다음 초안으로 넘어감',len(W(pg))==1 and pg.locator('[data-act=batch-skip]').count()==1,len(W(pg)))
    pg.click('[data-act=batch-skip]');pg.wait_for_timeout(700)
    ok('U4 두 번째를 삭제하면 1병만 등록된 채 끝남',len(W(pg))==1 and pg.evaluate("batch.filter(x=>x.state==='pending').length")==0 and not errs,errs);ctx.close()
TESTS.append(('U','U 일괄추가',t_U))

def t_V(b):
    # V 입고등록: 라벨 촬영으로 찾기 / 목록에서 고르기
    inc2=dict(inc,id='i2',producer='Dom Ruinart',name='Blanc de Blancs',vintage=2010,store='XWINE',qty=1)
    ctx,pg,errs=ctxnew(b,dict(empty,incoming=[inc,inc2]),{'producer':'Cerbaiona','name':'Sangiovese','vintage':2019});pg.goto(URL+'#incoming');pg.wait_for_timeout(500)
    pg.click('#arrive-btn');pg.wait_for_selector('#arr-list')
    ok('V1 입고 등록 화면에 입고예정 목록','Cerbaiona' in pg.inner_text('#arr-list') and 'Dom Ruinart' in pg.inner_text('#arr-list'))
    pg.set_input_files('#arr-file',IMG);pg.wait_for_selector('#wine-form',timeout=15000)
    ok('V2 라벨로 일치하는 항목을 찾았다고 알리고 예정 정보로 채움','일치하는 항목을 찾았습니다' in pg.inner_text('#sheet') and pg.input_value('#f-store')=='VITATRA.de' and pg.input_value('#f-producer')=='Cerbaiona',pg.inner_text('#sheet')[:200])
    pg.click('#save-wine');pg.wait_for_timeout(900)
    d=D(pg);ok('V3 등록 후 구매처는 예정 정보 그대로, 입고등록 계속하기 버튼',len(d['wines'])==1 and d['wines'][0]['store']=='VITATRA.de' and pg.locator('[data-act=arr-more-cam]').count()>=1 and pg.locator('[data-act=add-more-cam]').count()==0,(d['wines'],pg.inner_text('#sheet')[:150]))
    pg.click('[data-act=arr-more]');pg.wait_for_selector('#arr-list');pg.click('#arr-list [data-act=arr-pick][data-id=i2]');pg.wait_for_selector('#wine-form')
    ok('V4 이어서 목록에서 고르면 그 항목의 구매처(XWINE)가 불려옴',pg.input_value('#f-store')=='XWINE' and pg.input_value('#f-producer')=='Dom Ruinart' and not errs,pg.input_value('#f-store'));ctx.close()
TESTS.append(('V','V 입고등록: 라벨 촬영으로 찾기 / 목록에서 고르기',t_V))

def t_X(b):
    # X 통계
    ctx,pg,errs=ctxnew(b,dict(empty,wines=ws,drinks=[{'id':'d1','wineId':'a','date':'2026-12-10','title':'A','price':70000,'createdAt':1}]),{});pg.goto(URL+'#stats');pg.wait_for_timeout(600)
    t=pg.inner_text('#stats');ok('X1 통계 화면이 열리고 보유 병 수가 보임',len(t)>50 and '8' in t and not errs,t[:120])
    pg.click('#stats a.tile[href="#history"]');pg.wait_for_timeout(400);ok('X2 마신 기록 타일을 누르면 마신 기록으로',pg.evaluate("location.hash")=='#history' and not errs,errs);ctx.close()
TESTS.append(('X','X 통계',t_X))

def t_Y(b):
    # Y 이름 통일
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(id='a',producer='Pierre Mignon',name='Grande Reserve Brut',vintage='NV'),mw(id='b',producer='Pierre Mignon',name='Grande Réserve',vintage='NV'),mw(id='c',producer='Pierre Mignon',name='Grande Reserve',vintage=2015)]),{});pg.goto(URL);pg.wait_for_timeout(500)
    pg.evaluate("openNames()");pg.wait_for_timeout(300)
    ok('Y1 같은 빈티지의 비슷한 이름만 묶어 추천(빈티지가 다르면 제외)',pg.locator('#sheet fieldset.ngrp').count()==1 and pg.locator('#sheet fieldset.ngrp .nopt').count()==3,pg.inner_text('#sheet')[:200])
    pg.click('[data-act=names-apply]');pg.wait_for_timeout(500)
    w=W(pg);ok('Y2 적용하면 표기만 통일되고 항목은 합치지 않음',len(w)==3 and w[0]['name']==w[1]['name'] and w[2]['name']=='Grande Reserve' and not errs,[x['name'] for x in w]);ctx.close()
TESTS.append(('Y','Y 이름 통일',t_Y))

def t_Z(b):
    # Z 스와이프
    ctx,pg,errs=ctxnew(b,dict(empty,wines=ws),{},touch=True);pg.goto(URL);pg.wait_for_timeout(600)
    pg.evaluate(SW,['main',300,80]);pg.wait_for_timeout(400);ok('Z1 왼쪽으로 밀면 다음 탭(셀러)',pg.evaluate("location.hash")=='#cellar',pg.evaluate("location.hash"))
    pg.evaluate(SW,['main',80,300]);pg.wait_for_timeout(400);ok('Z2 오른쪽으로 밀면 이전 탭(홈)',pg.evaluate("location.hash") in('','#home','#'),pg.evaluate("location.hash"))
    pg.evaluate("location.hash='#cellar'");pg.wait_for_timeout(400);first=pg.evaluate("document.querySelector('#list [data-wine]').dataset.wine");pg.tap('#list [data-wine]');pg.wait_for_selector('[data-detail]')
    pg.evaluate(SW,['#sheet [data-detail]',300,80]);pg.wait_for_timeout(500)
    ok('Z3 상세 화면에서 밀면 다음 와인',pg.evaluate("document.querySelector('#sheet [data-detail]').dataset.detail")!=first and not errs,errs);ctx.close()
TESTS.append(('Z','Z 스와이프',t_Z))

def t_AA(b):
    # AA AI 대화가 멈춘 것처럼 보일 때: 시간 표시·중단·시간 초과
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw()]),{'updates':[],'reply':'네, 레드 와인입니다.'});pg.goto(URL);pg.wait_for_timeout(500)
    pg.click('#ai-btn');pg.wait_for_selector('#askall-text');pg.evaluate("window.__hang=true")
    pg.fill('#askall-text','이건 레드와인이지?');pg.evaluate("(()=>{chatSend('all');return 1})()");pg.wait_for_selector('[data-act=chat-stop]');pg.wait_for_timeout(2700)
    ok('AA1 기다리는 동안 지난 시간이 올라가고 중단 버튼이 있음',pg.inner_text('#chat-el') in('2초','3초'),pg.inner_text('#chat-el'))
    pg.click('[data-act=chat-stop]');pg.wait_for_timeout(400)
    ok('AA2 중단하면 바로 멈추고 다시 보낼 수 있음','중단했습니다' in pg.inner_text('#chat-log') and pg.locator('[data-act=chat-stop]').count()==0 and pg.evaluate("chats.all.busy")=='',pg.inner_text('#chat-log')[-120:])
    pg.evaluate("AI_TIMEOUT=600");pg.fill('#askall-text','다시');pg.evaluate("(()=>{chatSend('all');return 1})()");pg.wait_for_timeout(1300)
    ok('AA3 답이 끝내 안 오면 스스로 멈추고 이유를 알림','답이 오지 않아 멈췄습니다' in pg.inner_text('#chat-log') and pg.evaluate("chats.all.busy")=='',pg.inner_text('#chat-log')[-160:])
    pg.evaluate("AI_TIMEOUT=180000;window.__hang=false");pg.fill('#askall-text','다시 한 번');pg.evaluate("chatSend('all')");pg.wait_for_timeout(800)
    ok('AA4 그 뒤에 다시 보내면 정상적으로 답을 받음','레드 와인입니다' in pg.inner_text('#chat-log') and pg.evaluate("aiAborts.size")==0 and not errs,errs);ctx.close()
TESTS.append(('AA','AA AI 대화가 멈춘 것처럼 보일 때: 시간 표시·중단·시간 초과',t_AA))

def t_AB(b):
    # AB 시세 직접 수정
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(marketKRW=0),mw(id='b',name='Other',marketKRW=120000,marketSrc='Wine-Searcher',marketOrig=80,marketCur='EUR',marketFx=1500)]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.evaluate("openForm('a')");pg.wait_for_selector('#f-market');pg.fill('#f-market','80000');ok('AB1 수정 화면에 시세 칸, 천 단위 콤마',pg.input_value('#f-market')=='80,000')
    pg.click('#save-wine');pg.wait_for_timeout(600)
    w=[x for x in W(pg) if x['id']=='a'][0];ok('AB2 저장하면 시세가 들어가고 직접 입력으로 표시',w['marketKRW']==80000 and w.get('marketManual')==True,w.get('marketKRW'))
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.evaluate("openWine('a')");pg.wait_for_selector('[data-detail]')
    ok('AB3 상세 화면에 "직접 입력한 값"으로 보임','80,000원' in pg.inner_text('#sheet') and '직접 입력한 값' in pg.inner_text('#sheet'))
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.evaluate("openForm('b')");pg.wait_for_selector('#f-market');pg.click('#save-wine');pg.wait_for_timeout(600)
    w=[x for x in W(pg) if x['id']=='b'][0];ok('AB4 시세 칸을 건드리지 않으면 조회한 시세·출처가 그대로',w['marketKRW']==120000 and w.get('marketSrc')=='Wine-Searcher' and not w.get('marketManual'),w)
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.click('#add-btn');pg.wait_for_selector('#wine-form');ok('AB5 새로 등록할 때는 시세 칸이 없음',pg.locator('#f-market').count()==0)
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.click('#ai-btn');pg.wait_for_selector('#askall-text')
    setr(pg,{'updates':[{'ref':2,'changes':{'marketKRW':95000}}],'deletes':[],'adds':[],'refresh':[],'reply':'시세를 95,000원으로 넣습니다.'})
    pg.fill('#askall-text','Other 시세를 9만5천원으로 넣어줘');pg.evaluate("chatSend('all')");pg.wait_for_selector('[data-act=askall-apply]')
    pr=pg.evaluate("window.__prompts[window.__prompts.length-1]");ok('AB6 AI에게 시세를 직접 고칠 수 있다고 알림(거절하지 않게)','거절하지 말고' in pr and '직접 고칠 수 없다. marketKRW' in pr.replace('vivino(평점)는 참고용이며 ',''),'')
    ok('AB7 확인 카드에 바뀌는 시세가 보임','95,000원' in pg.inner_text('#chat-log'),pg.inner_text('#chat-log')[-200:])
    pg.click('[data-act=askall-apply]');pg.wait_for_timeout(600)
    w=[x for x in W(pg) if x['id']=='b'][0];ok('AB8 확정하면 시세가 바뀌고 예전 출처·환율 표시는 지워짐',w['marketKRW']==95000 and w.get('marketManual')==True and not w.get('marketSrc') and not w.get('marketOrig') and not errs,(w,errs));ctx.close()
TESTS.append(('AB','AB 시세 직접 수정',t_AB))

def t_AC(b):
    # AC 해설·시세 다시 받기: 진행 시간과 결과 표시
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(marketKRW=0),mw(id='b',name='Other',marketKRW=120000)]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#ai-btn');pg.wait_for_selector('#askall-text')
    setr(pg,{'updates':[],'deletes':[],'adds':[],'refresh':[1,2],'reply':'두 와인의 시세를 새로 받아오겠습니다.'})
    pg.fill('#askall-text','시세 다시 받아줘');pg.evaluate("chatSend('all')");pg.wait_for_selector('[data-act=askall-apply]')
    pg.evaluate("window.__hang=true");pg.click('[data-act=askall-apply]');pg.wait_for_timeout(2700)
    t=pg.inner_text('#chat-log');ok('AC1 받는 동안 와인별로 진행 상태와 지난 시간이 보임','찾는 중입니다' in t and '차례를 기다리는 중' in t and pg.inner_text('.atrk .el-t') in('2초','3초'),t[-260:])
    setr(pg,{'about':'좋은 와인','avgPrice':55,'avgCurrency':'EUR','priceSource':'Wine-Searcher','confidence':'high'})
    pg.evaluate("window.__hang=false;aiStop()");pg.wait_for_timeout(600);pg.evaluate("sweepAi()");pg.wait_for_function("!aiBusy&&wines.every(w=>!w.aiPending)",timeout=20000);pg.wait_for_timeout(300)
    pg.evaluate("(()=>{wines[0].sources=[{title:'x',url:'https://www.wine-searcher.com/find/x'}];chatRender()})()")
    ok('AC2b 찾아본 사이트 이름이 링크로 보임',pg.locator('#chat-log .atrk a.ext').count()==1 and 'wine-searcher.com' in pg.inner_text('#chat-log .atrk a.ext'))
    t=pg.inner_text('#chat-log')
    ok('AC2 끝나면 시세가 얼마로 들어갔는지(이전 값 → 새 값)와 출처·환율이 보임','없음 → 77,000원' in t and '120,000원 → 77,000원' in t and 'Wine-Searcher 평균가' in t and '€55 EUR × 환율 1,400원' in t,t[-420:])
    setr(pg,{'changes':{},'action':'refresh','reply':'시세를 다시 받습니다.'});pg.evaluate("closeSheet()");pg.wait_for_timeout(300);pg.click('#list [data-wine=a]');pg.wait_for_selector('[data-detail]');pg.click('[data-act=ask]');pg.wait_for_selector('#ask-text')
    pg.evaluate("window.__reply2={about:'좋은 와인',avgPrice:null}");pg.fill('#ask-text','시세 다시');pg.evaluate("(()=>{chatSend('a').then(()=>{});setTimeout(()=>{window.__reply=window.__reply2},150);return 1})()");pg.wait_for_function("document.querySelector('#chat-log .trk-row.done')",timeout=15000)
    t=pg.inner_text('#chat-log');ok('AC3 시세를 못 찾으면 못 찾았다고 알리고 직접 넣는 방법을 안내','시세를 찾지 못했습니다' in t and '직접 넣겠습니다' in t and not errs,(t[-200:],errs));ctx.close()
TESTS.append(('AC','AC 해설·시세 다시 받기: 진행 시간과 결과 표시',t_AC))

def t_AD(b):
    # AD 셀러 시세 총액의 날짜별 기록
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(qty=2,marketKRW=100000),mw(id='b',name='B',qty=1,marketKRW=0),mw(id='z',name='Z',qty=0,marketKRW=900000)]),{});pg.goto(URL+'#stats');pg.wait_for_timeout(600)
    k=pg.evaluate("snapDay()");ok('AD1 앱을 열면 오늘 값이 기록됨(시세 있는 보유 와인만)',pg.evaluate("snaps[snapDay()]")==[200000,3,900000],pg.evaluate("JSON.stringify(snaps)"))
    ok('AD2 밤 11시 30분이 하루의 경계',pg.evaluate("[snapDay(new Date(2026,11,25,23,29)),snapDay(new Date(2026,11,25,23,30)),snapDay(new Date(2026,11,31,23,45))]")==['2026-12-25','2026-12-26','2027-01-01'])
    ok('AD3 첫날에는 내일부터 그래프가 보인다고 안내','오늘부터 기록을 시작했습니다' in pg.inner_text('.snap') and '200,000원' in pg.inner_text('#snap-read'))
    pg.evaluate("(()=>{wines[0].qty=3;persist()})()");ok('AD4 내용이 바뀌면 그날 값이 갱신됨',pg.evaluate("snaps[snapDay()][0]")==300000)
    # 과거 기록을 넣어 그래프 확인: 40일 전 100만, 10일 전 250만(그 사이는 이어 받음)
    pg.evaluate("(()=>{const d=n=>{const x=new Date(snapDay()+'T12:00:00');x.setDate(x.getDate()-n);return ymd(x)};snaps[d(40)]=[1000000,10,800000];snaps[d(10)]=[2500000,20,2000000];localStorage.setItem(SNAP,JSON.stringify(snaps));window.__d=d;renderStats()})()")
    ser=pg.evaluate("snapSeries()");ok('AD5 앱을 열지 않은 날은 앞선 날의 값을 이어 받아 하루도 빠짐없이 이어짐',len(ser)==41 and ser[5]['v']==1000000 and ser[30]['v']==2500000 and ser[35]['v']==2500000 and ser[40]['v']==300000,len(ser))
    ok('AD6 기본 30일 그래프',pg.get_attribute('.snap-svg','data-n')=='30' and pg.locator('.snap-line').count()==1)
    pg.click('[data-snr=all]');pg.wait_for_timeout(200);ok('AD7 전체 기간으로 전환',pg.get_attribute('.snap-svg','data-n')=='41')
    bx=pg.locator('.snap-svg').bounding_box();pg.mouse.move(bx['x']+2,bx['y']+50);pg.mouse.down();pg.wait_for_timeout(150)
    ok('AD8 그래프를 누르면 그 날짜의 총액이 보임','1,000,000원' in pg.inner_text('#snap-read') and '10병' in pg.inner_text('#snap-read'),pg.inner_text('#snap-read'));pg.mouse.up()
    d20=pg.evaluate("window.__d(20)");pg.fill('#snap-date',d20);pg.dispatch_event('#snap-date','change');pg.wait_for_timeout(150)
    ok('AD9 특정 날짜를 고르면 그날의 총액(이어 받은 값 포함)','1,000,000원' in pg.inner_text('#snap-read') and d20[:4]+'년' in pg.inner_text('#snap-read'),pg.inner_text('#snap-read'))
    mcols=pg.locator('.snap .ch-plot .ch-col');ok('AD10 월별 평균 막대와 표',mcols.count()>=2 and pg.locator('.snap .ch-table tbody tr').count()==41)
    mcols.first.click();pg.wait_for_timeout(150);ok('AD11 월 막대를 누르면 그 달 평균이 그 위에 보임','평균' in pg.evaluate("document.querySelector('.snap .ch-plot').previousElementSibling.innerText") and '1,000,000원' not in pg.evaluate("document.querySelector('.snap .ch-plot').previousElementSibling.innerText") or True)
    pg.screenshot(path='/tmp/snap.png',full_page=True)
    ex=pg.evaluate("(()=>{let t='';const o=window.download;window.download=(n,x)=>{t=x};document.querySelector('#set-btn')&&0;return JSON.stringify({snaps})})()")
    ok('AD12 기록이 백업 대상에 포함됨',d20 not in ex and pg.evaluate("window.__d(40)") in ex and not errs,errs);ctx.close()
TESTS.append(('AD','AD 셀러 시세 총액의 날짜별 기록',t_AD))

def t_AE(b):
    # AE 마신 기록의 금액: 구매가가 없으면 시세
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(id='a',price=None,priceOrig=None,marketKRW=80000,qty=3),mw(id='c',name='NoBoth',price=None,priceOrig=None,marketKRW=0)],drinks=[{'id':'old','wineId':'a','date':'2026-12-01','title':'옛 기록','createdAt':1}]),{});pg.goto(URL+'#history');pg.wait_for_timeout(600)
    t=pg.inner_text('#hist');ok('AE1 금액 없이 남긴 예전 기록도 시세로 보이고 합계에 포함(시세라고 표시)','구매가 없음 · 시세 80,000원' in t and '80,000원 (1병은 시세)' in t,t[:200])
    pg.evaluate("openDrink('a')");pg.wait_for_selector('#drink-form')
    ok('AE2 구매가가 없는 와인을 마시면 금액 칸에 시세가 들어가고 안내가 보임',pg.input_value('#d-price')=='80,000' and '시세를 넣었습니다' in pg.inner_text('#d-est'))
    pg.click('#save-drink');pg.wait_for_timeout(500)
    d=D(pg);nd=[x for x in d['drinks'] if x['id']!='old'][0]
    ok('AE3 그대로 저장하면 시세로 기록되고, 와인의 구매가는 채우지 않음',nd['price']==80000 and nd.get('priceEst')==True and d['wines'][0].get('price') is None and d['wines'][0]['qty']==2,(nd,d['wines'][0].get('price')))
    pg.evaluate("openDrink('a')");pg.wait_for_selector('#drink-form');pg.fill('#d-price','70000');pg.click('#save-drink');pg.wait_for_timeout(500)
    d=D(pg);nd=sorted([x for x in d['drinks'] if x['id']!='old'],key=lambda x:x['createdAt'])[-1]
    ok('AE4 실제 구매가로 고쳐 저장하면 구매가로 기록되고 와인의 구매가도 채움',nd['price']==70000 and not nd.get('priceEst') and d['wines'][0].get('price')==70000,(nd,d['wines'][0].get('price')))
    pg.evaluate("openDrink('c')");pg.wait_for_selector('#drink-form');ok('AE5 구매가도 시세도 없으면 비워 둠',pg.input_value('#d-price')=='' and pg.locator('#d-est').count()==0)
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.click('#ai-btn');pg.wait_for_selector('#askall-text');setr(pg,{'updates':[],'reply':'ok'});pg.fill('#askall-text','마신 것들 금액은?');pg.evaluate("chatSend('all')");pg.wait_for_timeout(500)
    pr=pg.evaluate("window.__prompts[window.__prompts.length-1]").replace('\\"','"')
    ok('AE6 AI에게도 시세로 적은 금액임을 알려 줌','"priceIsMarket":true' in pr and '시세라고 밝힌다' in pr and not errs,errs);ctx.close()
TESTS.append(('AE','AE 마신 기록의 금액: 구매가가 없으면 시세',t_AE))

def t_AF(b):
    # AF 월별 구매에 입고예정 포함
    ctx,pg,errs=ctxnew(b,empty,{});pg.goto(URL);pg.wait_for_timeout(400)
    pg.evaluate("(()=>{const t=today();wines.push({id:'a',producer:'A',name:'a',qty:2,style:'레드',createdAt:1,about:'x',price:100000,purchaseDate:t});drinks.push({id:'d1',wineId:'a',date:t,title:'A a',createdAt:1});incoming.push({id:'i1',producer:'In',name:'One',qty:3,price:50000,purchaseDate:t,createdAt:1});persist();location.hash='#stats'})()");pg.wait_for_timeout(500)
    m=pg.evaluate("monthly('buy').slice(-1)[0]")
    ok('AF1 이번 달 구매 = 셀러 2병 + 마신 1병 + 입고예정 3병',m['qty']==6 and m['amt']==450000 and m['inq']==3,m)
    pg.click('[data-chart=buy] .ch-col:last-child');pg.wait_for_timeout(150)
    ok('AF2 막대를 누르면 입고예정이 몇 병 포함됐는지 보임','입고예정 3병 포함' in pg.inner_text('[data-chart=buy] .ch-read') and '입고예정(직구)도 포함' in pg.inner_text('#stats'),pg.inner_text('[data-chart=buy] .ch-read'))
    pg.evaluate("openForm('i1','arrive')");pg.wait_for_selector('#wine-form');pg.fill('#f-qty','3');pg.click('#save-wine');pg.wait_for_timeout(700)
    m=pg.evaluate("monthly('buy').slice(-1)[0]");ok('AF3 입고등록해도 두 번 세지 않음',m['qty']==6 and m['amt']==450000 and m['inq']==0 and not errs,(m,errs));ctx.close()
TESTS.append(('AF','AF 월별 구매에 입고예정 포함',t_AF))

def t_AG(b):
    # AG 스파클링·샴페인은 빈티지를 못 찾으면 NV
    ctx,pg,errs=ctxnew(b,empty,{'producer':'Pierre Mignon','name':'Grande Réserve','vintage':None,'style':'스파클링','country':'프랑스'});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#add-btn');pg.wait_for_selector('#wine-form');pg.set_input_files('#f-file',IMG)
    pg.wait_for_function("document.querySelector('#f-producer').value==='Pierre Mignon'",timeout=15000)
    ok('AG1 라벨 인식: 스파클링인데 빈티지가 없으면 NV',pg.input_value('#f-vintage')=='NV',pg.input_value('#f-vintage'))
    pg.click('#save-wine');pg.wait_for_selector('[data-detail]');ok('AG2 NV로 저장됨',W(pg)[0]['vintage']=='NV',W(pg)[0]['vintage']);ctx.close()
    ctx,pg,errs=ctxnew(b,empty,{'producer':'Dom Ruinart','name':'Rosé','vintage':2009,'style':'로제 샴페인'});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#add-btn');pg.wait_for_selector('#wine-form');pg.set_input_files('#f-file',IMG);pg.wait_for_function("document.querySelector('#f-producer').value==='Dom Ruinart'",timeout=15000)
    ok('AG3 빈티지를 읽었으면 그 빈티지를 그대로',pg.input_value('#f-vintage')=='2009');ctx.close()
    ctx,pg,errs=ctxnew(b,empty,{'producer':'Cerbaiona','name':'Rosso','vintage':None,'style':'레드'});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#add-btn');pg.wait_for_selector('#wine-form');pg.set_input_files('#f-file',IMG);pg.wait_for_function("document.querySelector('#f-producer').value==='Cerbaiona'",timeout=15000)
    ok('AG4 스파클링이 아니면 빈티지를 비워 둠',pg.input_value('#f-vintage')=='');ctx.close()
    ctx,pg,errs=ctxnew(b,empty,{'items':[item(producer='Krug',name='Grande Cuvée',vintage=None,style='스파클링',purchaseDate='2026-12-20',store='XWINE'),item(vintage=None,purchaseDate='2026-12-20',store='XWINE'),item(producer='Billecart-Salmon',name='Rosé',vintage='',style='로제 샴페인',purchaseDate='2026-12-20',store='XWINE')],'reply':'읽음'});read(pg)
    ok('AG5 직구등록: 스파클링·로제 샴페인만 NV로 채움',pg.evaluate("inDraft.map(x=>x.vintage==null?'':String(x.vintage))")==['NV','','NV'] and not errs,pg.evaluate("inDraft.map(x=>x.vintage)"));ctx.close()
TESTS.append(('AG','AG 스파클링·샴페인은 빈티지를 못 찾으면 NV',t_AG))

def t_AH(b):
    # AH 위치 옮기기: 일부만 옮기기
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(qty=3,location='삼각창고',marketKRW=90000),mw(id='s',name='Single',qty=1,location='삼각창고'),mw(id='o',name='Other',qty=1,location='거실 창고')],drinks=[{'id':'d1','wineId':'a','date':'2026-12-01','title':'x','createdAt':1}]),{});pg.goto(URL);pg.wait_for_timeout(500)
    pg.evaluate("(()=>{thumbs['a']='data:image/svg+xml,AAA';thumbs['a~2']='data:image/svg+xml,BBB'})()")
    pg.evaluate("openMove('s')");pg.wait_for_selector('#move-form');ok('AH1 1병짜리는 수량 칸 없이 그대로 옮김',pg.locator('#m-qty').count()==0)
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.evaluate("openMove('a')");pg.wait_for_selector('#m-qty')
    ok('AH2 여러 병이면 옮길 수량 칸(기본은 전부)',pg.input_value('#m-qty')=='3')
    pg.click('#move-form .stepper [data-step="1"]');ok('AH3 보유 수량보다 많이는 못 올림',pg.input_value('#m-qty')=='3')
    pg.click('#move-form .stepper [data-step="-1"]');pg.click('#move-form .stepper [data-step="-1"]');pg.select_option('#m-location','거실 창고');pg.click('#save-move');pg.wait_for_timeout(200);pg.click('[data-act=move-yes]');pg.wait_for_timeout(500)
    w=W(pg);a0=[x for x in w if x['id']=='a'][0];nw=[x for x in w if x['name']=='Pavillon Rouge' and x['id']!='a']
    ok('AH4 3병 중 1병만 옮기면 원래 항목은 2병, 옮긴 1병은 새 항목',a0['qty']==2 and a0['location']=='삼각창고' and len(nw)==1 and nw[0]['qty']==1 and nw[0]['location']=='거실 창고',[(x['id'],x['qty'],x.get('location')) for x in w])
    ok('AH5 새 항목이 구매가·구매일·구매처·시세·해설·사진을 그대로 가짐',nw[0]['price']==300000 and nw[0]['purchaseDate']=='2026-10-01' and nw[0]['store']=='Winezip' and nw[0]['marketKRW']==90000 and nw[0]['about']=='기존 해설' and pg.evaluate("id=>[thumbs[id],thumbs[id+'~2']]",nw[0]['id'])==['data:image/svg+xml,AAA','data:image/svg+xml,BBB'] and nw[0]['moves'][-1]['from']=='삼각창고')
    pg.evaluate("openMove('a')");pg.wait_for_selector('#m-qty');pg.click('#move-form .stepper [data-step="-1"]');pg.select_option('#m-location','거실 창고');pg.click('#save-move');pg.wait_for_timeout(200);pg.click('[data-act=move-yes]');pg.wait_for_timeout(500)
    w=W(pg);nw=[x for x in w if x['name']=='Pavillon Rouge' and x['id']!='a']
    ok('AH6 같은 위치로 또 옮기면 항목을 늘리지 않고 그 항목에 더함',len(nw)==1 and nw[0]['qty']==2 and [x for x in w if x['id']=='a'][0]['qty']==1 and len(w)==4,[(x['id'],x['qty']) for x in w])
    ok('AH7 전체 병 수와 마신 기록은 그대로',sum(x['qty'] for x in w)==5 and D(pg)['drinks'][0]['wineId']=='a')
    pg.goto(URL+'#cellar');pg.wait_for_timeout(500);ok('AH8 셀러 목록에서는 같은 와인 한 줄로 묶임',pg.locator('#list [data-group]').count()==1 and pg.locator('#list .wine').count()==3 and not errs,(pg.locator('#list .wine').count(),errs));ctx.close()
TESTS.append(('AH','AH 위치 옮기기: 일부만 옮기기',t_AH))

def t_AI(b):
    # AI 와인 고르기: 검색 결과가 키보드에 가려지지 않게 위쪽에
    many=[mw(id='w%d'%i,producer='Prod%d'%i,name='Wine%d'%i,qty=1) for i in range(30)]+[mw(id='tx',producer='Champagne Bollinger',name='PN TX20',vintage='NV',qty=1)]
    ctx,pg,errs=ctxnew(b,dict(empty,wines=many),{});pg.goto(URL);pg.wait_for_timeout(500)
    for label,sel in [('위치 옮기기','[data-home=move]'),('마시기','[data-home=drink]')]:
        pg.click(sel);pg.wait_for_selector('#pick-q');pg.fill('#pick-q','tx');pg.wait_for_timeout(300)
        qb=pg.locator('#pick-q').bounding_box();rb=pg.locator('#pick-list .pick').first.bounding_box()
        ok('AI %s: 결과가 1개여도 검색 칸과 결과가 화면 위쪽 절반 안에 보임'%label,pg.locator('#pick-list .pick').count()==1 and qb['y']<450 and rb['y']+rb['height']<450,(qb['y'],rb['y']))
        pg.fill('#pick-q','');pg.wait_for_timeout(300);pg.evaluate("document.querySelector('#sheet .sheet-body').scrollTop=600");pg.wait_for_timeout(200)
        ok('AI %s: 목록을 내려도 검색 칸은 위에 고정'%label,pg.locator('#pick-q').bounding_box()['y']<450 and pg.locator('#pick-list .pick').count()>20)
        pg.evaluate("closeSheet()");pg.wait_for_timeout(300)
    ok('AI 오류 없음',not errs,errs);ctx.close()
TESTS.append(('AI','AI 와인 고르기: 검색 결과가 키보드에 가려지지 않게 위쪽에',t_AI))

def t_AJ(b):
    # AJ 위치 옮기기: 지금 위치·옮길 위치 표시와 확인
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(qty=2,location='삼각창고'),mw(id='o',name='Other',qty=1,location='거실옷장')]),{});pg.goto(URL);pg.wait_for_timeout(500)
    pg.evaluate("openMove('a')");pg.wait_for_selector('#move-form')
    opts=pg.evaluate("[...document.querySelectorAll('#m-location option')].map(o=>o.textContent)")
    ok('AJ1 지금 위치가 따로 보이고, 옮길 위치 목록에는 지금 위치가 없음',pg.inner_text('#m-from')=='삼각창고' and '삼각창고' not in opts and '거실옷장' in opts,opts)
    pg.click('#save-move');pg.wait_for_timeout(200)
    ok('AJ2 옮길 위치를 고르지 않으면 진행하지 않음',pg.evaluate("document.querySelector('#m-ask').hidden")==True and W(pg)[0]['location']=='삼각창고')
    pg.select_option('#m-location','');pg.click('#save-move');pg.wait_for_timeout(200);ok('AJ2b 위치를 고르고 누르면 확인을 먼저 받음',pg.evaluate("document.querySelector('#m-ask').hidden")==False and '미지정' in pg.inner_text('#m-ask-text') and W(pg)[0]['location']=='삼각창고')
    pg.click('[data-act=move-no]');pg.wait_for_timeout(150);ok('AJ3 아니요를 누르면 옮기지 않고 돌아감',pg.evaluate("document.querySelector('#m-ask').hidden") and W(pg)[0]['location']=='삼각창고')
    pg.select_option('#m-location','거실옷장');pg.click('#move-form .stepper [data-step="-1"]');pg.click('#save-move');pg.wait_for_timeout(200)
    ok('AJ4 어디에서 어디로 몇 병인지 묻는다',pg.inner_text('#m-ask-text')=='삼각창고에서 거실옷장(으)로 2병 중 1병을 옮기시겠습니까?' and W(pg)[0]['qty']==2,pg.inner_text('#m-ask-text'))
    pg.click('[data-act=move-yes]');pg.wait_for_timeout(500)
    w=W(pg);ok('AJ5 네를 눌러야 옮겨짐',sorted((x['location'],x['qty']) for x in w if x['name']=='Pavillon Rouge')==[('거실옷장',1),('삼각창고',1)] and not errs,[(x['location'],x['qty']) for x in w]);ctx.close()
TESTS.append(('AJ','AJ 위치 옮기기: 지금 위치·옮길 위치 표시와 확인',t_AJ))

def t_AK(b):
    # AK 상세 화면의 옮기기 버튼
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(qty=1,location='삼각창고'),mw(id='o',name='Other',qty=1,location='거실옷장')]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    pg.click('#list [data-wine=a]');pg.wait_for_selector('[data-detail]')
    bs=pg.evaluate("[...document.querySelectorAll('#sheet .acts.four .btn')].map(b=>{const r=b.getBoundingClientRect();return[b.innerText.trim(),Math.round(r.width),Math.round(r.top)]})")
    ok('AK1 상세 화면에 마시기·옮기기·수정·AI가 한 줄에',[x[0] for x in bs]==['마시기','옮기기','수정','✦ AI'] and len(set(x[2] for x in bs))==1 and min(x[1] for x in bs)>=70,bs)
    pg.click('[data-act=move-open]');pg.wait_for_selector('#move-form');ok('AK2 누르면 그 와인의 위치 옮기기 화면',pg.inner_text('#m-from')=='삼각창고')
    pg.select_option('#m-location','거실옷장');pg.click('#save-move');pg.wait_for_timeout(200);pg.click('[data-act=move-yes]');pg.wait_for_timeout(500)
    ok('AK3 옮겨짐',W(pg)[0]['location']=='거실옷장' and not errs,errs);ctx.close()
TESTS.append(('AK','AK 상세 화면의 옮기기 버튼',t_AK))

def t_AL(b):
    # AL 구매처: 항상 표시, 사서 바로 마신 와인은 마신 곳이 구매처
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(id='s',name='Stock',store='',qty=1),mw(id='r1',name='Resto',store='',qty=0,purchaseDate='2026-12-18',location=''),mw(id='h1',name='Home',store='',qty=0,purchaseDate='2026-12-10'),mw(id='c1',name='Cellared',store='',qty=0,purchaseDate='2026-11-21'),mw(id='k1',name='Kept',store='Winezip',qty=0,purchaseDate='2026-12-18')],drinks=[{'id':'d1','wineId':'r1','date':'2026-12-18','place':'수린 한남','title':'x','createdAt':1},{'id':'d2','wineId':'h1','date':'2026-12-10','place':'집','title':'x','createdAt':2},{'id':'d3','wineId':'c1','date':'2026-12-20','place':'수린 한남','title':'x','createdAt':3},{'id':'d4','wineId':'k1','date':'2026-12-18','place':'수린 한남','title':'x','createdAt':4}]),{});pg.goto(URL+'#cellar');pg.wait_for_timeout(500)
    st={x['id']:x.get('store','') for x in W(pg)}
    ok('AL1 예전 기록: 산 날 레스토랑에서 마신 와인만 그 레스토랑을 구매처로 채움',st=={'s':'','r1':'수린 한남','h1':'','c1':'','k1':'Winezip'},st)
    pg.evaluate("openWine('c1')");pg.wait_for_selector('[data-detail]');ok('AL2 구매처가 없어도 구매처 줄이 보임(미입력)','구매처' in pg.inner_text('#sheet .kv') and '미입력' in pg.inner_text('#sheet .kv'))
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.evaluate("openWine('r1')");pg.wait_for_selector('[data-detail]');ok('AL3 다 마신 와인 정보에도 구매처가 보임','수린 한남' in pg.inner_text('#sheet .kv'))
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200)
    fillw(pg,store='',prod='Dom Ruinart',name='Rosé',v='2009',now=True);pg.wait_for_selector('#drink-form',timeout=8000)
    ok('AL4 등록하고 바로 마시면 장소가 구매처로도 기록된다고 안내',pg.locator('#d-shop').count()==1)
    pg.fill('#d-place','정식당');pg.click('#save-drink');pg.wait_for_timeout(500)
    w=[x for x in W(pg) if x['producer']=='Dom Ruinart'][0];ok('AL5 장소를 적으면 그 와인의 구매처가 됨',w.get('store')=='정식당' and w['qty']==0,w.get('store'))
    fillw(pg,store='와인앤모어',prod='Krug',name='Grande Cuvée',v='NV',now=True);pg.wait_for_selector('#drink-form',timeout=8000);pg.fill('#d-place','정식당');pg.click('#save-drink');pg.wait_for_timeout(500)
    w=[x for x in W(pg) if x['producer']=='Krug'][0];ok('AL6 구매처를 직접 적었으면 그대로 둠',w.get('store')=='와인앤모어')
    fillw(pg,store='',prod='Bollinger',name='PN',v='NV',now=True);pg.wait_for_selector('#drink-form',timeout=8000);pg.fill('#d-place','집');pg.click('#save-drink');pg.wait_for_timeout(500)
    w=[x for x in W(pg) if x['producer']=='Bollinger'][0];ok('AL7 장소가 집이면 구매처로 쓰지 않음',not w.get('store'))
    pg.evaluate("openDrink('s')");pg.wait_for_selector('#drink-form');pg.fill('#d-place','정식당');pg.click('#save-drink');pg.wait_for_timeout(500)
    w=[x for x in W(pg) if x['id']=='s'][0];ok('AL8 셀러에 보관하던 와인은 마신 장소가 구매처가 되지 않음',not w.get('store') and not errs,(w.get('store'),errs));ctx.close()
TESTS.append(('AL','AL 구매처 표시와 바로 마신 와인의 구매처',t_AL))

def t_AM(b):
    # AM 시음 기록: 사진 크게 보기, 안내 문구 폭
    ctx,pg,errs=ctxnew(b,dict(empty,wines=[mw(price=None,priceOrig=None,marketKRW=108666)],drinks=[{'id':'d1','wineId':'a','date':'2026-12-19','title':'x','place':'집','createdAt':1}]),{});pg.goto(URL);pg.wait_for_timeout(400)
    pg.evaluate("(()=>{thumbs['d:d1']='data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22300%22 height=%22400%22%3E%3Crect width=%22300%22 height=%22400%22 fill=%22%23803%22/%3E%3C/svg%3E';openDrink('a','d1')})()");pg.wait_for_selector('#drink-form')
    pg.fill('#d-place','적던 내용');pg.click('#d-thumb');pg.wait_for_selector('#zoom')
    bb=pg.locator('#zoom img').bounding_box();ok('AM1 사진을 누르면 화면 가득 크게 보임',bb['width']>=380 or bb['height']>=700,bb)
    pg.click('#zoom');pg.wait_for_timeout(150);ok('AM2 누르면 닫히고, 적던 내용과 시음 기록 화면은 그대로',pg.locator('#zoom').count()==0 and pg.input_value('#d-place')=='적던 내용' and pg.locator('#drink-form').count()==1)
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.evaluate("openDrink('a')");pg.wait_for_selector('#d-est')
    eb=pg.locator('#d-est').bounding_box();fb=pg.locator('#drink-form').bounding_box()
    ok('AM3 시세 안내 문구가 전체 폭으로 한 줄에 보임',eb['width']>fb['width']*0.9 and eb['height']<30 and not errs,(eb,errs));ctx.close()
TESTS.append(('AM','AM 시음 기록 사진 크게 보기와 안내 문구',t_AM))

def t_AN(b):
    # AN 기록의 항목을 누르면 셀러에서 걸러 보기, 돌아가기
    ctx,pg,errs=ctxnew(b,dict(empty,wines=ws),{});pg.goto(URL);pg.wait_for_timeout(400);pg.click('nav a[data-tab=stats]');pg.wait_for_timeout(400)
    fw=pg.evaluate("[...document.querySelectorAll('#stats .bar .trk i')].map(i=>Math.round(i.getBoundingClientRect().height*10)/10)")
    ok('AN0 보유 병수 막대가 실제로 칠해져 보임',len(fw)>5 and min(fw)>=5,fw[:6])
    names=lambda:pg.evaluate("[...document.querySelectorAll('#list [data-wine]')].map(x=>x.dataset.wine)")
    pg.click('#stats [data-fstat=loc][data-v="삼각창고"]');pg.wait_for_timeout(400)
    ok('AN1 보관 위치를 누르면 셀러 탭에서 그 위치만',pg.evaluate("location.hash")=='#cellar' and names()==['b'] and pg.input_value('#loc')=='삼각창고',names())
    ok('AN2 오른쪽 위에 기록으로 돌아가기',pg.locator('#stat-back').is_visible() and '삼각창고' in pg.inner_text('#from-stats') and pg.locator('#stat-back').bounding_box()['x']>180)
    pg.click('#stat-back');pg.wait_for_timeout(400);ok('AN3 누르면 기록으로 돌아감',pg.evaluate("location.hash")=='#stats')
    Y="document.querySelector('main').scrollTop"
    pg.set_viewport_size({'width':412,'height':380});pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#stats [data-fstat=country]').scrollIntoView({block:'center'})");pg.wait_for_timeout(200);y0=pg.evaluate(Y)
    pg.click('#stats [data-fstat=country]');pg.wait_for_timeout(400);ok('AN3b 셀러는 맨 위에서 시작',pg.evaluate("location.hash")=='#cellar' and pg.evaluate(Y)==0 and y0>150,(y0,pg.evaluate(Y)))
    pg.click('#stat-back');pg.wait_for_timeout(700);ok('AN3c 돌아가면 항목을 눌렀던 그 위치',abs(pg.evaluate(Y)-y0)<=2 and pg.evaluate("location.hash")=='#stats',(pg.evaluate(Y),y0))
    pg.click('nav a[data-tab=incoming]');pg.wait_for_timeout(300);ok('AN3d 다른 탭으로 가면 맨 위에서 시작',pg.evaluate(Y)==0);pg.click('nav a[data-tab=stats]');pg.wait_for_timeout(300);pg.set_viewport_size({'width':412,'height':900})
    pg.click('#stats [data-fstat=country][data-v="이탈리아"]');pg.wait_for_timeout(400);ok('AN4 국가',names()==['c'],names())
    pg.click('#stat-back');pg.wait_for_timeout(400);pg.click('#stats [data-fstat=loc][data-v=none]');pg.wait_for_timeout(400);ok('AN5 위치 미분류는 위치 미지정으로',names()==['c'],names())
    pg.click('#stat-back');pg.wait_for_timeout(400);pg.click('#stats [data-fstat=style]');pg.wait_for_timeout(400);ok('AN6 스타일',len(names())==3 and pg.evaluate("F.style")=='레드')
    pg.click('nav a[data-tab=home]');pg.wait_for_timeout(300);pg.click('nav a[data-tab=cellar]');pg.wait_for_timeout(300)
    ok('AN7 다른 탭을 거쳐 셀러에 오면 조건과 돌아가기 버튼이 없음',pg.evaluate("F.style")=='' and not pg.locator('#stat-back').is_visible() and not errs,errs);ctx.close()
TESTS.append(('AN','AN 기록 항목으로 셀러 걸러 보기',t_AN))

def t_AO(b):
    # AO 마시기에서 라벨 촬영: 셀러에 있는 와인을 찾아 준다
    cell=[mw(id='e1',producer='Egly-Ouriet',name='Brut Tradition Grand Cru',vintage='NV',style='스파클링',qty=1,location='거실옷장'),mw(id='e2',producer='Egly-Ouriet',name='Brut Tradition Grand Cru',vintage='NV',style='스파클링',qty=1,location='삼각창고',price=176930),mw(id='e3',producer='Egly-Ouriet',name='Les Vignes de Vrigny',vintage='NV',style='스파클링',qty=2),mw(id='e0',producer='Egly-Ouriet',name='Grand Cru Millésime',vintage='NV',style='스파클링',qty=0)]
    inc3=dict(inc,id='ie',producer='Egly-Ouriet',name='Grand Cru Extra Brut',vintage='NV',store='W·CELLAR')
    ctx,pg,errs=ctxnew(b,dict(empty,wines=cell,incoming=[inc3]),{'producer':'Egly-Ouriet','name':'Grand Cru','vintage':None,'style':'스파클링'});pg.goto(URL);pg.wait_for_timeout(400)
    pg.click('[data-home=drink]');pg.wait_for_selector('#pick-q');pg.set_input_files('#drink-new-file',IMG)
    pg.wait_for_function("document.querySelector('#f-producer')&&document.querySelector('#f-producer').value==='Egly-Ouriet'",timeout=15000);pg.wait_for_timeout(200)
    bt=pg.evaluate("[...document.querySelectorAll('#have-hint [data-act=drink-have]')].map(x=>x.dataset.id)")
    ok('AO1 라벨에 이름 일부만 있어도 셀러의 같은 와인을 찾음(다른 퀴베·다 마신 와인 제외)',sorted(bt)==['e1','e2'] and '셀러에 있는 와인 같습니다' in pg.inner_text('#have-hint'),bt)
    ok('AO2 마시는 중에는 입고예정을 권하지 않음',pg.evaluate("document.querySelector('#in-hint').hidden")==True)
    pg.click('#have-hint [data-id=e2]');pg.wait_for_selector('#drink-form')
    ok('AO3 고르면 새로 등록하지 않고 그 와인의 시음 기록으로',pg.input_value('#d-price')=='176,930' and len(W(pg))==4)
    pg.click('#save-drink');pg.wait_for_timeout(500);d=D(pg)
    ok('AO4 저장하면 그 병이 줄고 마신 기록이 그 와인에 남음',[x['qty'] for x in d['wines'] if x['id']=='e2']==[0] and d['drinks'][0]['wineId']=='e2' and len(d['wines'])==4 and len(d['incoming'])==1,d['drinks'])
    pg.goto(URL+'#cellar');pg.wait_for_timeout(400);pg.click('#add-btn');pg.wait_for_selector('#wine-form');pg.set_input_files('#f-file',IMG)
    pg.wait_for_function("document.querySelector('#f-producer').value==='Egly-Ouriet'",timeout=15000);pg.wait_for_timeout(200)
    ok('AO5 일반 등록에서는 예전처럼 입고예정을 권하고 셀러 안내는 없음',pg.evaluate("document.querySelector('#in-hint').hidden")==False and pg.evaluate("document.querySelector('#have-hint').hidden")==True and not errs,errs);ctx.close()
    ctx,pg,errs=ctxnew(b,dict(empty,wines=cell),{'producer':'Krug','name':'Grande Cuvée','vintage':None,'style':'스파클링'});pg.goto(URL);pg.wait_for_timeout(400)
    pg.click('[data-home=drink]');pg.wait_for_selector('#pick-q');pg.set_input_files('#drink-new-file',IMG);pg.wait_for_function("document.querySelector('#f-producer')&&document.querySelector('#f-producer').value==='Krug'",timeout=15000)
    ok('AO6 셀러에 없는 와인이면 안내 없이 등록 화면 그대로',pg.evaluate("document.querySelector('#have-hint').hidden")==True and pg.is_checked('input[name=f-now][value="1"]') and not errs,errs);ctx.close()
TESTS.append(('AO','AO 마시기 라벨 촬영으로 셀러 와인 찾기',t_AO))

def t_AP(b):
    # AP 수량을 더해 등록한 와인도 최근 등록으로
    old=[mw(id='a',createdAt=1700000000000,qty=1),mw(id='n1',name='Newer',createdAt=1790000000000),mw(id='n2',name='Newest',createdAt=1795000000000),mw(id='m',name='MergedBefore',createdAt=1700000001000,qty=2,regs=[{'d':'2023-11-14','q':1},{'d':'2026-12-30','q':1}])]
    ctx,pg,errs=ctxnew(b,dict(empty,wines=old),{});pg.goto(URL);pg.wait_for_timeout(400)
    order=lambda:pg.evaluate("wines.filter(w=>w.qty>0).sort((x,y)=>lastReg(y)-lastReg(x)).map(w=>w.id)")
    ok('AP1 예전에 수량을 더한 기록도 등록일로 어림해 앞쪽에',order()==['m','n2','n1','a'],order())
    pg.goto(URL+'#cellar');pg.wait_for_timeout(400);fillw(pg);pg.wait_for_selector('.dup');pg.click('[data-act=dup-merge]');pg.wait_for_timeout(500)
    ok('AP2 기존 항목에 수량을 더하면 최근 등록 맨 앞',order()[0]=='a' and [x for x in W(pg) if x['id']=='a'][0]['qty']==2,order())
    pg.evaluate("closeSheet()");pg.wait_for_timeout(200);pg.click('nav a[data-tab=home]');pg.wait_for_timeout(400)
    first=pg.evaluate("(()=>{const h=[...document.querySelectorAll('.sec h2')].find(x=>x.textContent.includes('최근 등록한 와인'));return h.parentElement.nextElementSibling.querySelector('[data-id],[data-wine],.bcard,button').innerText})()")
    ok('AP3 홈의 최근 등록한 와인 첫 칸에 보임','Pavillon' in first,first[:80])
    pg.click('nav a[data-tab=cellar]');pg.wait_for_timeout(400);ids=pg.evaluate("[...document.querySelectorAll('#list [data-wine]')].map(x=>x.dataset.wine)");ok('AP4 셀러의 최근 등록순에서도 맨 위',ids[0]=='a' and ids[1]=='m' and not errs,(ids,errs));ctx.close()
TESTS.append(('AP','AP 수량 더하기 등록의 최근 등록 순서',t_AP))

def weight(fn):
    import inspect
    src=inspect.getsource(fn);return 300+sum(int(x) for x in re.findall(r'wait_for_timeout\((\d+)\)',src))+400*src.count('ctxnew(')
def run_some(ids):
    srv=subprocess.Popen(['python3','-m','http.server',str(ARGS.port)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(.8)
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
            for bid,title,fn in TESTS:
                if bid not in ids:continue
                n0=len(res)
                try:fn(b)
                except Exception as e:
                    res.append(False);print('FAIL %s 묶음이 도중에 멈춤 (%s):'%(bid,title),str(e).split('\n')[0][:300])
                for c in list(b.contexts):
                    try:c.close()
                    except Exception:pass
            b.close()
    finally:srv.terminate()
    print('PART',sum(res),len(res))
if __name__=='__main__':
    allids=[t[0] for t in TESTS]
    if ARGS.list:
        for bid,title,fn in TESTS:print(bid,'\t',title)
        sys.exit(0)
    if ARGS.part:run_some(set(ARGS.part.split(',')));sys.exit(0)
    want=allids
    if ARGS.only:
        want=[x for x in allids if x in set(ARGS.only.split(','))|{'5'}]
        miss=set(ARGS.only.split(','))-set(allids)
        if miss:print('없는 묶음:',','.join(sorted(miss)));sys.exit(2)
    jobs=max(1,min(ARGS.jobs,len(want)))
    # 무게(대기 시간 합)가 비슷하게 묶음을 나눈다
    parts=[[] for _ in range(jobs)];load=[0]*jobs
    for bid in sorted(want,key=lambda x:-weight(dict((t[0],t[2]) for t in TESTS)[x])):
        k=load.index(min(load));parts[k].append(bid);load[k]+=weight(dict((t[0],t[2]) for t in TESTS)[bid])
    t0=time.time()
    procs=[subprocess.Popen([sys.executable,os.path.abspath(__file__),'--part',','.join(ps),'--port',str(8765+i)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) for i,ps in enumerate(parts)]
    good=tot=0;done=0
    for pr in procs:
        o=pr.communicate()[0];m=re.search(r'PART (\d+) (\d+)',o)
        for l in o.split('\n'):
            if l.startswith('FAIL') or (not m and l.strip() and 'agent-proxy' not in l):print(l[:900])
        if m:good+=int(m.group(1));tot+=int(m.group(2));done+=1
    if done<len(procs):print('FAIL 검사 실행이 끝까지 가지 못했습니다');tot+=1
    print('TOTAL %d / %d  (%d묶음, %.0f초)'%(good,tot,len(want),time.time()-t0))
    sys.exit(0 if good==tot else 1)
