"""Metadata-only comparison spanning the 2024 etalon maintenance window."""
import csv,json
from select_replication import query,write_csv
from select_upgrade import choose

if __name__=='__main__':
    rows=query('HD 10700','2023','2024','09-15','11-30')
    write_csv('maintenance_candidates.csv',rows)
    selected=list(choose(rows,('09','10','11')))
    if not selected: raise ValueError('No calendar pairs')
    write_csv('maintenance_manifest.csv',selected)
    print(json.dumps({'pairs':len(selected)//2,'coverage':{e:len({r['utc_date'] for r in rows if r['era']==e})
                                                         for e in ('pre','post')}},indent=2))
