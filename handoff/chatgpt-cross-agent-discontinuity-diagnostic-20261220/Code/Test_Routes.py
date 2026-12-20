"""Compare current and old claim treatment while preserving the owner's cash waterfall."""
import unittest

from NativeROW import OLD, clear_rows, old_destinations


class Routes(unittest.TestCase):
    def setUp(self):
        row = [{"payer":"ROW","payee":"NFC","year":2027,"item":"exports","out":30.0}]
        assignments = [{"origin":2027,"item":"exports","owner":"FIN","balance":15.0}]
        self.old_map, self.old_legs=old_destinations(row,assignments)
        self.claims=[("ROW","NFC","exports",30.0),*self.old_legs]
        self.funds={"ROW":24.0,"NFC":0.0,"FIN":0.0}
        self.sectors=tuple(self.funds)

    def test_old_priority_routes_to_actual_holder_first(self):
        a,_=clear_rows(self.claims,self.funds,self.sectors,"PROPORTIONAL")
        self.assertEqual(a,[0.,15.,9.])
        self.assertEqual(self.old_legs[0],("ROW","FIN",OLD+"0",15.0))

    def test_no_old_priority_changes_timing_but_preserves_holder(self):
        a,_=clear_rows(self.claims,self.funds,self.sectors,"NO_OLD_PRIORITY",old_map=self.old_map)
        self.assertEqual(a,[12.,12.,0.])
        self.assertEqual(sum(a),self.funds["ROW"])

    def test_no_old_priority_routing_enters_circular_clearing(self):
        a,_=clear_rows([*self.claims,("FIN","ROW","coupon",6.)],self.funds,self.sectors,
                       "NO_OLD_PRIORITY",old_map=self.old_map)
        self.assertEqual(a,[15.,15.,0.,6.])


if __name__=="__main__":
    unittest.main(verbosity=2)
