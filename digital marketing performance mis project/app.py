from flask import Flask, render_template, jsonify, request
import sqlite3

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect('marketing_mis.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('dashboard.html')

# --- PART 1: ADD DATA (Connects to the Form) ---
@app.route('/api/add_data', methods=['POST'])
def add_data():
    data = request.json
    conn = get_db_connection()
    c = conn.cursor()

    # Check if campaign exists; if not, create it
    c.execute("SELECT id FROM campaigns WHERE name = ?", (data['name'],))
    campaign = c.fetchone()
    
    if campaign:
        campaign_id = campaign['id']
    else:
        c.execute("INSERT INTO campaigns (name, platform, start_date) VALUES (?, ?, ?)", 
                  (data['name'], data['platform'], data['date']))
        campaign_id = c.lastrowid

    # Insert Financials
    c.execute("INSERT INTO ad_spend (campaign_id, date, amount) VALUES (?, ?, ?)", 
              (campaign_id, data['date'], float(data['spend'])))

    # Insert Results
    c.execute("INSERT INTO conversions (campaign_id, date, impressions, clicks, conversions, revenue) VALUES (?, ?, ?, ?, ?, ?)", 
              (campaign_id, data['date'], int(data['impressions']), int(data['clicks']), int(data['conversions']), float(data['revenue'])))

    conn.commit()
    conn.close()
    return jsonify({'status': 'success', 'message': 'Campaign Data Added!'})

# --- PART 2: FETCH DATA (Connects to the Dashboard) ---
@app.route('/api/data')
def get_data():
    conn = get_db_connection()
    
    # SQL to aggregate data by Campaign
    query = '''
        SELECT c.name, c.platform, 
               SUM(COALESCE(a.amount, 0)) as total_spend,
               SUM(COALESCE(co.impressions, 0)) as total_impressions,
               SUM(COALESCE(co.clicks, 0)) as total_clicks,
               SUM(COALESCE(co.conversions, 0)) as total_conversions,
               SUM(COALESCE(co.revenue, 0)) as total_revenue
        FROM campaigns c
        LEFT JOIN ad_spend a ON c.id = a.campaign_id
        LEFT JOIN conversions co ON c.id = co.campaign_id
        GROUP BY c.id
    '''
    rows = conn.execute(query).fetchall()
    conn.close()

    # Prepare data containers
    response = {
        'labels': [], 
        'clicks': [], 
        'conversions': [], 
        'roi': [], 
        'pie_labels': [], 
        'pie_data': [], 
        'kpis': {'spend': 0, 'revenue': 0, 'clicks': 0, 'impressions': 0, 'conversions': 0}
    }
    platform_revenue = {}

    for row in rows:
        spend = row['total_spend']
        rev = row['total_revenue']
        
        # Aggregate Totals
        response['kpis']['spend'] += spend
        response['kpis']['revenue'] += rev
        response['kpis']['clicks'] += row['total_clicks']
        response['kpis']['impressions'] += row['total_impressions']
        response['kpis']['conversions'] += row['total_conversions']
        
        # Chart Data
        response['labels'].append(row['name'])
        response['clicks'].append(row['total_clicks'])
        response['conversions'].append(row['total_conversions'])
        
        # ROI Calculation
        roi = ((rev - spend) / spend * 100) if spend > 0 else 0
        response['roi'].append(round(roi, 2))

        # Platform Revenue Calculation
        plat = row['platform']
        platform_revenue[plat] = platform_revenue.get(plat, 0) + rev

    response['pie_labels'] = list(platform_revenue.keys())
    response['pie_data'] = list(platform_revenue.values())
    
    # Calculate Global KPIs
    total_spend = response['kpis']['spend']
    total_conv = response['kpis']['conversions']
    
    response['kpis']['ctr'] = round((response['kpis']['clicks'] / response['kpis']['impressions'] * 100) if response['kpis']['impressions'] > 0 else 0, 2)
    response['kpis']['cpa'] = round((total_spend / total_conv) if total_conv > 0 else 0, 2)
    response['kpis']['global_roi'] = round(((response['kpis']['revenue'] - total_spend) / total_spend * 100) if total_spend > 0 else 0, 2)

    return jsonify(response)
# ---------- NEW FEATURE: TABLE DATA FETCH ----------
@app.route('/api/raw_data')
def get_raw_data():
    conn = get_db_connection()
    query = '''
        SELECT co.id, c.name, c.platform, co.date,
               a.amount AS spend,
               co.impressions, co.clicks, co.conversions, co.revenue
        FROM conversions co
        JOIN campaigns c ON co.campaign_id = c.id
        JOIN ad_spend a ON co.campaign_id = a.campaign_id AND co.date = a.date
    '''
    rows = conn.execute(query).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])


# ---------- NEW FEATURE: UPDATE TABLE DATA ----------
@app.route('/api/update_data', methods=['POST'])
def update_data():
    data = request.json
    conn = get_db_connection()
    c = conn.cursor()

    c.execute("""
        UPDATE ad_spend
        SET amount = ?
        WHERE campaign_id = (SELECT id FROM campaigns WHERE name = ?)
        AND date = ?
    """, (data['spend'], data['name'], data['date']))

    c.execute("""
        UPDATE conversions
        SET impressions = ?, clicks = ?, conversions = ?, revenue = ?
        WHERE id = ?
    """, (
        data['impressions'],
        data['clicks'],
        data['conversions'],
        data['revenue'],
        data['id']
    ))

    conn.commit()
    conn.close()
    return jsonify({'status': 'updated'})

if __name__ == '__main__':
    app.run(debug=True)