"""Read tshark CSV from a file or stdin. No packets are transmitted."""
import argparse,csv,sys
from collections import deque
from datetime import datetime, timezone

def observe(source,ip,baseline):
    recent=deque()
    last=-float("inf")
    for row in csv.reader(source):
        if len(row)!=3 or row[1]!=ip: continue
        stamp=float(row[0])
        if stamp<last: raise ValueError("Capture must be chronological")
        last=stamp
        if row[2].lower()==baseline.lower(): continue
        recent.append(stamp)
        while recent and stamp-recent[0]>10: recent.popleft()
        if len(recent)>=2:
            yield f"{datetime.fromtimestamp(stamp,timezone.utc).isoformat()} ALERT possible ARP conflict for {ip}, expected {baseline}, observed {row[2]}"
            recent.clear()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--ip",default="192.168.77.10")
    p.add_argument("--mac",required=True)
    p.add_argument("file",nargs="?")
    args=p.parse_args()
    count=0
    for alert in observe(open(args.file) if args.file else sys.stdin,args.ip,args.mac):
        count+=1
        print(alert,flush=True)
    print("Alerts:",count)
