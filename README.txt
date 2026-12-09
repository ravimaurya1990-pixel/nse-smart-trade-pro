NSE SMART TRADE PRO — standalone source project
Requires Python 3.10+, internet, and an authorized Upstox API access token.
1. pip install -r requirements.txt
2. Set UPSTOX_ACCESS_TOKEN in your server environment (never in browser code).
3. python app.py
4. Open http://127.0.0.1:8000 in Chrome on that computer.
For Android access deploy to an HTTPS Python hosting service with authentication and a production WSGI server. Do not expose the Flask development server publicly. Token renewal, hosting and access control are not included.
API documentation: https://upstox.com/developer/api-documentation/
Uses current-session completed five-minute candles; needs 22 candles, so early morning or closed-market data may be unavailable. Option chain PCR is for nearest listed expiry. Breakout, EMA and RSI rule; 10% stop and 1R/2R/3R targets are hypothetical. No orders. No backtest. No guarantee of returns. No live integration test performed. Equity mode is long-only; futures not implemented. No historical fallback or independent sentiment score yet. API response schemas and instrument availability must be validated with a real token before trading use.

Version 1.1: automatic polling defaults to 5 seconds; selectable 5/10/15/30/60 seconds. Overlapping scans are skipped. API latency and rate limits may reduce actual refresh frequency. Five-minute completed candles remain the signal basis.
