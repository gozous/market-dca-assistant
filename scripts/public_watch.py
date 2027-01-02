"""Public metadata only. No account, no LLM, no user records, no order signals."""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
KST = timezone(timedelta(hours=9))
FEEDS = {
    'fedpolicy':'https://www.federalreserve.gov/feeds/press_monetary.xml',
    'fedspeech':'https://www.federalreserve.gov/feeds/speeches.xml',
    'fedpaper':'https://www.federalreserve.gov/feeds/feds.xml',
    'ecb':'https://www.ecb.europa.eu/rss/press.html',
    'boj':'https://www.boj.or.jp/en/rss/whatsnew.xml',
    'boc':'https://www.bankofcanada.ca/content_type/press-releases/feed/',
    'boe':'https://www.bankofengland.co.uk/rss/speeches',
    'rba':'https://www.rba.gov.au/rss/rss-cb-speeches.xml',
    'bis':'https://www.bis.org/doclist/cbspeeches.rss',
    'paper':'https://www.bis.org/doclist/bispapers.rss',
}
MARKS = 'https://www.oaktreecapital.com/insights/memos'
FED = 'https://www.federalreserve.gov/monetarypolicy/fomcprojtabl'
SEC = 'https://www.sec.gov/Archives/edgar/data/1067983/'
SUBMISSIONS = 'https://data.sec.gov/submissions/CIK0001067983.json'
HOSTS = {k:urlsplit(u).netloc for k,u in {**FEEDS,'marks':MARKS,'brk':SEC,'sep':FED}.items()}
LIMIT_YEAR, LIMIT_TOTAL, LIMIT_SITE = 30_000_000, 300_000_000, 50_000_000
MAX_WATCH, MAX_ROWS = 110_000, 230
KINDS = ('speech','paper','policy','outlook','holding')
TOPICS = {
    'ai':r'\bAI\b|artificial intelligence|data cent(?:er|re)',
    'inflation':r'inflation|wage|price index',
    'rates':r'policy rate|interest rate|monetary policy|fomc|open market|central bank|rate decision',
    'risk':r'financial stability|credit|debt|lending|liquidity|bond|financing',
    'fx':r'exchange rate|foreign exchange|\bFX\b|dollar|reserve asset',
    'activity':r'economy|employment|labor|labour|growth|GDP|economic',
}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def get(url):
    if urlsplit(url).netloc not in {*HOSTS.values(),'data.sec.gov'} or not url.startswith('https://'):
        raise ValueError('origin')
    if url.startswith((SEC,SUBMISSIONS)):
        time.sleep(.35)
    req=Request(url,headers={'User-Agent':'Market DCA Assistant (https://github.com/gozous/market-dca-assistant)'})
    with build_opener(NoRedirect).open(req,timeout=10) as r:
        raw=r.read(1500001)
    if len(raw)>1500000:
        raise ValueError('size')
    return raw


def xml(raw):
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper() or b'\x00' in raw:
        raise ValueError('unsupported markup')
    return ET.fromstring(raw)


def clean(text,limit):
    return ' '.join(unescape(re.sub('<[^>]*>',' ',text or '')).split())[:limit]


def valid_link(source,url):
    parsed=urlsplit(url)
    return (parsed.scheme=='https' and parsed.netloc==HOSTS.get(source) and len(url)<420
            and re.fullmatch(r'/[A-Za-z0-9_~./%+-]+',parsed.path) and '..' not in parsed.path
            and not parsed.query and not parsed.fragment)


def event(source,published,url,title,kind,actor='',extra=None):
    title=clean(title,148)
    if not title or not valid_link(source,url):
        raise ValueError('invalid event')
    topic=next((k for k,r in TOPICS.items() if re.search(r,title,re.I)),'other')
    return dict(s=source,d=published,u=url,t=title,k=kind,a=clean(actor,62),q=topic,x=extra)


def parse_feed(source,raw):
    result=[]
    for node in xml(raw).findall('.//{*}item')[:80]:
        def item(key):
            return (node.findtext('{*}'+key) or '').strip()
        try:
            stamp=item('pubDate') or item('date')
            dt=parsedate_to_datetime(stamp) if ',' in stamp else datetime.fromisoformat(stamp.replace('Z','+00:00'))
            pub=dt.date().isoformat()
            link=item('link').replace('http://','https://',1).replace('.eu//','.eu/')
            title=clean(item('title'),148)
            actor=item('creator')
            kind='speech'
            if source in ('paper','fedpaper'):
                kind='paper'
            elif source=='fedpolicy':
                kind='policy'
            elif source=='boc':
                if not re.search('policy rate|interest rate',title,re.I):
                    continue
                kind='policy'
            elif source=='boj':
                if not any(x in link for x in ('/mopo/','/koen/','/research/','/announcements/')):
                    continue
                kind='speech' if '/koen/' in link else 'policy' if '/mopo/' in link else 'paper'
            elif source=='ecb':
                if '/inter/' in link or '/sp/' in link or ':' in title[:45]:
                    actor=title.split(':')[0] if ':' in title else ''
                elif 'monetary policy' in title.lower():
                    kind='policy'
                else:
                    kind='paper'
            elif source=='fedspeech':
                actor=title.split(',')[0]
            elif source=='boe' and ' by ' in title:
                actor=title.rsplit(' by ',1)[-1]
            result.append(event(source,pub,link,title,kind,actor))
        except (ValueError,TypeError,OverflowError):
            continue
    if not result:
        raise ValueError('no usable metadata')
    return result


def memos(raw):
    text=raw.decode('utf-8')
    items=[]
    for stamp,path,title in re.findall(r'<time [^>]*?datetime=">?(\d{4}-\d\d-\d\d)[^"]*"[^>]*>[^<]*</time>\s*<a [^>]*href="(/insights/memo/[a-z0-9-]+)"[^>]*>([^<]+)',text):
        items.append(event('marks',stamp,'https://www.oaktreecapital.com'+path,title,'speech','Howard Marks'))
    if not items:
        raise ValueError('memo format')
    return items[:6]


def projections(pub,read):
    url=FED+pub.replace('-','')+'.htm'
    text=read(url).decode('utf-8-sig')
    year=int(re.search(r'headers="xt1a2" id="xt1b2">(\d{4})</th>',text)[1])
    if year!=int(pub[:4])+1:
        raise ValueError('horizon')
    cells=[]
    for i,label in [(1,'Change in real GDP'),(3,'Unemployment rate'),(5,'PCE inflation'),(10,'Federal funds rate')]:
        for j in (i,i+1):
            body=text.split('id="xt1r'+str(j)+'">')[1].split('</tr>')[0]
            if not (body.startswith(label) if i==j else 'projection' in body.split('</th>')[0].lower()):
                raise ValueError('projection row')
            cells.append(float(re.search(r'headers="xt1a2 xt1b2 [^"]+">(-?\d+(?:\.\d+)?)</td>',body)[1]))
    return event('sep',pub,url,'미국 연준 경제전망 중앙값','outlook','FOMC',[year,*cells])


def positions(accession,read):
    if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',accession):
        raise ValueError('invalid accession')
    base=SEC+accession.replace('-','')+'/'
    entries=json.loads(read(base+'index.json'))['directory']['item']
    name,=[e['name'] for e in entries if re.fullmatch(r'[\w.-]+\.xml',e['name'],re.ASCII) and e['name']!='primary_doc.xml']
    values={}
    for row in xml(read(base+name)).findall('.//{*}infoTable'):
        if row.find('{*}putCall') is not None or row.findtext('.//{*}sshPrnamtType')!='SH':
            continue
        key=row.findtext('{*}cusip')
        if not key:
            raise ValueError('identifier')
        entry=values.setdefault(key,[clean(row.findtext('{*}nameOfIssuer'),45),0,0])
        entry[1]+=int(row.findtext('.//{*}sshPrnamt'))
        entry[2]+=int(row.findtext('{*}value'))
    if not values:
        raise ValueError('empty report')
    return values,base+accession+'-index.htm'


def holdings(read,existing):
    doc=json.loads(read(SUBMISSIONS))
    if int(doc['cik'])!=1067983:
        raise ValueError('manager')
    recent=doc['filings']['recent']
    rows=[(recent['reportDate'][i],recent['filingDate'][i],recent['accessionNumber'][i],form)
          for i,form in enumerate(recent['form']) if form.startswith('13F-HR')]
    (end,pub,ref,form),(before,_,prior,oldform)=rows[:2]
    if form!='13F-HR' or oldform!='13F-HR' or not 88<=(date.fromisoformat(end)-date.fromisoformat(before)).days<=93:
        raise ValueError('amendment or gap')
    cached=next((r for r in existing if r['s']=='brk' and ref in r['u'] and prior in r['x'][2]),None)
    if cached:
        return [cached]
    cur,url=positions(ref,read)
    prev,old_url=positions(prior,read)
    common=sorted(cur.keys() & prev.keys(),key=lambda k:(-cur[k][2],k))
    if not common:
        raise ValueError('no overlap')
    counts=[sum(cur[k][1]>prev[k][1] for k in common),sum(cur[k][1]<prev[k][1] for k in common),len(common)]
    rows=[[cur[k][0],prev[k][1],cur[k][1]] for k in common if cur[k][1]!=prev[k][1]][:5]
    return [event('brk',pub,url,'버크셔 해서웨이 · 분기 보유 공시','holding','Berkshire Hathaway',
                  [before,end,old_url,counts,rows])]


def encode(obj):
    return (json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()


def require(ok):
    if not ok:
        raise ValueError('public watch validation failed')


def check_event(r):
    require(set(r)==set('sdutkaqxf') and r['s'] in HOSTS and r['k'] in KINDS)
    require(r['q'] in {*TOPICS,'other'} and valid_link(r['s'],r['u']))
    for name,limit in [('t',148),('a',62)]:
        require(isinstance(r[name],str) and r[name]==clean(r[name],limit))
    for key in ('d','f'):
        require(date.fromisoformat(r[key]).isoformat()==r[key])
    require(r['d']<=r['f'] and r['t'])
    x=r['x']
    if r['s']=='sep':
        require(r['k']=='outlook' and len(x)==9 and x[0]==int(r['d'][:4])+1 and
                all(type(n) in (float,int) and -100<n<100 for n in x[1:]))
    elif r['s']=='brk':
        require(r['k']=='holding' and len(x)==5 and valid_link('brk',x[2]) and
                date.fromisoformat(x[0])<date.fromisoformat(x[1])<=date.fromisoformat(r['d']))
        require(len(x[3])==3 and all(type(n)==int and 0<=n<10000 for n in x[3])
                and sum(x[3][:2])<=x[3][2] and len(x[4])<=5)
        for title,a,b in x[4]:
            require(title and title==clean(title,45) and all(type(n)==int and 0<=n<10**13 for n in (a,b)))
    else:
        require(x is None and r['k'] not in ('outlook','holding'))
    require(len(encode(r))<=2300)


def validate_watch(block):
    require(set(block)=={'asof','items','days','errors','year_bytes','total_bytes','count','paused'})
    require(len(encode(block))<=MAX_WATCH and date.fromisoformat(block['asof']).isoformat()==block['asof'])
    require(type(block['paused'])==bool and len(block['errors'])<=len(HOSTS) and set(block['errors'])<=set(HOSTS))
    require(all(type(block[k])==int for k in ('year_bytes','total_bytes','count')))
    require(0<=block['year_bytes']<=min(LIMIT_YEAR,block['total_bytes']) and block['total_bytes']<=LIMIT_TOTAL)
    days=block['days']
    require(isinstance(days,list) and len(days)<=365 and days==sorted(days) and len(dict(days))==len(days))
    for stamp,count in days:
        require(date.fromisoformat(stamp).isoformat()==stamp<=block['asof'] and type(count)==int and count>0)
    require(sum(dict(days).values())<=block['count'])
    require(isinstance(block['items'],list) and isinstance(block['errors'],list))
    require(len(block['items'])<=MAX_ROWS and len(block['items'])<=block['count'])
    require(len({r['u'] for r in block['items']})==len(block['items']))
    for row in block['items']:
        check_event(row)
        require(row['f']<=block['asof'])


def history(root):
    for path in sorted(root.glob('????-??.jsonl')):
        with path.open('rb') as f:
            for line in f:
                yield json.loads(line)


def usage(root,year):
    sizes={p.name:p.stat().st_size for p in root.glob('????-??.jsonl')}
    return sum(n for k,n in sizes.items() if k.startswith(year+'-')),sum(sizes.values())


def identity(r):
    # Merge only descriptive, equivalent speech headings across syndication feeds.
    if r['k']!='speech':
        return None
    title=re.sub(r"^(?:speech:|[^,]{1,20}, |[^:]{1,32}: )","",r['t'].casefold())
    title=re.split(r"\s*[–−-]\s*speech by ",title)[0]
    key=re.sub('[^a-z0-9]','',title)
    return key if len(key)>=32 else None


def collect(root,now,read=get):
    from concurrent.futures import ThreadPoolExecutor
    stamp=now.astimezone(KST).date().isoformat()
    annual,total=usage(root,stamp[:4])
    # Keep URL keys and a bounded rolling window only. Older records stay in Git.
    days=Counter()
    seen=set()
    topics={}
    recent=[]
    for r in history(root):
        days[r['f']]+=1
        seen.add(r['u'])
        if r['d']>=(now.date()-timedelta(days=190)).isoformat():
            recent.append(r)
            if identity(r):
                topics[identity(r)]=r
    new=[]
    errors=[]
    feeds={k:(lambda k=k:parse_feed(k,read(FEEDS[k]))) for k in FEEDS}
    feeds['marks']=lambda:memos(read(MARKS))
    feeds['brk']=lambda:holdings(read,recent)
    paused=annual>=LIMIT_YEAR or total>=LIMIT_TOTAL
    if not paused:
        with ThreadPoolExecutor(max_workers=4) as pool:
            tasks={k:pool.submit(fn) for k,fn in feeds.items()}
            for source,job in tasks.items():
                try:
                    rows=job.result()
                    if not rows:
                        raise ValueError('empty')
                    new.extend(rows)
                except Exception:
                    errors.append(source)
        try:
            day=max(r['d'] for r in new if r['s']=='fedpolicy' and 'economic projections' in r['t'].lower())
            if not any(r['s']=='sep' and r['d']==day for r in recent):
                new.append(projections(day,read))
        except Exception:
            errors.append('sep')
    if len(errors)==len(HOSTS) and not recent:
        raise ValueError('no public feeds')
    # Most recent per-source coverage before filling any remaining slots.
    by_source={}
    for item in sorted(new,key=lambda r:r['d'],reverse=True):
        if not (now.date()-timedelta(days=185)).isoformat()<=item['d']<=stamp:
            continue
        try:
            item={**item,'f':stamp}
            check_event(item)
        except (ValueError,KeyError,TypeError):
            if item['s'] not in errors:
                errors.append(item['s'])
            continue
        if item['u'] not in seen:
            by_source.setdefault(item['s'],[]).append(item)
    from itertools import zip_longest
    added=[]
    for group in zip_longest(*by_source.values()):
        for r in group:
            if not r or r['u'] in seen:
                continue
            key=identity(r)
            previous=topics.get(key)
            if (previous and previous['s']!=r['s'] and
                    abs((date.fromisoformat(previous['d'])-date.fromisoformat(r['d'])).days)<=30):
                continue
            size=len(encode(r))
            if size+annual>LIMIT_YEAR or size+total>LIMIT_TOTAL:
                paused=True
                continue
            if len(added)>=MAX_ROWS-20 or sum(len(encode(x)) for x in added)+size>70000:
                paused=True
                continue
            seen.add(r['u'])
            annual+=size
            total+=size
            days[r['f']]+=1
            added.append(r)
            if key:
                topics[key]=r
    keep=added[:]
    size=sum(len(encode(r)) for r in keep)
    for r in sorted(recent,key=lambda r:(r['s'] in ('sep','brk','marks'),r['d']),reverse=True):
        n=len(encode(r))
        if len(keep)<MAX_ROWS and size+n<MAX_WATCH-9000:
            keep.append(r)
            size+=n
    block=dict(asof=stamp,days=[list(pair) for pair in sorted(days.items())[-365:]],items=sorted(keep,key=lambda r:r['d'],reverse=True),errors=sorted(set(errors)),
               year_bytes=annual,total_bytes=total,count=len(seen),paused=paused)
    validate_watch(block)
    return block


def archive(root,block):
    validate_watch(block)
    stamp=block['asof']
    known=set()
    days=Counter()
    current={r['u']:r for r in block['items']}
    for r in history(root):
        require(r['u'] not in known and current.get(r['u'],r)==r)
        known.add(r['u'])
        days[r['f']]+=1
    pending=[r for r in block['items'] if r['u'] not in known]
    require(all(r['f']==stamp for r in pending))
    days[stamp]+=len(pending)
    require(block['days']==[list(pair) for pair in sorted((+days).items())[-365:]])
    content=b''.join(map(encode,pending))
    annual,total=usage(root,stamp[:4])
    require((annual+len(content),total+len(content),len(known)+len(pending))==
            (block['year_bytes'],block['total_bytes'],block['count']))
    if not pending:
        return
    root.mkdir(parents=True,exist_ok=True)
    path=root/(stamp[:7]+'.jsonl')
    require(not path.is_symlink())
    with path.open('ab') as f:
        f.write(content)


def site_size(directory):
    size=sum(p.stat().st_size for p in directory.rglob('*') if p.is_file() and ".git" not in p.parts)
    require(size<=LIMIT_SITE)
    return size


def snapshot_bytes(data):
    # Preserve the existing market document and one compact line per event.
    market = {k:v for k,v in data.items() if k!='public_watch'}
    watch = dict(data['public_watch'])
    items = watch.pop('items')
    metadata=json.dumps(watch,ensure_ascii=False,allow_nan=False)
    lines=',\n'.join('    '+encode(row).decode().strip() for row in items)
    return (json.dumps(market,ensure_ascii=False,indent=2,allow_nan=False)[:-2]+
            ',\n  "public_watch": '+metadata[:-1]+', "items": [\n'+lines+'\n  ]}\n}').encode()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['collect','archive'])
    args=parser.parse_args()
    path=ROOT/'docs/data/latest.json'
    root=ROOT/'records/public'
    data=json.loads(path.read_bytes())
    if args.mode=='collect':
        block=collect(root,datetime.now(timezone.utc))
        data['public_watch']=block
        tmp=path.with_suffix('.tmp')
        raw=snapshot_bytes(data)
        require(site_size(path.parents[1])-path.stat().st_size+len(raw)<=LIMIT_SITE)
        tmp.write_bytes(raw)
        os.replace(tmp,path)
    else:
        block=data.get('public_watch')
        if not block:
            return
        archive(root,block)
    print(f"Public records {block['count']}, annual {block['year_bytes']}/{LIMIT_YEAR} B, total {block['total_bytes']}/{LIMIT_TOTAL} B")
    if block['paused'] or block['errors']:
        print("::warning::Public feed partial or capped",block['errors'])


if __name__=='__main__':
    main()
