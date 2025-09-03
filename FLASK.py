from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import mysql.connector


class Database:
    """Handles database connection and queries."""

    def __init__(self, host="127.0.0.1", user="root", password="mypassword", database="sales"):
        self.host = host
        self.user = user
        self.password = password
        self.database = database

    def connect(self):
        return mysql.connector.connect(
            host=self.host,
            user=self.user,
            password=self.password,
            database=self.database
        )

    # <-- REPLACE your old fetch_movies with this one
    def fetch_movies(self, query=""):
        db = self.connect()
        cursor = db.cursor(dictionary=True)

        if query:
            sql = """
            SELECT 
                p.product_name,
                p.price,
                b.branch_name
            FROM branch_products bp
            JOIN products p ON p.product_id = bp.product_id
            JOIN branches b ON b.branch_id = bp.branch_id
            WHERE LOWER(p.product_name) LIKE CONCAT('%', %s, '%')
               OR LOWER(b.branch_name) LIKE CONCAT('%', %s, '%')
               OR CAST(p.price AS CHAR) LIKE CONCAT('%', %s, '%')
            """
            cursor.execute(sql, (query.lower(), query.lower(), query))
        else:
            sql = """
            SELECT 
                p.product_name,
                p.price,
                b.branch_name
            FROM branch_products bp
            JOIN products p ON p.product_id = bp.product_id
            JOIN branches b ON b.branch_id = bp.branch_id
            """
            cursor.execute(sql)

        results = cursor.fetchall()
        cursor.close()
        db.close()
        return results


class MovieApp:
    """Flask app with OOP structure."""

    def __init__(self):
        self.app = Flask(__name__)
        CORS(self.app)
        self.db = Database()
        self.setup_routes()

    def setup_routes(self):
        @self.app.route('/')
        def home():
            return render_template('Hm.html')

        @self.app.route('/movies', methods=['GET', 'POST'])
        def movies():
            query = ""
            if request.method == 'POST':
                data = request.get_json(silent=True) or {}
                print("POST data:", request.get_json())
                query = data.get('query', '').strip()
            else:
                query = request.args.get('query', '').strip()

            results = self.db.fetch_movies(query)
            return jsonify(results)

        # 🔥 New autocomplete endpoint
        @self.app.route('/suggest', methods=['GET'])
        def suggest():
            q = request.args.get('q', '').strip().lower()
            prefix = request.args.get('prefix', 'true').lower() == 'true'
            if not q:
                return jsonify([])

            db = self.db.connect()
            cursor = db.cursor()
            cursor.execute("""
                SELECT DISTINCT p.product_name
                FROM products p
                WHERE LOWER(p.product_name) LIKE %s
                ORDER BY p.product_name ASC
                LIMIT 5
            """, (q + '%',))   # <-- Prefix match
            suggestions = [row[0] for row in cursor.fetchall()]
            cursor.close()
            db.close()
            return jsonify(suggestions)

    def run(self, debug=True, port=5000):
        self.app.run(debug=debug, port=port)


if __name__ == "__main__":
    movie_app = MovieApp()
    movie_app.run()