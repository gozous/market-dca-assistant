"""No-network replay of public metadata and the append-only ledger."""
from datetime import datetime, timezone, timedelta
import json

import pytest
from scripts import public_watch as w


NOW=datetime(2027,1,1,17,tzinfo=timezone.utc)


def read(url):
    if url not in (w.FEEDS['fedspeech'],w.FEEDS['bis']):
        raise OSError('offline')
    host='www.bis.org' if url==w.FEEDS['bis'] else 'www.federalreserve.gov'
    return f"""<rss><item><pubDate>Thu, 31 Dec 2026 13:00:00 GMT</pubDate>
        <link>https://{host}/speech</link>
        <title>Financial stability and the outlook for the new year</title>
        </item></rss>""".encode()


def test_replay_preserves_first_seen_and_merges_syndication(tmp_path):
    b=w.collect(tmp_path,NOW,read)
    assert b['days']==[['2027-01-02',1]] and 'brk' in b['errors']
    assert b['items'][0]['d']=='2026-12-31'
    w.archive(tmp_path,b)
    replay=w.collect(tmp_path,NOW+timedelta(days=1),read)
    w.archive(tmp_path,replay)
    assert replay['items']==b['items']==list(w.history(tmp_path))
    assert w.usage(tmp_path,'2027')==(b['total_bytes'],)*2
    replay['items'][0]['f']='2026-12-31'
    with pytest.raises(ValueError):
        w.archive(tmp_path,replay)


def test_all_offline(tmp_path):
    def offline(url):
        raise OSError()
    with pytest.raises(ValueError):
        w.collect(tmp_path,NOW,offline)
    b=w.collect(tmp_path,NOW,read)
    w.archive(tmp_path,b)
    old=w.collect(tmp_path,NOW,offline)
    assert set(old['errors'])==set(w.HOSTS) and old['items']==b['items']


@pytest.mark.parametrize('limit',['LIMIT_YEAR','LIMIT_TOTAL'])
def test_no_write_past_budget(tmp_path,monkeypatch,limit):
    monkeypatch.setattr(w,limit,10)
    b=w.collect(tmp_path,NOW,read)
    w.archive(tmp_path,b)
    assert b['paused'] and not list(tmp_path.iterdir())


def test_invalid_content(tmp_path):
    with pytest.raises(ValueError):
        w.xml(b'<!DOCTYPE rss><rss/>')
    with pytest.raises(ValueError):
        w.event('brk','2027-01-01','https://www.sec.gov@untrusted.example/x','Bad','holding')
    b=w.collect(tmp_path,NOW,read)
    b['total_bytes']+=1
    with pytest.raises(ValueError):
        w.archive(tmp_path,b)
    assert not list(tmp_path.iterdir())


def test_holdings_exclude_options_and_new_names(monkeypatch):
    def submissions(url):
        return json.dumps({'cik':'1067983','filings':{'recent':{
            'reportDate':['2026-09-30','2026-06-30'],'filingDate':['2026-11-16','2026-08-14'],
            'accessionNumber':['A','B'],'form':['13F-HR','13F-HR']}}})
    def positions(key,read):
        return ({'a':['a',10,99],'b':['b',30,40]} if key=='A' else {'a':['a',20,60]}),w.SEC+key
    monkeypatch.setattr(w,'positions',positions)
    x=w.holdings(submissions,[])[0]['x']
    assert x[3:]==[[0,1,1],[['a',20,10]]]
    with pytest.raises(ValueError):
        w.holdings(lambda u:submissions(u).replace('13F-HR','13F-HR/A'),[])


def test_share_aggregation():
    row='<infoTable><nameOfIssuer>ABC</nameOfIssuer><cusip>123</cusip><value>50</value><sshPrnamtType>SH</sshPrnamtType><sshPrnamt>8</sshPrnamt></infoTable>'
    def fetch(url):
        if url.endswith('.json'):
            return '{"directory":{"item":[{"name":"table.xml"}]}}'
        return ('<root>'+row*2+row.replace('<value>','<putCall>Call</putCall><value>')+'</root>').encode()
    assert w.positions('0000000001-26-000001',fetch)[0]=={'123':['ABC',16,100]}


def test_projection_horizon_and_revisions():
    text='<th headers="xt1a2" id="xt1b2">2027</th>'
    for i,label in [(1,'Change in real GDP'),(3,'Unemployment rate'),(5,'PCE inflation'),(10,'Federal funds rate')]:
        for j,value in enumerate((label,'Prior projection')):
            text+=f'<tr><th id="xt1r{i+j}">{value}</th><td headers="xt1a2 xt1b2 row">{i+j}</td></tr>'
    assert w.projections('2026-12-09',lambda u:text.encode())['x']==[2027,1,2,3,4,5,6,10,11]
    with pytest.raises(ValueError):
        w.projections('2025-12-09',lambda u:text.encode())


def test_ledger_consistency():
    path=w.ROOT/'docs/data/latest.json'
    data=json.loads(path.read_bytes())
    b=data['public_watch']
    assert json.loads(w.snapshot_bytes(data))==data
    w.validate_watch(b)
    ledger={r['u']:r for r in w.history(w.ROOT/'records/public')}
    assert len(ledger)==b['count']
    assert all(ledger[r['u']]==r for r in b['items'])
