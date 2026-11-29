import unittest
import pandas as pd
from realtime_market import LiveMarketFeed,project_snapshot,append_live_bar,combined_quotes,live_status
from market_overview import enrich_market_quotes


class RealtimeTests(unittest.TestCase):
    def setUp(self):
        self.feed=LiveMarketFeed(['FPT'],enabled=False)
        self.base=pd.DataFrame([dict(symbol='FPT',date='2026-11-20',open=45.6,high=46,low=44.65,
            close=45.,volume=15670800,previous_close=45.7,previous_date='2026-11-19',change_pct=-1.53)])

    def bar(self,date,close,updated='10:01:00'):
        stamp=pd.Timestamp(f'{date} {updated}',tz='Asia/Ho_Chi_Minh')
        self.feed.on_bar(dict(symbol='FPT',resolution='1D',type='STOCK',open=45.,high=max(45.,close),
            low=min(45.,close),close=close,volume=5000,time=int(stamp.normalize().timestamp()),lastUpdated=int(stamp.timestamp())))

    def test_new_session_uses_last_known_session(self):
        self.bar('2026-11-23',46)
        snapshot,latest,previous=project_snapshot(self.base,self.feed.snapshot(),'2026-11-20','2026-11-19',now='2026-11-23 10:02:00')
        self.assertEqual((latest,previous),('2026-11-23','2026-11-20'))
        self.assertAlmostEqual(snapshot.change_pct.iloc[0],(46/45-1)*100)
        self.assertEqual(self.base.close.iloc[0],45)

    def test_rollover_retains_previous_day(self):
        self.bar('2026-11-23',46)
        self.bar('2026-11-24',47)
        snapshot,latest,previous=project_snapshot(self.base,self.feed.snapshot(),'2026-11-20','2026-11-19',now='2026-11-24 10:02:00')
        self.assertEqual(previous,'2026-11-23')
        self.assertAlmostEqual(snapshot.change_pct.iloc[0],(47/46-1)*100)
        chart=append_live_bar(self.base,self.feed.snapshot(),'FPT',now='2026-11-24 10:02:00')
        self.assertEqual(len(chart),3)

    def test_stale_bar_does_not_become_today(self):
        self.bar('2026-11-20',46)
        snapshot,latest,_=project_snapshot(self.base,self.feed.snapshot(),'2026-11-20','2026-11-19',now='2026-11-23 10:02:00')
        self.assertEqual(snapshot.close.iloc[0],45)
        self.assertFalse(snapshot.is_realtime.iloc[0])

    def test_out_of_order_update_is_ignored(self):
        self.bar('2026-11-23',46,'10:02:00')
        self.bar('2026-11-23',44,'10:01:00')
        self.assertEqual(self.feed.snapshot()['bars']['FPT']['close'],46)
        self.assertEqual(self.feed.snapshot()['daily_bars']['2026-11-23']['FPT']['close'],46)

    def test_cached_rest_turnover_not_attached_to_later_intraday_bar(self):
        self.bar('2026-11-20',45,'15:00:00')
        snapshot,_,_=project_snapshot(self.base,self.feed.snapshot(),'2026-11-20','2026-11-19',now='2026-11-20 15:01:00')
        quotes=pd.DataFrame([dict(symbol='FPT',board_id='G1',trade_date='2026-11-20',trade_time='2026-11-20 10:00:00',
            match_price=45,gross_trade_amount_raw=50,definition_time='2026-11-20 08:00:00',
            basic_price=45.7,ceiling_price=48.85,floor_price=42.55)])
        result=enrich_market_quotes(snapshot,quotes)
        self.assertTrue(pd.isna(result.gross_trade_amount_raw.iloc[0]))

    def test_weekend_is_waiting_not_live(self):
        state=self.feed.snapshot();state.update(enabled=True,connections={'test':{'state':'connected'}})
        label=live_status(state,now='2026-11-22 11:00:00')
        self.assertIn('Chờ giao dịch',label)
        self.assertNotIn('REALTIME',label)


if __name__=='__main__':unittest.main()
