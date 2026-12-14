"""Generate synthetic events. No cloud network access unless --send is supplied."""
import argparse, json, os, time, uuid, random
from datetime import datetime, timezone, timedelta
from pathlib import Path


def generate(count, seed=42, run_id="demo", start=None):
    rng = random.Random(seed)
    start = start or datetime(2026, 1, 15, 12, tzinfo=timezone.utc)
    for i in range(count):
        n = i % 12 + 1
        yield {"event_id": f"{run_id}-EVT{i+1}", "event_ts": (start+timedelta(seconds=i)).isoformat(),
               "customer": {"customer_id": f"CUST{n}", "full_name": f"Synthetic Customer {n}",
                            "date_of_birth": "1990-01-01", "gender": "UNSPECIFIED", "city": "Demo City",
                            "state": "DEMO", "pincode": "000000", "employment_type": "SALARIED",
                            "annual_income": rng.randint(300000, 1500000), "ACCOUNT_OPEN_DATE": "2018-01-01",
                            "kyc_status": "VERIFIED", "customer_status": "ACTIVE"},
               "application": {"application_id": f"{run_id}-APP{i+1}", "channel": rng.choice(["MOBILE", "WEB", "BRANCH"]),
                               "loan_product": rng.choice(["PERSONAL", "HOME", "CAR"]), "purpose": "DEMO",
                               "requested_amount": rng.randint(10000, 1000000), "tenure_months": 24,
                               "interest_rate": 12.5, "branch_cd": "01", "application_status": "SUBMITTED"},
               "device": {"device_id": f"DEV{n}", "device_type": rng.choice(["ANDROID", "IOS", "WEB"]),
                          "os_version": "demo", "browser": "demo", "ip_address": "192.0.2.1",
                          "latitude": 0.0, "longitude": 0.0}}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--count', type=int, default=20)
    ap.add_argument('--seed',type=int,default=42); ap.add_argument('--output',default='local_output/events.jsonl')
    ap.add_argument('--send',action='store_true'); ap.add_argument('--delay',type=float,default=0.2)
    a=ap.parse_args()
    if a.count<1 or a.delay<0: ap.error('count must be positive and delay nonnegative')
    events=list(generate(a.count,a.seed,uuid.uuid4().hex if a.send else 'demo',datetime.now(timezone.utc) if a.send else None))
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(''.join(json.dumps(e)+'\n' for e in events))
    if a.send:
        from azure.eventhub import EventHubProducerClient, EventData
        with EventHubProducerClient.from_connection_string(os.environ['EVENT_HUB_CONNECTION_STRING'],eventhub_name=os.getenv('EVENT_HUB_NAME','loan_events')) as producer:
            for e in events:
                batch=producer.create_batch(partition_key=e['customer']['customer_id']); batch.add(EventData(json.dumps(e)))
                producer.send_batch(batch); time.sleep(a.delay)
    print(f'Generated {len(events)} synthetic events in {out}')

if __name__=='__main__': main()
