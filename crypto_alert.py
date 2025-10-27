import requests
from textblob import TextBlob
import json
import os
import sqlite3
import logging
from datetime import datetime
from flask import Flask, render_template, jsonify



with open('config.json', 'r') as f:
    config = json.load(f)


logging.basicConfig(
    level=getattr(logging, config['logging']['level']),
    filename=config['logging']['file'],
    format='%(asctime)s - %(levelname)s - %(message)s'
)

COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
GNEWS_BASE_URL = "https://gnews.io/api/v4"
GNEWS_API_KEY = config['apis']['gnews']['api_key'] or os.getenv('GNEWS_API_KEY', '5a49dfc9252507e018ae0a847241e1d7')

def init_database():
    if not config['database']['enabled']:
        return
    conn = sqlite3.connect(config['database']['path'])
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS crypto_data
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  crypto_id TEXT,
                  price_usd REAL,
                  price_change_24h REAL,
                  avg_sentiment REAL,
                  alert BOOLEAN,
                  timestamp TEXT)''')
    conn.commit()
    conn.close()



def save_to_database(crypto_id, price, change_24h, sentiment, alert):
   
    if not config['database']['enabled']:
        return
    conn = sqlite3.connect(config['database']['path'])
    c = conn.cursor()
    c.execute('''INSERT INTO crypto_data
                 (crypto_id, price_usd, price_change_24h, avg_sentiment, alert, timestamp)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (crypto_id, price, change_24h, sentiment, alert, str(datetime.now())))
    conn.commit()
    conn.close()



def get_historical_data(crypto_id=None, limit=100):
   
    if not config['database']['enabled']:
        return []
    conn = sqlite3.connect(config['database']['path'])
    c = conn.cursor()
    if crypto_id:
        c.execute('SELECT * FROM crypto_data WHERE crypto_id = ? ORDER BY timestamp DESC LIMIT ?',
                  (crypto_id, limit))
    else :
        c.execute('SELECT * FROM crypto_data ORDER BY timestamp DESC LIMIT ?', (limit,))
    data = c.fetchall()
    conn.close()
    return data

def fetch_crypto_price(crypto_id='bitcoin'):
    """Fetch current price and 24h change for a crypto from CoinGecko"""
   
    try:
        url = f'{COINGECKO_BASE_URL}/simple/price?ids={crypto_id}&vs_currencies=usd&include_24hr_change=true'
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            price = data[crypto_id]['usd']
            change_24h = data[crypto_id]['usd_24h_change']
            return price, change_24h
        else:
            logging.error(f"Error fetching price for {crypto_id}: {response.status_code}")
    except Exception as e:
        logging.error(f"Network error fetching price for {crypto_id}: {e}")
    
    # Fallback sample data for demo
    logging.info(f"Using sample price data for {crypto_id}")
    return 45000.0, -6.5  

def fetch_crypto_news(query='cryptocurrency', days=1):
    """Fetch recent news headlines from GNews"""
    
    try:
        url = f'{GNEWS_BASE_URL}/search?q={query}&lang=en&country=us&max=10&apikey={GNEWS_API_KEY}'
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            headlines = [article['title'] for article in data['articles'][:10]]  
            return headlines
        else:
            logging.error(f"Error fetching news for {query}: {response.status_code}")
    
    
    except Exception as e:
        logging.error(f"Network error fetching news for {query}: {e}")
    
    # Fallback sample headlines for demo
    logging.info("Using sample news headlines for demo")
    return [
        "Bitcoin drops 5% amid regulatory concerns",
        "Crypto market sentiment turns bearish",
        "Ethereum faces technical challenges",
        "New crypto regulations proposed",
        "Market analysts predict bitcoin recovery"
    ]

def analyze_sentiment(headlines):
    sentiments = []
    for headline in headlines:
        blob = TextBlob(headline)
        polarity = blob.sentiment.polarity
        sentiments.append(polarity)
    avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0
    return avg_sentiment

def send_email_alert(crypto_id, price, change_24h, sentiment, headlines):
    if not config['email']['enabled']:
        return

    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    
    msg = MIMEMultipart()
    msg['From'] = config['email']['sender_email']
    msg['To'] = ', '.join(config['email']['recipient_emails'])
    msg['Subject'] = f'🚨 CRYPTO ALERT: {crypto_id.upper()} Price Drop & Negative Sentiment'
    
    body = f"""
    CRYPTO ALERT TRIGGERED!

    Cryptocurrency: {crypto_id.upper()}
    Current Price: ${price:,.2f}
    24h Change: {change_24h:.2f}%
    Average Sentiment: {sentiment:.2f}

    Recent Headlines:
    """ + '\n'.join(f"- {headline}" for headline in headlines[:5])
    
    msg.attach(MIMEText(body, 'plain'))
    
    try:
        server = smtplib.SMTP(config['email']['smtp_server'], config['email']['smtp_port'])
        server.starttls()
        server.login(config['email']['sender_email'], config['email']['sender_password'])
        text = msg.as_string()
        server.sendmail(config['email']['sender_email'], config['email']['recipient_emails'], text)
        server.quit()
        logging.info(f"Email alert sent for {crypto_id}")
    except Exception as e:
        logging.error(f"Failed to send email alert: {e}")

def check_alert(price_change, sentiment):
    threshold_price = config['alert_thresholds']['price_drop_percent']
    threshold_sentiment = config['alert_thresholds']['sentiment_threshold']
    if sentiment < threshold_sentiment and price_change < threshold_price:
        return True
    return False

def main():

    """Main function to process all configured cryptocurrencies"""
    init_database()
    all_results = []
    alerts_triggered = []
    
    for crypto_id in config['cryptocurrencies']:
        logging.info(f"Processing {crypto_id}")

        price, change_24h = fetch_crypto_price(crypto_id)

        headlines = fetch_crypto_news(crypto_id)
        sentiment = analyze_sentiment(headlines)

        alert = check_alert(change_24h, sentiment)

        save_to_database(crypto_id, price, change_24h, sentiment, alert)

        results = {
            'crypto': crypto_id,
            'price_usd': price,
            'price_change_24h_percent': change_24h,
            'avg_sentiment': sentiment,
            'alert': alert,
            'headlines': headlines,
            'timestamp': str(datetime.now())
        }
        all_results.append(results)

        print(f"\n=== {crypto_id.upper()} ===")
        print(f"Price: ${price:,.2f}")
        print(f"24h Change: {change_24h:.2f}%")
        print(f"Avg Sentiment: {sentiment:.2f}")

        if alert:
            print("🚨 ALERT: Negative sentiment and price drop!")
            alerts_triggered.append((crypto_id, price, change_24h, sentiment, headlines))
        else:
            print("✅ No alert")
    
    # save all results to JSON
    with open('crypto_alerts.json', 'w') as f:
        json.dump(all_results, f, indent=4)
    
    # send email alerts if any were triggered
    for crypto_id, price, change_24h, sentiment, headlines in alerts_triggered:
        send_email_alert(crypto_id, price, change_24h, sentiment, headlines)
    
    print(f"\n✅ Processing complete. Results saved to crypto_alerts.json")
    if alerts_triggered:
        print(f"🚨 {len(alerts_triggered)} alert(s) triggered and emailed!")

# flask web dashboard 
def create_app():
    app = Flask(__name__, template_folder='templates')

    @app.route('/')
    def dashboard():
        try:
            data = get_historical_data(limit=50)
            logging.info(f"Dashboard: Retrieved {len(data)} records from database")
            return render_template('dashboard.html', data=data)
        except Exception as e:
            logging.error(f"Dashboard error: {e}")
            return render_template('dashboard.html', data=[])

    @app.route('/api/current')
    def api_current():
        try:
            main()
            with open('crypto_alerts.json', 'r') as f:
                return jsonify(json.load(f))
        except Exception as e:
            logging.error(f"API error: {e}")
            return jsonify({"error": "Failed to get current data"}), 500

    return app

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'web':
        app = create_app()
        app.run(debug=True, host='0.0.0.0', port=5000)
    else:
        main()