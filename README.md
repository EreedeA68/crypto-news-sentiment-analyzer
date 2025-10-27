# Crypto Alert Pro

An advanced cryptocurrency monitoring system with sentiment analysis, multi-currency support, database storage, email alerts, and web dashboard.

## 🚀 Enhanced Features

- **Multi-Currency Support**: Monitor Bitcoin, Ethereum, Solana, and more
- **Database Storage**: SQLite database for historical data tracking
- **Email Notifications**: SMTP email alerts for triggered conditions
- **Web Dashboard**: Flask-based web interface at `http://localhost:5000`
- **Comprehensive Logging**: Detailed logging for debugging and monitoring
- **Configuration Management**: JSON-based configuration for easy customization

## 📊 Alert Logic

Triggers alerts when:
- Sentiment score < configured threshold (default: 0.0)
- AND price change < configured threshold (default: -5.0%)

## Setup

1. Clone or download the project.
2. Install dependencies: `pip install -r requirements.txt`
3. (Optional) Get API keys for full functionality:
   - CoinGecko: Free, no key needed for basic usage
   - GNews: Sign up at https://gnews.io/ for enhanced news data (script works with sample data if no key)
4. (Optional) Set environment variables for API keys:
   - `GNEWS_API_KEY`: Your GNews API key (if using)

## Usage

Run the script: `python crypto_alert.py`

The results will be saved to `crypto_alerts.json` and printed to console.

### Web Dashboard
```bash
# Start the web dashboard
python web_dashboard.py
```

Access at: `http://localhost:5000`

**Important**: Do NOT open `templates/dashboard.html` directly in your browser. The Flask web server must be running to render the templates properly.

## Example Output

```
Crypto: bitcoin
Price: $45000
24h Change: -6.50%
Avg Sentiment: -0.15
ALERT: Negative sentiment and price drop >5%!
```