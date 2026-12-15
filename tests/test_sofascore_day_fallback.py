import unittest
from datetime import date, datetime
from io import StringIO
from unittest.mock import patch
from zoneinfo import ZoneInfo

from tools import sofascore


class SofaScoreFallbackTests(unittest.TestCase):
    def event(self, event_id, tournament, day='2026-09-12'):
        stamp = int(datetime.fromisoformat(day + 'T12:00:00').replace(tzinfo=ZoneInfo('Europe/Rome')).timestamp())
        return {'id': event_id, 'startTimestamp': stamp,
                'tournament': {'uniqueTournament': {'id': tournament}},
                'homeTeam': {'name':'KoPa'}, 'awayTeam': {'name':'Kumu'},
                'status': {'type':'finished'}, 'homeScore': {'current':3}, 'awayScore': {'current':1}}

    def test_404_uses_daily_only_kolmonen(self):
        match = self.event(1, 25914)
        other = self.event(2, 12345)
        wrong_day = self.event(3, 25914, '2026-09-13')
        def fake(url):
            if url.endswith('/seasons'):
                raise sofascore.SofaScoreHTTPError(404, url)
            return {'events':[match, other, wrong_day]}
        with patch.object(sofascore, 'get_json', side_effect=fake):
            self.assertEqual(sofascore.fetch_day('2026-09-12'), [match])

    def test_second_404_propagates_both_urls(self):
        with patch.object(sofascore, 'get_json', side_effect=lambda url: (_ for _ in ()).throw(sofascore.SofaScoreHTTPError(404, url))):
            with self.assertRaises(RuntimeError) as caught:
                sofascore.fetch_day('2026-09-12')
        self.assertIn('/seasons', str(caught.exception))
        self.assertIn('/scheduled-events/2026-09-12', str(caught.exception))

    def test_403_does_not_count_as_empty(self):
        with patch.object(sofascore, 'get_json', side_effect=sofascore.SofaScoreHTTPError(403, 'test')):
            with self.assertRaises(sofascore.SofaScoreHTTPError):
                sofascore.fetch_day('2026-09-12')

    def test_bad_alternative_response_is_an_error(self):
        def fake(url):
            if url.endswith('/seasons'):
                raise sofascore.SofaScoreHTTPError(404, url)
            return {}
        with patch.object(sofascore, 'get_json', side_effect=fake):
            with self.assertRaises(RuntimeError):
                sofascore.fetch_day('2026-09-12')

    def test_next_and_fallback_404_preserve_last_with_coverage_warning(self):
        today = date.today().isoformat()
        match = self.event(10, 25914, today)
        def fake(url):
            if url.endswith('/seasons'):
                return {'seasons':[{'id':91326, 'year':today[:4]}]}
            if '/events/last/' in url:
                return {'events':[match], 'hasNextPage':False}
            raise sofascore.SofaScoreHTTPError(404, url)
        capture = StringIO()
        with patch.object(sofascore, 'get_json', side_effect=fake), patch('sys.stdout', capture):
            self.assertEqual(sofascore.fetch_day(today), [match])
        self.assertIn('copertura della data richiesta potrebbe essere incompleta', capture.getvalue())
        self.assertIn('Gare future non verificabili', capture.getvalue())

    def test_next_failure_without_matches_is_not_silently_complete(self):
        today = date.today().isoformat()
        def fake(url):
            if url.endswith('/seasons'):
                return {'seasons':[{'id':91326, 'year':today[:4]}]}
            if '/events/last/' in url:
                return {'events':[], 'hasNextPage':False}
            raise sofascore.SofaScoreHTTPError(404, url)
        capture = StringIO()
        with patch.object(sofascore, 'get_json', side_effect=fake), patch('sys.stdout', capture):
            self.assertEqual(sofascore.fetch_day(today), [])
        self.assertIn('potrebbe essere incompleta', capture.getvalue())


if __name__ == '__main__':
    unittest.main()
