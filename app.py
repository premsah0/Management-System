import os
import psycopg2
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

@app.route('/')
def home():
    return send_from_directory(BASE_DIR, 'home.html')

@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory(BASE_DIR, filename)

# Enable CORS for all domains to allow file:// access if needed
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Database URL provided by user
DATABASE_URL = "postgresql://neondb_owner:npg_zdn4sOwl0oym@ep-still-poetry-ad5rai7s-pooler.c-2.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

def get_db_connection():
    conn = psycopg2.connect(DATABASE_URL)
    return conn

def create_table():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS reservations (
                id SERIAL PRIMARY KEY,
                check_in DATE NOT NULL,
                check_out DATE NOT NULL,
                hotel TEXT NOT NULL,
                room_type TEXT NOT NULL,
                rooms_count INT,
                adults_count INT,
                children_count INT,
                message TEXT,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT NOT NULL,
                address TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        cur.close()
        conn.close()
        print("Table 'reservations' created (or already exists).")
    except Exception as e:
        print(f"Error creating table: {e}")

@app.route('/submit-enquiry', methods=['POST'])
def submit_enquiry():
    data = request.json
    conn = None
    try:
        # Helper to convert "3+" to 3
        def to_int(val):
            if not val: return 0
            # Remove any non-digit characters
            clean = ''.join(filter(str.isdigit, str(val)))
            return int(clean) if clean else 0

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO reservations (
                check_in, check_out, hotel, room_type, rooms_count, 
                adults_count, children_count, message, full_name, 
                phone, email, address
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id;
        """, (
            data.get('checkIn'), data.get('checkOut'), data.get('hotel'), data.get('roomType'),
            to_int(data.get('rooms')), to_int(data.get('adults')), to_int(data.get('children')), data.get('message'),
            data.get('fullName'), data.get('phone'), data.get('email'), data.get('address')
        ))
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return jsonify({"message": "Reservation submitted successfully", "id": new_id}), 201
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Database error: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/reservations', methods=['GET'])
def get_reservations():
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, check_in, check_out, hotel, room_type, rooms_count, 
                   adults_count, children_count, message, full_name, phone, 
                   email, address, created_at 
            FROM reservations 
            ORDER BY created_at DESC
        """)
        rows = cur.fetchall()
        
        # Convert to list of dicts
        columns = [desc[0] for desc in cur.description]
        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))
            
        cur.close()
        return jsonify(results), 200
    except Exception as e:
        print(f"Fetch error: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    create_table()
    app.run(debug=True, port=5000)
