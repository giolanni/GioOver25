import unittest
from datetime import date, timedelta
from analysis.metrics import empirical_bands as b

class EmpiricalTests(unittest.TestCase):
    def rows(self):
        start = date(2026, 1, 1)
        return [dict(MatchDate=(start+timedelta(days=i)).isoformat(), PredictionDate=(start+timedelta(days=i)).isoformat(),
                     LeagueId='Italy_A', Home=f'H{i}', Away='A', Score='76', Over25='OK' if i%5 else 'KO', BTTS='KO')
                for i in range(40)]

    def test_chronological_split_and_target_market(self):
        rows = self.rows()
        record = b.calculate('v20', rows, date(2026, 3, 1))[0]
        self.assertEqual((record['TrainTotal'], record['TestTotal']), (28, 12))
        self.assertEqual(record['Stable'], 'YES')
        vg = b.calculate('vg1', rows, date(2026, 3, 1))[0]
        self.assertEqual(vg['TestOK'], 0)
        self.assertEqual(vg['Market'], 'BTTS')

    def test_conflicts_excluded_future_and_prediction_leakage(self):
        rows = self.rows()
        rows.append(dict(rows[0], Over25='KO' if rows[0]['Over25']=='OK' else 'OK'))
        rows[1]['PredictionDate'] = '2026-03-01'
        rows[2]['LeagueId'] = 'Australia_Test'
        record = b.calculate('v20', rows, date(2026, 3, 1))[0]
        self.assertEqual(record['Total'], 37)

    def test_driver_and_insufficient_data_are_neutral(self):
        row = dict(Band='ALTA', HomeAttackScore='13', Reason='AwayGA5=3.4', LeagueId='Italy_A')
        self.assertEqual(b.group_for('v28',row), 'ALTA|awayga:3+')
        self.assertIsNone(b.group_for('v28', dict(row,Reason='no driver')))
        record = {'AsOf':'2026-02-01','Stable':'YES'}
        db = {('v28','ALTA|awayga:3+'):record}
        self.assertIsNone(b.lookup('v28',row,db,date(2026,1,1)))
        self.assertEqual(b.lookup('v28',row,db,date(2026,2,1)),record)
        self.assertIsNone(b.lookup('v28',dict(row,LeagueId='Australia_X'),db,date(2026,2,1)))

    def test_fixed_score_does_not_override_special_driver(self):
        row = {'Band':'ALTA','ExpectedGoals':'5.6','Score':'90'}
        self.assertEqual(b.group_for('veg90', row),'ALTA|eg:5.5+')
        self.assertEqual(b.group_for('vg2.2', {'Band':'ALTA','Reason':'MinGFL5=2.40'}), 'ALTA|mingf:2.2-2.6')
        self.assertIsNone(b.group_for('vg3strict', {'Band':'ALTA','Reason':'missing'}))

if __name__ == '__main__': unittest.main()
