import http.server
import socketserver
import json
import re
from datetime import datetime

# --- Database Handling ---
DB_FILE = 'backend/db.json'

def load_db():
    """Loads the database from the JSON file."""
    try:
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"WARNING: {DB_FILE} not found. Starting with an empty database.")
        return {"users": [], "transactions": []}

def save_db(db_data):
    """Saves the database to the JSON file."""
    with open(DB_FILE, 'w') as f:
        json.dump(db_data, f, indent=4)

db = load_db()

# --- HTTP Request Handler ---
class MyHttpRequestHandler(http.server.SimpleHTTPRequestHandler):
    def send_json_response(self, status_code, data):
        """Sends a JSON response."""
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_OPTIONS(self):
        """Handle pre-flight CORS requests."""
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        """Handles GET requests for API endpoints."""
        if self.path.startswith('/api/'):
            trans_match = re.match(r'/api/users/(\d+)/transactions$', self.path)
            if trans_match:
                user_id = int(trans_match.group(1))
                if any(u['id'] == user_id for u in db['users']):
                    transactions = [t for t in db['transactions'] if t['userId'] == user_id]
                    self.send_json_response(200, transactions)
                else:
                    self.send_json_response(404, {'error': 'User not found'})
                return

            user_match = re.match(r'/api/users/(\d+)$', self.path)
            if user_match:
                user_id = int(user_match.group(1))
                user = next((u for u in db['users'] if u['id'] == user_id), None)
                if user:
                    self.send_json_response(200, user)
                else:
                    self.send_json_response(404, {'error': 'User not found'})
                return

            if self.path == '/api/test':
                self.send_json_response(200, {'message': 'Hello from the Python backend!'})
                return

        self.send_json_response(404, {'error': 'API endpoint not found'})

    def do_POST(self):
        """Handles POST requests for creating new transactions."""
        if self.path == '/api/transactions':
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                new_trans = json.loads(post_data)

                if not all(k in new_trans for k in ['userId', 'description', 'amount']):
                    self.send_json_response(400, {'error': 'Missing required fields'})
                    return

                user = next((u for u in db['users'] if u['id'] == new_trans['userId']), None)
                if not user:
                    self.send_json_response(404, {'error': 'User not found'})
                    return

                # Update balance and add transaction
                user['balance'] += float(new_trans['amount'])
                new_id = max(t['id'] for t in db['transactions']) + 1 if db['transactions'] else 1

                transaction_to_add = {
                    "id": new_id,
                    "userId": new_trans['userId'],
                    "description": new_trans['description'],
                    "amount": float(new_trans['amount']),
                    "date": datetime.now().strftime('%Y-%m-%d')
                }
                db['transactions'].append(transaction_to_add)

                save_db(db)
                self.send_json_response(201, transaction_to_add)

            except json.JSONDecodeError:
                self.send_json_response(400, {'error': 'Invalid JSON'})
            except Exception as e:
                print(f"Error processing POST request: {e}")
                self.send_json_response(500, {'error': 'Internal server error'})
        else:
            self.send_json_response(404, {'error': 'Endpoint not found'})

# --- Server Setup ---
PORT = 8000
Handler = MyHttpRequestHandler
socketserver.TCPServer.allow_reuse_address = True

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    print("serving at port", PORT)
    httpd.serve_forever()
