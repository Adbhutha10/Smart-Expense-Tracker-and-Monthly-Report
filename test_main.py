import unittest
from main import Tracker,Transaction
class Tests(unittest.TestCase):
    def setUp(self): self.t=Tracker(':memory:')
    def tearDown(self): self.t.db.close()
    def tx(self,amount=100): return Transaction('2026-11-01','expense','Food',amount)
    def test_zero(self): self.assertRaises(ValueError,self.tx,0)
    def test_negative(self): self.assertRaises(ValueError,self.tx,-1)
    def test_date(self): self.assertRaises(ValueError,Transaction,'bad','expense','Food',10)
    def test_category(self): self.assertRaises(ValueError,Transaction,'2026-11-01','expense','bad',10)
    def test_empty(self): self.assertEqual(self.t.report('2026-11')[:3],(0,0,0))
    def test_missing(self): self.assertRaises(ValueError,self.t.edit,99,self.tx())
    def test_crud(self):
        i=self.t.add(self.tx()); self.t.edit(i,self.tx(200)); self.assertEqual(self.t.report('2026-11')[1],200); self.t.delete(i); self.assertEqual(len(self.t.records()),0)
    def test_report(self):
        self.t.add(self.tx()); self.t.add(Transaction('2026-11-02','income','Salary',500)); self.assertEqual(self.t.report('2026-11')[:3],(500,100,400))
if __name__=='__main__': unittest.main()
