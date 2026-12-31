"""Export sanitized retry history without deleting any logs.

Grouping uses file modification times, not actual execution times.
Exit 0 valid observations, 3 no valid observations, 2 invalid input.
"""
import argparse,json,sys
from pathlib import Path
from .attempt_history import write_attempt_history_report

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path);p.add_argument("destination",type=Path)
    p.add_argument("--max-entries",type=int,default=10000)
    p.add_argument("--since-epoch",type=float);p.add_argument("--until-epoch",type=float)
    p.add_argument("--bucket-seconds",type=int)
    a=p.parse_args(argv)
    try:
        r=write_attempt_history_report(a.directory,a.destination,max_entries=a.max_entries,since_epoch=a.since_epoch,until_epoch=a.until_epoch,bucket_seconds=a.bucket_seconds)
        observed=sum(r["runs"].values())
        print(json.dumps({"recorded_runs":observed,"ignored_entries":r["ignored_entries"],"bucket_count":len(r["mtime_buckets"]),"recovery_rate":r["recovery_rate"]}))
        return 0 if observed else 3
    except (OSError,ValueError,TypeError):
        print("History export error: invalid inputs or unreadable history",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
