from flask import Flask, render_template, jsonify, request, session, redirect, url_for
import mysql.connector
import requests
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import math
import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.secret_key = 'earthquake_secret_key_2026'   # Change in production

# ─────────────────────────────────────────────
#  DATABASE CONFIGURATION
# ─────────────────────────────────────────────
db_config = {
    'host':     'localhost',
    'user':     'root',
    'password': os.environ.get('DB_PASSWORD'),
    'database': 'earthquake_db'
}

def get_db():
    try:
        return mysql.connector.connect(**db_config)
    except mysql.connector.Error as err:
        print(f"❌ Database Error: {err}")
        return None

# ─────────────────────────────────────────────
#  ACTIVITY LOGGER
# ─────────────────────────────────────────────
def log_activity(user_id, action):
    conn = get_db()
    if not conn:
        return
    try:
        ip = request.remote_addr
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO User_Activity_Log (user_id, action, ip_address) VALUES (%s, %s, %s)",
            (user_id, action, ip)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

# ─────────────────────────────────────────────
#  DATA SYNC — USGS Feed
# ─────────────────────────────────────────────
def sync_earthquake_data():
    print("🔄 Syncing data with USGS...")
    url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()

        conn = get_db()
        if not conn:
            return 0

        cursor = conn.cursor()
        new_records = 0

        for feature in data['features']:
            props = feature['properties']
            geo   = feature['geometry']

            eq_id = feature['id']
            place = props.get('place', 'Unknown')
            mag   = props.get('mag', 0)
            dt    = datetime.fromtimestamp(props['time'] / 1000)
            lon, lat, depth = geo['coordinates']

            sql = """INSERT IGNORE INTO earthquakes
                     (id, place, magnitude, depth, latitude, longitude, occurred_at)
                     VALUES (%s, %s, %s, %s, %s, %s, %s)"""
            cursor.execute(sql, (eq_id, place, mag, depth, lat, lon, dt))
            if cursor.rowcount > 0:
                new_records += 1

        conn.commit()
        cursor.close()
        conn.close()
        print(f"✅ Sync complete. {new_records} new earthquakes added.")
        return new_records

    except Exception as e:
        print(f"❌ Error syncing data: {e}")
        return 0

# ─────────────────────────────────────────────
#  ROUTES — PAGES
# ─────────────────────────────────────────────
@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    sync_earthquake_data()
    return render_template('dashboard.html', username=session.get('username'), role=session.get('role'))

@app.route('/login')
def login_page():
    if 'user_id' in session:
        return redirect(url_for('home'))
    return render_template('login.html')

# ─────────────────────────────────────────────
#  AUTH API
# ─────────────────────────────────────────────
@app.route('/api/register', methods=['POST'])
def register():
    data     = request.get_json()
    username = data.get('username', '').strip()
    email    = data.get('email', '').strip()
    password = data.get('password', '')

    if not username or not email or not password:
        return jsonify({'success': False, 'message': 'All fields are required.'}), 400
    if len(password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters.'}), 400

    pw_hash = generate_password_hash(password)
    conn = get_db()
    if not conn:
        return jsonify({'success': False, 'message': 'Database error.'}), 500

    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO Users (username, email, password_hash) VALUES (%s, %s, %s)",
            (username, email, pw_hash)
        )
        conn.commit()
        user_id = cursor.lastrowid
        log_activity(user_id, 'Registered account')
        return jsonify({'success': True, 'message': 'Registration successful! Please log in.'})
    except mysql.connector.IntegrityError:
        return jsonify({'success': False, 'message': 'Username or email already exists.'}), 409
    finally:
        cursor.close()
        conn.close()


@app.route('/api/login', methods=['POST'])
def login():
    data     = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')

    conn = get_db()
    if not conn:
        return jsonify({'success': False, 'message': 'Database error.'}), 500

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Users WHERE username = %s", (username,))
        user = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'success': False, 'message': 'Invalid username or password.'}), 401

    session['user_id']  = user['user_id']
    session['username'] = user['username']
    session['role']     = user['role']
    log_activity(user['user_id'], 'Logged in')
    return jsonify({'success': True, 'message': 'Login successful!'})


@app.route('/api/logout', methods=['POST'])
def logout():
    if 'user_id' in session:
        log_activity(session['user_id'], 'Logged out')
        session.clear()
    return jsonify({'success': True})

# ─────────────────────────────────────────────
#  SYNC ENDPOINT
# ─────────────────────────────────────────────
@app.route('/api/sync', methods=['POST'])
def api_sync():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    new_records = sync_earthquake_data()
    return jsonify({'success': True, 'new_records': new_records})

# ─────────────────────────────────────────────
#  EARTHQUAKE DATA API
# ─────────────────────────────────────────────
@app.route('/api/stats')
def api_stats():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM earthquakes ORDER BY occurred_at DESC LIMIT 100")
    quakes = cursor.fetchall()

    # Convert datetime objects for JSON serialisation
    for q in quakes:
        if isinstance(q.get('occurred_at'), datetime):
            q['occurred_at'] = q['occurred_at'].strftime('%Y-%m-%d %H:%M:%S')
        if isinstance(q.get('created_at'), datetime):
            q['created_at'] = q['created_at'].strftime('%Y-%m-%d %H:%M:%S')

    cursor.execute(
        "SELECT COUNT(*) as total, MAX(magnitude) as max_mag, AVG(magnitude) as avg_mag FROM earthquakes"
    )
    stats = cursor.fetchone()

    # Get user's saved earthquake IDs
    cursor.execute(
        "SELECT eq_id FROM Saved_Earthquakes WHERE user_id = %s",
        (session['user_id'],)
    )
    saved_ids = {row['eq_id'] for row in cursor.fetchall()}

    conn.close()
    return jsonify({'earthquakes': quakes, 'stats': stats, 'saved_ids': list(saved_ids)})

# ─────────────────────────────────────────────
#  SAVED EARTHQUAKES API
# ─────────────────────────────────────────────
@app.route('/api/save_earthquake', methods=['POST'])
def save_earthquake():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data  = request.get_json()
    eq_id = data.get('eq_id')
    if not eq_id:
        return jsonify({'success': False, 'message': 'No earthquake ID provided.'}), 400

    conn   = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT IGNORE INTO Saved_Earthquakes (user_id, eq_id) VALUES (%s, %s)",
            (session['user_id'], eq_id)
        )
        conn.commit()
        if cursor.rowcount > 0:
            log_activity(session['user_id'], f'Saved earthquake ID {eq_id}')
            return jsonify({'success': True, 'message': 'Earthquake bookmarked!'})
        else:
            return jsonify({'success': False, 'message': 'Already saved.'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/unsave_earthquake', methods=['POST'])
def unsave_earthquake():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data  = request.get_json()
    eq_id = data.get('eq_id')

    conn   = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM Saved_Earthquakes WHERE user_id = %s AND eq_id = %s",
            (session['user_id'], eq_id)
        )
        conn.commit()
        log_activity(session['user_id'], f'Removed saved earthquake ID {eq_id}')
        return jsonify({'success': True, 'message': 'Bookmark removed.'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/saved_earthquakes')
def get_saved_earthquakes():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT e.*, s.saved_at
        FROM earthquakes e
        JOIN Saved_Earthquakes s ON e.id = s.eq_id
        WHERE s.user_id = %s
        ORDER BY s.saved_at DESC
    """, (session['user_id'],))
    saved = cursor.fetchall()
    for row in saved:
        for col in ('occurred_at', 'created_at', 'saved_at'):
            if isinstance(row.get(col), datetime):
                row[col] = row[col].strftime('%Y-%m-%d %H:%M:%S')
    conn.close()
    return jsonify({'saved': saved})

# ─────────────────────────────────────────────
#  ALERT FILTERS API
# ─────────────────────────────────────────────
@app.route('/api/alert_filters', methods=['GET'])
def get_alert_filters():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM Alert_Filters WHERE user_id = %s ORDER BY created_at DESC",
        (session['user_id'],)
    )
    filters = cursor.fetchall()
    for f in filters:
        if isinstance(f.get('created_at'), datetime):
            f['created_at'] = f['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    conn.close()
    return jsonify({'filters': filters})


@app.route('/api/alert_filters', methods=['POST'])
def add_alert_filter():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    data     = request.get_json()
    min_mag  = float(data.get('min_magnitude', 4.0))
    keyword  = data.get('location_keyword', '').strip() or None

    conn   = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO Alert_Filters (user_id, min_magnitude, location_keyword) VALUES (%s, %s, %s)",
            (session['user_id'], min_mag, keyword)
        )
        conn.commit()
        log_activity(session['user_id'], f'Added alert filter: mag>{min_mag} keyword={keyword}')
        return jsonify({'success': True, 'message': 'Alert filter added!'})
    finally:
        cursor.close()
        conn.close()


@app.route('/api/alert_filters/<int:filter_id>', methods=['DELETE'])
def delete_alert_filter(filter_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn   = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM Alert_Filters WHERE filter_id = %s AND user_id = %s",
            (filter_id, session['user_id'])
        )
        conn.commit()
        return jsonify({'success': True})
    finally:
        cursor.close()
        conn.close()

# ─────────────────────────────────────────────
#  ACTIVITY LOG API
# ─────────────────────────────────────────────
@app.route('/api/activity_log')
def get_activity_log():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM User_Activity_Log WHERE user_id = %s ORDER BY created_at DESC LIMIT 50",
        (session['user_id'],)
    )
    logs = cursor.fetchall()
    for l in logs:
        if isinstance(l.get('created_at'), datetime):
            l['created_at'] = l['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    conn.close()
    return jsonify({'logs': logs})

# ─────────────────────────────────────────────
#  AUTO ALERTS API
# ─────────────────────────────────────────────
@app.route('/api/auto_alerts')
def get_auto_alerts():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Auto_Alerts ORDER BY triggered_at DESC LIMIT 20")
    alerts = cursor.fetchall()
    for a in alerts:
        if isinstance(a.get('triggered_at'), datetime):
            a['triggered_at'] = a['triggered_at'].strftime('%Y-%m-%d %H:%M:%S')
    conn.close()
    return jsonify({'alerts': alerts})

# ─────────────────────────────────────────────
#  FAULT LINE DISTANCE API (Haversine in Python)
# ─────────────────────────────────────────────
def haversine(lat1, lon1, lat2, lon2):
    """Returns distance in km between two lat/lon points."""
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi  = math.radians(lat2 - lat1)
    dlam  = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


@app.route('/api/nearest_fault/<path:eq_id>')
def nearest_fault(eq_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT latitude, longitude, place FROM earthquakes WHERE id = %s", (eq_id,))
    eq = cursor.fetchone()
    if not eq:
        conn.close()
        return jsonify({'error': 'Earthquake not found'}), 404

    cursor.execute("SELECT * FROM Fault_Lines")
    faults = cursor.fetchall()
    conn.close()

    nearest      = None
    nearest_dist = float('inf')
    for f in faults:
        dist = haversine(eq['latitude'], eq['longitude'], f['latitude'], f['longitude'])
        if dist < nearest_dist:
            nearest_dist = dist
            nearest      = f

    return jsonify({
        'earthquake': eq_id,
        'place':      eq['place'],
        'nearest_fault': nearest['name'] if nearest else None,
        'region':        nearest['region'] if nearest else None,
        'distance_km':   round(nearest_dist, 2)
    })

# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
if __name__ == '__main__':
    sync_earthquake_data()
    app.run(debug=True, port=5000)
