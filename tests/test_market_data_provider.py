import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import pandas as pd

from market_data_provider import (
    _search_phrase,
    format_market_context,
    format_price_answer,
    get_market_quote,
    is_direct_price_query,
)


class MarketDataProviderTests(unittest.TestCase):
    def _ticker_mock(self, history):
        ticker = Mock()
        ticker.history.return_value = history
        ticker.fast_info.get.return_value = "USD"
        return ticker

    def test_company_name_resolves_to_symbol_and_uses_recent_timestamped_quote(self):
        market_time = datetime.now(timezone.utc) - timedelta(minutes=2)
        history = pd.DataFrame(
            {"Close": [141.25]},
            index=pd.DatetimeIndex([market_time]),
        )
        ticker = self._ticker_mock(history)
        with patch(
            "market_data_provider.yf.Search",
            return_value=Mock(
                quotes=[
                    {
                        "symbol": "NVDA",
                        "shortname": "NVIDIA Corporation",
                        "quoteType": "EQUITY",
                    }
                ]
            ),
        ) as search, patch(
            "market_data_provider.yf.Ticker", return_value=ticker
        ):
            result = get_market_quote("What's the current price of NVIDIA?")

        self.assertIsNone(result.error)
        self.assertEqual(result.quote.symbol, "NVDA")
        self.assertEqual(result.quote.price, 141.25)
        self.assertEqual(result.quote.currency, "USD")
        self.assertEqual(result.quote.market_time, market_time)
        self.assertEqual(search.call_args.args[0], "NVIDIA")
        ticker.history.assert_called_once_with(
            period="5d",
            interval="1m",
            prepost=True,
            auto_adjust=False,
            timeout=8,
        )
        self.assertIn("Market data timestamp", format_market_context(result))

    def test_direct_price_question_is_answered_only_from_verified_quote(self):
        self.assertTrue(is_direct_price_query("What's NVIDIA's current price?"))
        self.assertFalse(is_direct_price_query("Should I buy NVIDIA at this price?"))
        self.assertFalse(
            is_direct_price_query("What's NVIDIA's price and market cap?")
        )
        market_time = datetime.now(timezone.utc) - timedelta(minutes=2)
        history = pd.DataFrame(
            {"Close": [141.25]},
            index=pd.DatetimeIndex([market_time]),
        )
        with patch(
            "market_data_provider.yf.Search",
            return_value=Mock(
                quotes=[
                    {
                        "symbol": "NVDA",
                        "shortname": "NVIDIA Corporation",
                    }
                ]
            ),
        ), patch(
            "market_data_provider.yf.Ticker",
            return_value=self._ticker_mock(history),
        ):
            response = format_price_answer(
                get_market_quote("What's NVIDIA's current price?")
            )

        self.assertIn("USD 141.25", response)
        self.assertIn(market_time.strftime("%b %d, %Y"), response)
        self.assertIn("not guaranteed real-time", response)

    def test_forecast_question_resolves_ticker_without_time_horizon(self):
        query = "what is the prediction price for nvda in 5 months"
        self.assertFalse(is_direct_price_query(query))
        self.assertEqual(
            _search_phrase("forecast price of NVDA over the next five months"),
            "NVDA",
        )

        market_time = datetime.now(timezone.utc) - timedelta(minutes=2)
        history = pd.DataFrame(
            {"Close": [141.25]},
            index=pd.DatetimeIndex([market_time]),
        )
        with patch(
            "market_data_provider.yf.Search",
            return_value=Mock(quotes=[{"symbol": "NVDA"}]),
        ) as search, patch(
            "market_data_provider.yf.Ticker",
            return_value=self._ticker_mock(history),
        ):
            result = get_market_quote(query)

        self.assertIsNone(result.error)
        self.assertEqual(result.quote.symbol, "NVDA")
        self.assertEqual(search.call_args.args[0], "nvda")

    def test_missing_and_stale_price_data_fail_closed_instead_of_guessing(self):
        with patch(
            "market_data_provider.yf.Search",
            return_value=Mock(
                quotes=[{"symbol": "NVDA", "shortname": "NVIDIA Corporation"}]
            ),
        ), patch(
            "market_data_provider.yf.Ticker",
            return_value=self._ticker_mock(pd.DataFrame()),
        ):
            missing = get_market_quote("current price of NVIDIA stock")

        self.assertIsNone(missing.quote)
        self.assertIn("no recent price data", missing.error)
        self.assertIn("I won't guess", format_price_answer(missing))

        old_history = pd.DataFrame(
            {"Close": [243.0]},
            index=pd.DatetimeIndex(
                [datetime.now(timezone.utc) - timedelta(days=10)]
            ),
        )
        with patch(
            "market_data_provider.yf.Search",
            return_value=Mock(
                quotes=[{"symbol": "NVDA", "shortname": "NVIDIA Corporation"}]
            ),
        ), patch(
            "market_data_provider.yf.Ticker",
            return_value=self._ticker_mock(old_history),
        ):
            stale = get_market_quote("current price of NVIDIA stock")

        self.assertIsNone(stale.quote)
        self.assertIn("stale price data", stale.error)
        self.assertIn(
            "do not provide a current price",
            format_market_context(stale).lower(),
        )


if __name__ == "__main__":
    unittest.main()
