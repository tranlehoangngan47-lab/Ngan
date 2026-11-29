"""Regression checks for date, board, unit and reference-price joins."""
import unittest
import pandas as pd

from collect_market_snapshot import normalize_record, select_board
from market_overview import enrich_market_quotes, price_color, heatmap


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.trade = {'trades':[dict(symbol='FPT', boardId='G1', time='2026-11-20 14:45:00',
            matchPrice=45, avgPrice=45.126, totalVolumeTraded=1567080, grossTradeAmount=707.159915)]}
        self.definition = [dict(symbol='FPT', boardId='G1', time='2026-11-20 08:00:00',
            basicPrice=45.7, ceilingPrice=48.85, floorPrice=42.55)]
        self.frame = pd.DataFrame([dict(symbol='FPT',date='2026-11-20',close=45,
            change_pct=(45/45.7-1)*100,volume=15670800,turnover_proxy=45*15670800,
            sector='Tech',name='FPT')])

    def quote(self):
        return pd.DataFrame([normalize_record('FPT',self.trade,self.definition,'2026-11-22T00:00:00Z')])

    def test_lot_board(self):
        trade = self.trade['trades'][0]
        self.assertEqual(select_board({'trades':[dict(trade,boardId='G4'),trade]},'trades','FPT')['boardId'],'G1')
        self.assertEqual(select_board({'trades':[dict(trade,boardId='T1')]},'trades','FPT'),{})

    def test_native_units_preserved(self):
        row = self.quote().iloc[0]
        self.assertEqual(row.volume_raw,1567080)
        self.assertEqual(row.gross_trade_amount_raw,707.159915)
        enriched = enrich_market_quotes(self.frame,self.quote())
        self.assertEqual(enriched.volume.iloc[0],15670800)
        self.assertAlmostEqual(enriched.change_pct.iloc[0],(45/45.7-1)*100)
        self.assertTrue(enriched.api_reference_used.iloc[0])

    def test_post_close_definition_not_used(self):
        self.definition[0].update(time='2026-11-20 20:02:08',basicPrice=45)
        quotes = self.quote()
        self.assertFalse(quotes.reference_session_safe.iloc[0])
        enriched = enrich_market_quotes(self.frame,quotes)
        self.assertFalse(enriched.api_reference_used.iloc[0])
        self.assertTrue(pd.isna(enriched.basic_price.iloc[0]))
        self.assertAlmostEqual(enriched.change_pct.iloc[0],self.frame.change_pct.iloc[0])

    def test_stale_or_mismatched_trade_not_joined(self):
        for column, value in [('trade_date','2026-11-19'),('match_price',46)]:
            quotes = self.quote(); quotes.loc[0,column] = value
            enriched = enrich_market_quotes(self.frame,quotes)
            self.assertFalse(enriched.api_trade_matched.iloc[0])
            self.assertTrue(pd.isna(enriched.gross_trade_amount_raw.iloc[0]))

    def test_reference_colors(self):
        self.assertEqual(price_color(7,48.85,48.85,42.55),'#c95bff')
        self.assertEqual(price_color(-7,42.55,48.85,42.55),'#27c8e8')
        self.assertNotEqual(price_color(.01),price_color(0))

    def test_turnover_tree_total(self):
        frame = enrich_market_quotes(self.frame,self.quote())
        trace = heatmap(frame,'GTGD DNSE (G1)',True).data[0]
        self.assertEqual(trace.maxdepth,2)
        self.assertEqual(list(trace.values),[707.159915]*3)

    def test_one_decimal_labels_do_not_depend_on_customdata_formatting(self):
        frame = enrich_market_quotes(self.frame,self.quote())
        frame.loc[0,'change_pct'] = -3.1106796116504826
        trace = heatmap(frame,'Đều nhau').data[0]
        self.assertEqual(trace.text[-1],'-3.1%')
        self.assertIn('Biến động: -3.1%',trace.hovertext[-1])
        self.assertNotIn('110679',trace.hovertext[-1])
        self.assertEqual(frame.change_pct.iloc[0],-3.1106796116504826)


if __name__ == '__main__':
    unittest.main()
