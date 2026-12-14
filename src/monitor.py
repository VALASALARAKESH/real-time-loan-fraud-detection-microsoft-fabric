"""Offline batch reference: dedup, as-of bureau enrichment, review-only signals."""
import argparse, csv, json, re
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation
from collections import defaultdict
from pathlib import Path


def normalize_customer_id(value):
    m=re.fullmatch(r'CUST_?(\d+)',str(value),re.I)
    if not m: raise ValueError('unrecognized synthetic customer ID')
    return 'CUST'+str(int(m.group(1)))


def read_bureau(path):
    reports=defaultdict(dict); rejected=0
    with open(path, newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            try:
                cid=normalize_customer_id(row.get('CUSTOMER_ID') or row.get('CUST_OMER_ID'))
                day=date.fromisoformat(row['REPORT_DATE']); score=int(row['CREDIT_SCORE'])
                # Demo range only; real bureau range must be configured from its contract.
                if not 300<=score<=900: raise ValueError('score outside demo range')
                profile={'credit_score':score,'report_date':day.isoformat(),'active_loans':int(row['ACTIVE_LOANS'])}
                if profile['active_loans']<0: raise ValueError('negative loan count')
            except (ValueError,KeyError,TypeError): rejected+=1; continue
            if day in reports[cid] and reports[cid][day]!=profile:
                raise ValueError('conflicting bureau report at same customer/date; resolve upstream')
            reports[cid][day]=profile
    return reports,rejected


def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'))


def process(events,reports):
    groups=defaultdict(list); rejected=[]; duplicates=0
    for e in events:
        try:
            if not isinstance(e,dict) or not isinstance(e['event_id'],str) or not e['event_id'].strip(): raise ValueError()
            groups[e['event_id']].append(e)
        except (KeyError,ValueError,TypeError): rejected.append({'reason':'invalid_event_id'})
    apps=defaultdict(list)
    for eid, rows in groups.items():
        if len({canonical(r) for r in rows})>1:
            rejected.append({'event_id':eid,'reason':'conflicting_event_id','rows':len(rows)}); continue
        duplicates+=len(rows)-1; e=rows[0]
        try:
            a=e['application']; c=e['customer']; d=e['device']; aid=a['application_id']
            cid=normalize_customer_id(c['customer_id']); ts=datetime.fromisoformat(e['event_ts'].replace('Z','+00:00'))
            if ts.tzinfo is None: raise ValueError('timestamp must be aware')
            ts=ts.astimezone(timezone.utc)
            amount=Decimal(str(a['requested_amount']))
            if not isinstance(aid,str) or not aid.strip() or not amount.is_finite() or amount<=0 or amount!=amount.quantize(Decimal('0.01')): raise ValueError('invalid application')
            dev=d.get('device_id'); dtype=d.get('device_type')
            if not isinstance(dev,str) or not dev.strip(): raise ValueError('missing device')
            apps[aid].append((e, cid, ts, amount, dev, dtype))
        except (KeyError,TypeError,ValueError,AttributeError,InvalidOperation): rejected.append({'event_id':eid,'reason':'invalid_application'})
    accepted=[]; device_history=defaultdict(list)
    ordered=[]
    for aid, rows in apps.items():
        if len(rows)>1:
            rejected.append({'application_id':aid,'reason':'multiple_submission_events','rows':len(rows)}); continue
        ordered.append(rows[0])
    for e,cid,ts,amount,dev,dtype in sorted(ordered,key=lambda r:(r[2],r[0]['event_id'])):
        # Date-only bureau reports: use prior days only to avoid same-day lookahead.
        prior=[d for d in reports.get(cid,{}) if d<ts.date()]
        profile=reports[cid][max(prior)] if prior else None
        h=device_history[dev]; h[:]=[(t,c) for t,c in h if t>=ts-timedelta(minutes=10)]
        h.append((ts,cid)); reasons=[]
        if len({c for _,c in h})>=3: reasons.append('shared_device_review')
        if dtype not in ('ANDROID','IOS','WEB'): reasons.append('device_metadata_review')
        accepted.append({'application_id':e['application']['application_id'],'event_id':e['event_id'],
          'customer_id':cid,'event_ts':ts.isoformat(),'device_id':dev,'device_type':dtype,
          'requested_amount':str(amount),'bureau':profile,'review_reasons':reasons,'review_required':bool(reasons)})
    return {'applications':accepted,'rejected':rejected,'duplicate_events':duplicates,'summary':{
        'applications':len(accepted),'review_candidates':sum(a['review_required'] for a in accepted),
        'matched_bureau':sum(a['bureau'] is not None for a in accepted)}}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('events'); ap.add_argument('bureau'); ap.add_argument('--output',default='local_output/monitor.json'); a=ap.parse_args()
    reports,bad=read_bureau(a.bureau)
    events=[json.loads(line) for line in Path(a.events).read_text().splitlines() if line.strip()]
    out=process(events,reports); out['rejected_bureau_rows']=bad
    p=Path(a.output); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(out,indent=2)+'\n'); print(out['summary'])

if __name__=='__main__': main()
