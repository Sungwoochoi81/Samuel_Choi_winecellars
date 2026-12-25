"""Ma Cave QA. 실행: python3 qa/qa.py (Playwright와 Chrome 필요). AI 응답은 모의 응답만 쓴다."""
import json,subprocess,time,sys,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
srv=subprocess.Popen(['python3','-m','http.server','8765'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
URL='http://localhost:8765/index.html'
res=[]
def ok(n,c,d=''):
    res.append(bool(c));print(('PASS ' if c else 'FAIL ')+n,'' if c else d)
PNG='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='
def ctxnew(b,data,reply):
    ctx=b.new_context(viewport={'width':412,'height':900},service_workers='block');pg=ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('cellar.v1',%s);localStorage.setItem('cellar.cfg',JSON.stringify({key:'k',model:'claude-opus-5-5',web:false,mig:'opus-5-5'}));window.__reply=%s;window.__prompts=[];const _f=window.fetch;window.fetch=async(u,o)=>{if(String(u).includes('api.anthropic.com')){const b=JSON.parse(o.body);window.__prompts.push(JSON.stringify(b.messages));return new Response(JSON.stringify({content:[{type:'text',text:JSON.stringify(window.__reply)}],stop_reason:'end_turn',usage:{}}),{status:200})}if(String(u).includes('open.er-api')||String(u).includes('frankfurter')||String(u).includes('exchangerate'))return new Response(JSON.stringify({rates:{KRW:1400},result:'success'}),{status:200});return _f(u,o)}"%(json.dumps(json.dumps(data)),json.dumps(reply)))
    return ctx,pg,errs
def read(pg):
    pg.goto(URL+'#incoming');pg.wait_for_timeout(500);pg.click('#direct-btn');pg.wait_for_timeout(300)
    pg.set_input_files('#direct-file-img' if pg.locator('#direct-file-img').count() else 'input[type=file][multiple]',{'name':'s.png','mimeType':'image/png','buffer':__import__('base64').b64decode(PNG)})
    pg.wait_for_selector('[data-act=draft-commit]',timeout=20000)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    base={'wines':[{'id':'w1','producer':'A','name':'a','qty':1,'style':'레드','createdAt':1,'about':'x','store':'Winezip'}],'drinks':[],'incoming':[{'id':'i1','producer':'P','name':'n','qty':1,'store':'XWINE','purchaseDate':'2026-12-01','createdAt':1}]}
    item=lambda **k:dict({'producer':'Castello dei Rampolla','name':'Sangiovese','vintage':2010,'style':'레드','country':'이탈리아','qty':1,'unitPrice':55,'currency':'EUR'},**k)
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
    # 2 AI가 목록의 표기로 답함(엑스와인→XWINE 추론은 AI 몫), 날짜 있음 → 알림 없음
    ctx,pg,errs=ctxnew(b,base,{'items':[item(purchaseDate='2026-12-20',store='XWINE')],'reply':'읽음'});read(pg)
    ok('B1 날짜·구매처를 모두 찾으면 알림 없이 그대로',pg.evaluate("inDraft[0].purchaseDate")=='2026-12-20' and pg.evaluate("inDraft[0].store")=='XWINE' and pg.locator('#review-notes').count()==0);ctx.close()
    # 3 목록에 없는 새 구매처 → 읽은 대로 + 보고
    ctx,pg,errs=ctxnew(b,base,{'items':[item(purchaseDate='2026-12-20',store='Vinello'),item(name='Chianti',purchaseDate='',store='Vinello')],'reply':'읽음'});read(pg)
    t=pg.inner_text('#review-notes')
    ok('C1 못 찾은 구매처는 읽은 대로 적고 확인 화면에 알림',pg.evaluate("inDraft.map(x=>x.store)")==['Vinello','Vinello'] and '"Vinello"' in t and '읽은 대로 적었습니다' in t and t.count('Vinello')==1,t)
    ok('C2 일부만 날짜가 없으면 몇 종인지 알림','1종은 오늘' in t and pg.evaluate("inDraft[0].purchaseDate")=='2026-12-20',t)
    ctx.close()
    # 4 구매처 목록이 아예 없을 때(첫 사용) → 구매처 알림 없음
    ctx,pg,errs=ctxnew(b,{'wines':[],'drinks':[],'incoming':[]},{'items':[item(purchaseDate='2026-12-20',store='Vinello')],'reply':'읽음'});read(pg)
    ok('D1 쓰던 구매처가 하나도 없으면 알림 없음',pg.locator('#review-notes').count()==0 and '구매처 이름 목록' not in pg.evaluate("window.__prompts[0]") and not errs,errs);ctx.close()
    # 5 스모크: 탭 이동·설정·등록 화면에서 오류 없음, 버전 일치
    ctx,pg,errs=ctxnew(b,base,{});pg.goto(URL);pg.wait_for_timeout(600)
    for h in ['#cellar','#incoming','#stats','#history','']:
        pg.evaluate("h=>{location.hash=h}",h);pg.wait_for_timeout(300)
    pg.click('#set-btn');pg.wait_for_timeout(300)
    sw=open(os.path.join(ROOT,'sw.js')).read()
    ok('S1 모든 탭과 설정이 오류 없이 열림',not errs and pg.evaluate("window.__booted")==True,errs)
    ok('S2 앱 버전과 sw.js 캐시 버전 일치',"cellar-v%d'"%pg.evaluate("BUILD.n") in sw and len(sw)>1500,pg.evaluate("BUILD.n"));ctx.close()
    b.close()
srv.terminate();print('TOTAL',sum(res),'/',len(res))
