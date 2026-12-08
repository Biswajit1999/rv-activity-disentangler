import unittest
from audit_stellar import compare

class MatchedControl(unittest.TestCase):
    def sample(self):
        orders=[*range(123,130),*range(98,105)]
        return [dict(pair=str(i),era=era,reasons=[],berv_km_s=i,orders={
            k:dict(rv_m_s=(i*100+15+(3 if k>=123 else 0) if era=='Run 1' else i*100),
                   snr=40) for k in orders})
            for i in range(6) for era in ('Run 1','Run 2')]

    def test_common_mode_cancels(self):
        r=compare(self.sample(),30,5)
        self.assertEqual(r['mean_m_s'],3)
        self.assertEqual(r['leave_one_pair_range_m_s'],[3,3])

    def test_same_orders_in_every_pair(self):
        rows=self.sample()
        rows[0]['orders'][123]['snr']=29
        r=compare(rows,30,5)
        self.assertNotIn(123,r['blue_orders'])
        self.assertEqual(r['mean_m_s'],3)
        self.assertEqual(compare(rows,50,5)['status'],'insufficient_support')

    def test_malformed_pair_fails(self):
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            rows=self.sample()
            compare(rows+[rows[0]],30,5)

if __name__=='__main__':unittest.main()
