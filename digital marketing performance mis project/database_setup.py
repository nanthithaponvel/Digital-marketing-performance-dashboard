import sqlite3

def init_db():
    conn = sqlite3.connect('marketing_mis.db')
    c = conn.cursor()

    # Table 1: Campaigns (Stores Campaign Names & Platforms)
    c.execute('''CREATE TABLE IF NOT EXISTS campaigns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    platform TEXT,
                    start_date TEXT
                )''')

    # Table 2: Ad Spend (Money Out)
    c.execute('''CREATE TABLE IF NOT EXISTS ad_spend (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id INTEGER,
                    date TEXT,
                    amount REAL,
                    FOREIGN KEY(campaign_id) REFERENCES campaigns(id)
                )''')

    # Table 3: Conversions (Money In + Stats)
    c.execute('''CREATE TABLE IF NOT EXISTS conversions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id INTEGER,
                    date TEXT,
                    impressions INTEGER,
                    clicks INTEGER,
                    conversions INTEGER,
                    revenue REAL,
                    FOREIGN KEY(campaign_id) REFERENCES campaigns(id)
                )''')

    # Insert One Dummy Campaign to start with
    c.execute("INSERT INTO campaigns (name, platform, start_date) VALUES ('Launch Demo', 'Google', '2025-01-01')")
    c.execute("INSERT INTO ad_spend (campaign_id, date, amount) VALUES (1, '2025-01-01', 500)")
    c.execute("INSERT INTO conversions (campaign_id, date, impressions, clicks, conversions, revenue) VALUES (1, '2025-01-01', 1000, 50, 5, 800)")

    conn.commit()
    conn.close()
    print("Database 'marketing_mis.db' created successfully!")

if __name__ == '__main__':
    init_db()