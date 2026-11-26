# Quotex AI Signal Assistant — Trial

This is an educational market-analysis dashboard, not an official Quotex integration.
It does not log in to Quotex or place trades.

## Run locally
1. Install Python 3.10+ on a computer (or use a compatible Android Python environment).
2. `pip install -r requirements.txt`
3. Set environment variable `TWELVE_DATA_API_KEY` to your own Twelve Data key.
4. Optional: set `SYMBOL` (default `EUR/USD`).
5. Run: `uvicorn main:app --host 0.0.0.0 --port 8000`
6. Open `http://127.0.0.1:8000`.

## Deploy on Render
1. Upload this folder to a GitHub repository.
2. Create a Render Web Service from that repository; `render.yaml` contains starter settings.
3. In Render Environment, add `TWELVE_DATA_API_KEY` (never commit your key to GitHub).
4. Deploy and open the provided HTTPS URL on Android Chrome.

## Important limitations
- Twelve Data Basic has API quotas and limited WebSocket trial access; this app polls REST once per minute.
- The feed is third-party EUR/USD data, not Quotex's exact quote stream and not OTC data.
- Render Free services can sleep when idle and have limited resources.
- Confidence score is a simple indicator-agreement score, not a calibrated probability or win rate.
- Do not use for real-money decisions. Test on historical/demo data first.
