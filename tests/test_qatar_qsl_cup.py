import csv
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from tools.prepare_input import RegistryRow, resolve, resolve_match
from tools.diretta_mobile import RawMatch, convert
from gioover25.rank_matches_v2 import load_group_histories, calculate_team_ppg_before_match, get_group_league_ids, infer_fixture_round

class QatarCupTests(unittest.TestCase):
    def setUp(self):
        self.registry=[RegistryRow('Qatar_QSL','Qatar','QSL'),RegistryRow('Qatar_QSL_CUP','Qatar','QSL Cup'),RegistryRow('Qatar_QSL2','Qatar','QSL 2')]
    def test_exact_cup_and_league_are_separate_for_rank_and_results(self):
        for mode, score in (('rank','-'),('results','2-1')):
            with self.subTest(mode=mode):
                raw=[RawMatch('QATAR','QSL Cup','14:00','Al Arabi','Lusail',score),RawMatch('QATAR','QSL','14:00','A','B',score)]
                result, _, _, _ = convert(raw,0,mode,self.registry)
                self.assertEqual([x.league_id for x in result],['Qatar_QSL_CUP','Qatar_QSL'])
    def test_cup_cannot_fallback_to_league_even_with_team_mapping(self):
        reg=self.registry[:1]
        with patch('tools.prepare_input.resolve_team_mapping',return_value='Qatar_QSL'):
            self.assertIsNone(resolve_match(reg,'QATAR','QSL Cup','Al Arabi','Lusail'))
            self.assertIsNone(resolve(reg,'QATAR','QSL Cup'))
            self.assertEqual(resolve_match(self.registry,'QATAR','QSL Cup','Al Arabi','Lusail'),'Qatar_QSL_CUP')
        self.assertIsNone(resolve(reg,'QATAR','Qatar Cup'))
    def test_current_cup_counts_exclude_league(self):
        ids=get_group_league_ids('Qatar_QSL_CUP','',[])
        self.assertEqual(ids,['Qatar_QSL_CUP'])
        histories=load_group_histories(ids)
        for home,away,expected in [('Al Arabi','Lusail',(2,3)),('Al Kharitiyath','Al Bidda',(3,3)),('Al Shahaniya','Al Mesaimeer',(2,3))]:
            counts=[calculate_team_ppg_before_match(team=team,source_league_id='Qatar_QSL_CUP',histories=histories,match_date=date(2026,12,28))[0] for team in (home,away)]
            self.assertEqual(tuple(counts),expected)
    def test_round_remains_four_for_remaining_28_december_fixtures(self):
        matches=load_group_histories(['Qatar_QSL_CUP'])['Qatar_QSL_CUP']
        self.assertEqual(infer_fixture_round('Qatar_QSL_CUP',matches,date(2026,12,28)),4)
        self.assertEqual(infer_fixture_round('Qatar_QSL_CUP',matches,date(2027,1,19)),5)

    def test_33_cup_results_and_no_cup_dates_in_qsl(self):
        def read(p):
            with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=';'))
        cup=read('data/storico/risultati/Qatar_QSL_CUP.csv');league=read('data/storico/risultati/Qatar_QSL.csv')
        cup_keys={(r['MatchDate'],r['Home'],r['Away']) for r in cup}
        league_keys={(r['MatchDate'],r['Home'],r['Away']) for r in league}
        self.assertEqual(len([r for r in cup if r['Round'] in ('1','2','3')]),27)
        self.assertIn(('2026-12-20','Muaither SC','Qatar SC'),cup_keys)
        self.assertNotIn(('2026-12-20','Muaither SC','Qatar SC'),league_keys)
        self.assertIn(('2026-12-05','Lusail','Al-Rayyan'),league_keys)

if __name__=='__main__':unittest.main()
