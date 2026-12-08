import unittest

from analyze_extended import analyze
from select_extended import matches

class TestExtended(unittest.TestCase):
    def test_monotone_minimum_distance(self):
        a=[{'utc_date':f'2022-01-{d:02}'} for d in (1,2,3,29)]
        b=[{'utc_date':f'2023-01-{d:02}'} for d in (3,30)]
        self.assertEqual([x['utc_date'] for x,y in matches(a,b)],['2022-01-03','2022-01-29'])

    def test_chromatic_difference_and_fixed_order_support(self):
        rows=[]
        for month in range(1,7):
            for era,year,signal in [('Run 1',2022,4),('Run 2',2023,0)]:
                rows.append(dict(pair=f'{month:02}-01',era=era,reason=None,berv=1.,
                    utc_date=f'{year}-{month:02}-01',l2filename=f'{year}-{month}',
                    orders={i:(307*month+30*(year==2022)+signal*(i>122),40) for i in [*range(123,130),*range(98,105)]}))
        rows[0]['orders'][123]=(0,10)
        self.assertEqual(analyze(rows,30,5,set())['all']['mean'],4)
        self.assertNotIn(123,analyze(rows,30,5,set())['blue'])
        self.assertEqual(analyze(rows,50,5,set())['status'],'insufficient_support')

if __name__=='__main__':unittest.main()
