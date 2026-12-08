"""Download only the preregistered NEID Level-2 files (approximately 2 GB)."""
import argparse
import csv
from astropy.table import Table
from nexsci_rv import NEIDArchive

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('manifest')
p.add_argument('outdir')
p.add_argument('--accept-large-download',action='store_true')
a=p.parse_args()
if not a.accept_large_download:
    p.error('approximately 2 GB; pass --accept-large-download on a suitable connection')
with open(a.manifest,newline='') as f:
    source=list(csv.DictReader(f))
if len(source)!=18 or len({x['l2filename'] for x in source})!=18:
    raise ValueError('expected 18 distinct FITS files in the fixed manifest')
table=Table(rows=[(x['l2filename'],x['l2filepath']) for x in source],names=('l2filename','l2filepath'))
NEIDArchive().download(table,outdir=a.outdir,data_level='l2',workers=4)
