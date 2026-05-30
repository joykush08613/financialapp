from flask import *
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import hashlib

app = Flask(__name__)
CORS(app)

# Database configuration (adjust if needed)
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'financial_app',
    'port': 3306
}

def get_db_connection():
    """Create and return a database connection"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def execute_query(query, params=None, fetch=False):
    """Execute a query and optionally fetch results"""
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        cursor = conn.cursor(dictionary=True)
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        if fetch:
            result = cursor.fetchall()
        else:
            conn.commit()
            result = cursor.rowcount
        
        cursor.close()
        conn.close()
        return result
    except Error as e:
        print(f"Query execution error: {e}")
        return None

# USER MANAGEMENT 

@app.route('/api/users/register', methods=['POST'])
def register_user():
    # Writes are disabled. This API is read-only for Insomnia.
    return jsonify({'error': 'Write operations are disabled. API is read-only.'}), 403

@app.route('/api/users/login', methods=['POST'])
def login_user():
    # Login still allowed (read-style authentication). Accepts email & passwrd in JSON.
    data = request.get_json()
    if not data or not data.get('email') or not data.get('passwrd'):
        return jsonify({'error': 'Missing credentials'}), 400

    email = data['email']
    password = hashlib.sha256(data['passwrd'].encode()).hexdigest()

    query = "SELECT id, name, email, phone FROM users WHERE email = %s AND passwrd = %s"
    result = execute_query(query, (email, password), fetch=True)

    if result:
        user = result[0]
        return jsonify({
            'message': 'Login successful',
            'user_id': user['id'],
            'name': user['name'],
            'email': user['email']
        }), 200
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """Get user details"""
    query = "SELECT id, name, email, phone FROM users WHERE id = %s"
    result = execute_query(query, (user_id,), fetch=True)
    
    if result:
        return jsonify(result[0]), 200
    return jsonify({'error': 'User not found'}), 404

#  ACCOUNT MANAGEMENT
@app.route('/api/accounts', methods=['POST'])
def create_account():
    # Writes are disabled. Use GET endpoints from Insomnia for read-only access.
    return jsonify({'error': 'Write operations are disabled. API is read-only.'}), 403

@app.route('/api/accounts/<int:user_id>', methods=['GET'])
def get_user_accounts(user_id):
    """Get all accounts for a user (Data Ownership)"""
    query = "SELECT id, name, type, balance FROM accounts WHERE user_id = %s"
    result = execute_query(query, (user_id,), fetch=True)
    
    if result is not None:
        return jsonify(result), 200
    return jsonify({'error': 'No accounts found'}), 404

#BUDGET MANAGEMENT (Smart Budgeting) 

@app.route('/api/budgets', methods=['POST'])
def create_budget():
    # Writes are disabled. Categories/budgets are read-only in this API.
    return jsonify({'error': 'Write operations are disabled. API is read-only.'}), 403

@app.route('/api/budgets/<int:user_id>', methods=['GET'])
def get_user_budgets(user_id):
    """Get all budgets for a user"""
    # categories are global; compute spent for this user's accounts
    query = "SELECT id, name, budget_limit FROM categories"
    result = execute_query(query, fetch=True)

    if result is not None:
        for budget in result:
            trans_query = """SELECT COALESCE(SUM(t.amount), 0) as total 
                            FROM transactions t
                            JOIN accounts a ON t.accounts_limit = a.id
                            WHERE t.categories_limit = %s AND a.user_id = %s"""
            trans_result = execute_query(trans_query, (budget['id'], user_id), fetch=True)
            budget['spent'] = trans_result[0]['total'] if trans_result else 0
            budget['remaining'] = (budget['budget_limit'] or 0) - budget['spent']

        return jsonify(result), 200
    return jsonify({'error': 'No budgets found'}), 404

@app.route('/api/budget-status/<int:user_id>', methods=['GET'])
def get_budget_status(user_id):
    # Summary of budgets and spending for the user
    query = """SELECT c.id, c.name, c.budget_limit,
                      COALESCE(SUM(t.amount), 0) as spent
               FROM categories c
               LEFT JOIN transactions t ON c.id = t.categories_limit
               LEFT JOIN accounts a ON t.accounts_limit = a.id
               WHERE a.user_id = %s
               GROUP BY c.id"""
    result = execute_query(query, (user_id,), fetch=True)
    
    if result is not None:
        for item in result:
            item['remaining'] = item['budget_limit'] - item['spent']
            item['percentage_used'] = round((item['spent'] / item['budget_limit'] * 100) if item['budget_limit'] > 0 else 0, 2)
        
        return jsonify({
            'budgets': result,
            'total_budget': sum(b['budget_limit'] for b in result),
            'total_spent': sum(b['spent'] for b in result)
        }), 200
    return jsonify({'error': 'No budget data found'}), 404

#TRANSACTIONS

@app.route('/api/transactions', methods=['POST'])
def create_transaction():
    # Writes are disabled. Transaction inserts are turned off for read-only mode.
    return jsonify({'error': 'Write operations are disabled. API is read-only.'}), 403

@app.route('/api/transactions/<int:user_id>', methods=['GET'])
def get_user_transactions(user_id):
    """Get all transactions for a user"""
    query = """SELECT t.id, t.accounts_limit, t.categories_limit, t.date, t.description, t.amount, t.is_ai_categorized,
                      c.name as category_name, a.name as account_name
               FROM transactions t
               JOIN accounts a ON t.accounts_limit = a.id
               LEFT JOIN categories c ON t.categories_limit = c.id
               WHERE a.user_id = %s
               ORDER BY t.date DESC"""
    result = execute_query(query, (user_id,), fetch=True)
    
    if result is not None:
        return jsonify(result), 200
    return jsonify({'error': 'No transactions found'}), 404

@app.route('/api/transactions/<int:user_id>/monthly', methods=['GET'])
def get_monthly_transactions(user_id):
    """Get transactions grouped by month for forward planning"""
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    query = """SELECT DATE_FORMAT(date, '%%Y-%%m-%%d') as date,
                      t.categories_limit as category_id, SUM(t.amount) as total
               FROM transactions t
               JOIN accounts a ON t.accounts_limit = a.id
               WHERE a.user_id = %s AND DATE_FORMAT(t.date, '%%Y-%%m') = %s
               GROUP BY DATE_FORMAT(t.date, '%%Y-%%m-%%d'), t.categories_limit
               ORDER BY t.date"""
    result = execute_query(query, (user_id, month), fetch=True)
    
    if result is not None:
        return jsonify({'month': month, 'transactions': result}), 200
    return jsonify({'error': 'No transactions found'}), 404

#SAVINGS GOALS (Goal Achievement)

@app.route('/api/goals', methods=['POST'])
def create_goal():
    # Writes are disabled. Goal creation is disabled in read-only mode.
    return jsonify({'error': 'Write operations are disabled. API is read-only.'}), 403

@app.route('/api/goals/<int:user_id>', methods=['GET'])
def get_user_goals(user_id):
    """Get all savings goals for a user"""
    # adapt whether savings_goals has user_id or not
    # If table has `user_id`, filter by it; otherwise return all goals
    q_check = "SELECT COUNT(*) as cnt FROM information_schema.columns WHERE table_schema = %s AND table_name = %s AND column_name = 'user_id'"
    has_usercol = execute_query(q_check, (DB_CONFIG['database'], 'savings_goals'), fetch=True)
    if has_usercol and has_usercol[0]['cnt'] > 0:
        query = """SELECT id, name as goal_name, target_amount, current_amount, target_date as deadline,
                          ROUND((current_amount / target_amount * 100), 2) as progress_percentage,
                          DATEDIFF(target_date, CURDATE()) as days_remaining
                   FROM savings_goals
                   WHERE user_id = %s
                   ORDER BY target_date"""
        result = execute_query(query, (user_id,), fetch=True)
    else:
        query = """SELECT id, name as goal_name, target_amount, current_amount, target_date as deadline,
                          ROUND((current_amount / target_amount * 100), 2) as progress_percentage,
                          DATEDIFF(target_date, CURDATE()) as days_remaining
                   FROM savings_goals
                   ORDER BY target_date"""
        result = execute_query(query, fetch=True)
    
    if result is not None:
        return jsonify(result), 200
    return jsonify({'error': 'No goals found'}), 404

@app.route('/api/goals/<int:goal_id>/progress', methods=['PUT'])
def update_goal_progress(goal_id):
    # Writes are disabled. Goal updates are disabled in read-only mode.
    return jsonify({'error': 'Write operations are disabled. API is read-only.'}), 403

#FORWARD PLANNING
@app.route('/api/planning/forecast/<int:user_id>', methods=['GET'])
def get_financial_forecast(user_id):
    """Get financial forecast for forward planning"""
    months = request.args.get('months', 3, type=int)
    
    # since transactions don't contain a transaction_type, aggregate monthly totals
    query = """SELECT DATE_FORMAT(t.date, '%%Y-%%m') as month, SUM(t.amount) as total
               FROM transactions t
               JOIN accounts a ON t.accounts_limit = a.id
               WHERE a.user_id = %s
               GROUP BY DATE_FORMAT(t.date, '%%Y-%%m')
               ORDER BY month DESC
               LIMIT %s"""
    result = execute_query(query, (user_id, months), fetch=True)

    if result is not None:
        # Calculate averages for forecasting
        total_sum = sum(t['total'] for t in result)
        avg_monthly = total_sum / months if months > 0 else 0
        projected_balance = avg_monthly
        
        return jsonify({
            'historical_data': result,
            'forecast': {
                'avg_monthly_total': round(avg_monthly, 2),
                'projected_monthly_balance': round(projected_balance, 2)
            }
        }), 200
    return jsonify({'error': 'No transaction history found'}), 404

@app.route('/api/planning/recommendations/<int:user_id>', methods=['GET'])
def get_financial_recommendations(user_id):
    """Get smart recommendations for forward planning"""
    
    # Get recent spending patterns
    # derive income/expense by sign of amount over last 3 months for this user's accounts
    query = """SELECT 
                  SUM(CASE WHEN t.amount > 0 THEN t.amount ELSE 0 END) as income,
                  SUM(CASE WHEN t.amount < 0 THEN -t.amount ELSE 0 END) as expense
               FROM transactions t
               JOIN accounts a ON t.accounts_limit = a.id
               WHERE a.user_id = %s AND t.date >= DATE_SUB(NOW(), INTERVAL 3 MONTH)"""
    result = execute_query(query, (user_id,), fetch=True)

    recommendations = []
    if not result:
        return jsonify({'recommendations': recommendations}), 200

    income_total = result[0].get('income', 0) or 0
    expense_total = result[0].get('expense', 0) or 0

    if expense_total > 5000:
        recommendations.append({
            'type': 'budget_warning',
            'message': f"Your spending is high (${expense_total:.2f}). Consider setting stricter budgets."
        })

    savings_rate = ((income_total - expense_total) / income_total * 100) if income_total > 0 else 0
    if savings_rate < 20:
        recommendations.append({
            'type': 'savings_tip',
            'message': f"Your savings rate is {savings_rate:.1f}%. Try to increase it to 20% or more."
        })
    else:
        recommendations.append({
            'type': 'positive',
            'message': f"Good job! Your savings rate is {savings_rate:.1f}%."
        })
    
    return jsonify({'recommendations': recommendations}), 200

#ANALYTICS
@app.route('/api/analytics/<int:user_id>/summary', methods=['GET'])
def get_financial_summary(user_id):
    """Get comprehensive financial summary"""
    
    # Get account totals
    accounts_query = "SELECT SUM(balance) as total_balance FROM accounts WHERE user_id = %s"
    accounts = execute_query(accounts_query, (user_id,), fetch=True)
    total_balance = accounts[0]['total_balance'] if accounts and accounts[0]['total_balance'] else 0

    # Get this month's transactions aggregated by sign
    current_month = datetime.now().strftime('%Y-%m')
    trans_query = """SELECT 
                        SUM(CASE WHEN t.amount > 0 THEN t.amount ELSE 0 END) as income,
                        SUM(CASE WHEN t.amount < 0 THEN -t.amount ELSE 0 END) as expense
                   FROM transactions t
                   JOIN accounts a ON t.accounts_limit = a.id
                   WHERE a.user_id = %s AND DATE_FORMAT(t.date, '%%Y-%%m') = %s"""
    transactions = execute_query(trans_query, (user_id, current_month), fetch=True)

    income_this_month = transactions[0]['income'] if transactions and transactions[0]['income'] else 0
    expense_this_month = transactions[0]['expense'] if transactions and transactions[0]['expense'] else 0
    
    # Get goals progress
    # goals may or may not have a user_id column; reuse check
    q_check = "SELECT COUNT(*) as cnt FROM information_schema.columns WHERE table_schema = %s AND table_name = %s AND column_name = 'user_id'"
    has_usercol = execute_query(q_check, (DB_CONFIG['database'], 'savings_goals'), fetch=True)
    if has_usercol and has_usercol[0]['cnt'] > 0:
        goals_query = """SELECT COUNT(*) as total, SUM(CASE WHEN current_amount >= target_amount THEN 1 ELSE 0 END) as completed FROM savings_goals WHERE user_id = %s"""
        goals = execute_query(goals_query, (user_id,), fetch=True)
    else:
        goals_query = """SELECT COUNT(*) as total, SUM(CASE WHEN current_amount >= target_amount THEN 1 ELSE 0 END) as completed FROM savings_goals"""
        goals = execute_query(goals_query, fetch=True)
    
    return jsonify({
        'total_balance': round(total_balance, 2),
        'income_this_month': round(income_this_month, 2),
        'expense_this_month': round(expense_this_month, 2),
        'balance_this_month': round(income_this_month - expense_this_month, 2),
        'goals': {
            'total': goals[0]['total'] if goals else 0,
            'completed': goals[0]['completed'] if goals else 0
        }
    }), 200

#DATABASE CONNECTION CHECK 

@app.route('/api/db-connection', methods=['GET'])
def db_connection_check():
    # Verify the app can connect to the MySQL database
    conn = get_db_connection()
    if conn:
        conn.close()
        return jsonify({'status': 'connected'}), 200
    return jsonify({'status': 'disconnected'}), 500

#ERROR HANDLERS

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
