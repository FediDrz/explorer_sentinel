import unittest
from risk import assess
BASE=dict(temp=32,water=85,heart=78,inactivity=0,battery=95,hazard=False)
class RiskTests(unittest.TestCase):
 def test_normal(self): self.assertEqual(assess(BASE)['level'],'normal')
 def test_heat(self): self.assertEqual(assess({**BASE,'temp':44})['level'],'warning')
 def test_combined(self): self.assertEqual(assess({**BASE,'temp':49,'water':30})['level'],'critical')
 def test_inactivity(self): self.assertEqual(assess({**BASE,'inactivity':30})['level'],'critical')
 def test_hazard(self): self.assertEqual(assess({**BASE,'hazard':True})['level'],'critical')
 def test_water(self): self.assertEqual(assess({**BASE,'water':5})['level'],'critical')
if __name__=='__main__': unittest.main()
