import unittest
from audit_upgrade import analyze,band,contrasts
from select_upgrade import choose

class UpgradeAudit(unittest.TestCase):
    def test_common_mode_cancels(self):
        self.assertEqual(contrasts(dict(blue_control=25,switch_candidate=28,red_control=27)),
                         contrasts(dict(blue_control=0,switch_candidate=3,red_control=2)))
        self.assertEqual(contrasts(dict(blue_control=25,switch_candidate=28,red_control=27))['switch_minus_mean_controls'],2)
    def test_stable_support_and_cut(self):
        rows=[]
        for i in range(1,7):
            for era,y,step in [('pre',2024,3),('post',2025,0)]:
                orders={j:dict(band=b,snr=45,rv_m_s=92*i+int(era=='pre')*21+(step if b=='switch_candidate' else 0))
                        for j,b in enumerate([*['blue_control']*5,*['switch_candidate']*5,*['red_control']*5])}
                rows.append(dict(pair=f'04-{i}',era=era,utc_date=f'{y}-04-{i:02}',
                                 orders=orders,berv=2.,fail=[],wavecal='LFCplusThAr'))
        self.assertEqual(analyze(rows,30,5)['means_m_s']['switch_minus_mean_controls'],3)
        rows[0]['orders'][5]['snr']=10
        self.assertNotIn(5,analyze(rows,30,5)['orders']['switch_candidate'])
        self.assertEqual(analyze(rows,50,5)['status'],'insufficient_support')
    def test_guard_bands_and_date_matching(self):
        self.assertIsNone(band(450));self.assertEqual(band(475),'switch_candidate')
        rows=[dict(era=era,obsdate=f'{year}-04-{i:02}T00',utc_date=f'{year}-04-{i:02}',l2filename=f'{year}_{i}')
              for era,year,days in [('pre',2024,[2,12,26]),('post',2025,[3,13,19])] for i in days]
        self.assertEqual(len(list(choose(rows))),4)

if __name__=='__main__':unittest.main()
