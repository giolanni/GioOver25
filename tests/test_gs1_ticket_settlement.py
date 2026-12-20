import csv
import os
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

from gioover25 import results_report as report

class TestSettlement(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=os.getcwd(); os.chdir(self.tmp.name)
        self.patch1=patch.object(report,'TICKETS',Path('tickets.csv')); self.patch1.start()
        self.patch2=patch.object(report,'VOID_FILE',Path('void.csv')); self.patch2.start()
        self.rows=[{'MatchDate':'2026-01-10','Rank':str(i),'LeagueId':'L','Home':'H'+str(i),'Away':'A',
                    'Band':'ALTA','KickoffOriginario':'15:00'} for i in range(1,4)]
        self.write(Path('tickets.csv'),self.rows,report.FIELDS)
        self.official=Path('data/storico/gs1_over/storico_gs1_over.csv')
        self.fields=['MatchDate','LeagueId','Home','Away','Status','HG','AG','Outcome']
    def tearDown(self):
        self.patch2.stop();self.patch1.stop();os.chdir(self.old);self.tmp.cleanup()
    def write(self,path,rows,fields):
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields,delimiter=';',extrasaction='ignore'); w.writeheader();w.writerows(rows)
    def save(self,outcomes):
        rows=[{**r,'Outcome':out,'Status':'FINALE' if out in ('OK','KO') else 'POSTICIPATA','HG':'2','AG':'1'} for r,out in zip(self.rows,outcomes)]
        self.write(self.official,rows,self.fields)
    def now(self,s):return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
    def test_deadline_and_fractional_payout_and_stability(self):
        self.save(['OK','OK',''])
        before,summary=report.ticket_summary(now=self.now('2026-01-13T13:59:59'))
        self.assertEqual(before['2026-01-10'][0],'IN ATTESA');self.assertEqual(summary['pending'],1)
        after,summary=report.ticket_summary(now=self.now('2026-01-13T14:00:00'))
        self.assertEqual(after['2026-01-10'][0],'VINTA'); self.assertEqual(after['2026-01-10'][1][2]['Outcome'],'VOID')
        self.assertAlmostEqual(summary['profit'],5*(2**(2/3))-5)
        self.save(['OK','OK','KO'])
        after,summary=report.ticket_summary(now=self.now('2026-01-14T14:00:00'))
        self.assertEqual(after['2026-01-10'][0],'VINTA'); self.assertEqual(after['2026-01-10'][1][2]['Outcome'],'VOID')
    def test_recovered_before_deadline_uses_result(self):
        self.save(['OK','OK','KO'])
        result,summary=report.ticket_summary(now=self.now('2026-01-13T13:00:00'))
        self.assertEqual(result['2026-01-10'][0],'PERSA');self.assertEqual(summary['profit'],-5)
        result,_=report.ticket_summary(now=self.now('2026-01-14T13:00:00'))
        self.assertEqual(result['2026-01-10'][0],'PERSA')
    def test_recovered_in_time_never_becomes_void(self):
        self.save(['OK','OK',''])
        before,_=report.ticket_summary(now=self.now('2026-01-12T12:00:00'))
        self.assertEqual(before['2026-01-10'][0],'IN ATTESA')
        self.save(['OK','OK','OK'])
        recovered,_=report.ticket_summary(now=self.now('2026-01-13T13:00:00'))
        self.assertEqual(recovered['2026-01-10'][0],'VINTA')
        final,summary=report.ticket_summary(now=self.now('2026-01-14T13:00:00'))
        self.assertEqual(final['2026-01-10'][1][2]['Outcome'],'OK')
        self.assertEqual(summary['profit'],5)
        self.assertFalse(report.VOID_FILE.exists())
    def test_missing_kickoff_waits_until_72h_after_end_of_day(self):
        for r in self.rows:r['KickoffOriginario']=''
        self.write(Path('tickets.csv'),self.rows,report.FIELDS);self.save(['OK','OK',''])
        result,_=report.ticket_summary(now=self.now('2026-01-13T22:59:59'))
        self.assertEqual(result['2026-01-10'][0],'IN ATTESA')
        result,_=report.ticket_summary(now=self.now('2026-01-13T23:00:00'))
        self.assertEqual(result['2026-01-10'][0],'VINTA')
    def test_deadline_is_72_elapsed_hours_across_daylight_saving(self):
        row={'MatchDate':'2026-03-27','KickoffOriginario':'15:00'}
        deadline, source=report._void_deadline(row)
        self.assertEqual(deadline,self.now('2026-03-30T14:00:00'))
        self.assertEqual(source,'ORARIO_ORIGINARIO')
    def test_all_void_refunds(self):
        self.save(['','',''])
        result,summary=report.ticket_summary(now=self.now('2026-01-14T12:00:00'))
        self.assertEqual(result['2026-01-10'][0],'RIMBORSATA');self.assertEqual(summary['profit'],0)
    def test_loss_before_other_event_is_void(self):
        self.save(['KO','OK',''])
        result,summary=report.ticket_summary(now=self.now('2026-01-10T18:00:00'))
        self.assertEqual(result['2026-01-10'][0],'PERSA');self.assertEqual(summary['profit'],-5)
    def test_two_picks_are_frozen_and_not_replaced(self):
        future=[{**r,'MatchDate':'2999-01-10'} for r in self.rows[:2]]
        self.write(Path('tickets.csv'),[],report.FIELDS)
        self.write(self.official,future,report.FIELDS)
        with patch.object(report.kickoff_times,'index',return_value={}), patch.object(report.kickoff_times,'kickoff',return_value='15:00'):
            self.assertEqual(report.freeze_tickets(),2)
            self.write(self.official,future+[{**self.rows[2],'MatchDate':'2999-01-10'}],report.FIELDS)
            self.assertEqual(report.freeze_tickets(),0)
        self.assertEqual(len(report.dr._read_csv(Path('tickets.csv'))),2)

    def test_two_pick_win_and_fractional_void(self):
        self.write(Path('tickets.csv'),self.rows[:2],report.FIELDS)
        self.save(['OK','OK'])
        ticket,summary=report.ticket_summary(now=self.now('2026-01-10T18:00:00'))
        self.assertEqual(ticket['2026-01-10'][0],'VINTA')
        self.assertAlmostEqual(summary['profit'],5*(2**(2/3))-5)
        self.save(['OK',''])
        ticket,summary=report.ticket_summary(now=self.now('2026-01-13T14:00:00'))
        self.assertEqual(ticket['2026-01-10'][0],'VINTA')
        self.assertEqual(ticket['2026-01-10'][1][1]['Outcome'],'VOID')
        self.assertAlmostEqual(summary['profit'],5*(2**(1/3))-5)

    def test_two_pick_lost_pending_and_refunded(self):
        self.write(Path('tickets.csv'),self.rows[:2],report.FIELDS)
        self.save(['KO','OK'])
        ticket,summary=report.ticket_summary(now=self.now('2026-01-10T18:00:00'))
        self.assertEqual(ticket['2026-01-10'][0],'PERSA')
        self.assertEqual(summary['profit'],-5)
        self.save(['OK',''])
        ticket,_=report.ticket_summary(now=self.now('2026-01-10T18:00:00'))
        self.assertEqual(ticket['2026-01-10'][0],'IN ATTESA')
        self.save(['',''])
        ticket,summary=report.ticket_summary(now=self.now('2026-01-13T14:00:00'))
        self.assertEqual(ticket['2026-01-10'][0],'RIMBORSATA')
        self.assertEqual(summary['profit'],0)

    def test_retrospective_two_pick_view_is_separate_from_balance(self):
        self.write(Path('tickets.csv'),[],report.FIELDS)
        rows=[{**self.rows[i], 'PredictionDate':'2026-01-10', 'Outcome':out}
              for i,out in enumerate(['OK','KO'])]
        self.write(self.official,rows,self.fields+['PredictionDate','Band','MinOverRateFull','DeltaGA'])
        ticket=report.reconstruct_two_pick_ticket(date(2026,1,10))
        self.assertEqual(ticket[0],'PERSA')
        self.assertEqual(len(ticket[1]),2)
        self.assertEqual(report.ticket_summary(now=self.now('2026-01-14T14:00:00'))[1]['losses'],0)
        self.assertEqual(report.dr._read_csv(Path('tickets.csv')),[])
        rows[0]['PredictionDate']='2026-01-11'
        self.write(self.official,rows,self.fields+['PredictionDate'])
        self.assertIsNone(report.reconstruct_two_pick_ticket(date(2026,1,10)))

    def test_no_ticket_with_just_one_pick(self):
        self.write(Path('tickets.csv'),self.rows[:1],report.FIELDS)
        self.save(['OK'])
        self.assertNotIn('2026-01-10',report.ticket_summary(now=self.now('2026-01-10T18:00:00'))[0])

    def test_freeze_saves_scheduled_kickoff(self):
        future=[{**r,'MatchDate':'2999-01-10'} for r in self.rows]
        self.write(Path('tickets.csv'),[],report.FIELDS)
        self.write(self.official,future,report.FIELDS)
        with patch.object(report.kickoff_times,'index',return_value={}), patch.object(report.kickoff_times,'kickoff',return_value='15:00'):
            self.assertEqual(report.freeze_tickets(),3)
        self.assertEqual([r['KickoffOriginario'] for r in report.dr._read_csv(Path('tickets.csv'))],['15:00']*3)

if __name__=='__main__':unittest.main()
