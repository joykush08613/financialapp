# Financial App API

A comprehensive Flask REST API for managing personal finances with features for data ownership, smart budgeting, forward planning, and goal achievement.

## Features

- **Data Ownership**: All financial data is securely stored and associated with individual users
- **Smart Budgeting**: Set and track budgets by category with real-time spending monitoring
- **Forward Planning**: Financial forecasting and recommendations based on historical data
- **Goal Achievement**: Track savings goals with progress monitoring and deadline reminders

## Prerequisites

- Python 3.8+
- MySQL/XAMPP running locally
- Financial database already created with the following tables:
  - `users`
  - `accounts`
  - `categories`
  - `transactions`
  - `savings_goals`

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Ensure XAMPP MySQL is running on `localhost:3306`

3. Verify your `financial_app` database exists with all required tables

## Configuration

The application connects to MySQL using these default credentials (for XAMPP):
- **Host**: localhost
- **User**: root
- **Password**: (empty)
- **Database**: financial_app
- **Port**: 3306

If your credentials differ, edit the `DB_CONFIG` in `app.py`.

## Running the API

```bash
python app.py
```

The API will start on `http://127.0.0.1:5000`

## API Endpoints

### User Management

- **POST** `/api/users/register` - Register a new user
- **POST** `/api/users/login` - Login user
- **GET** `/api/users/<user_id>` - Get user details

### Account Management

- **POST** `/api/accounts` - Create a new account
- **GET** `/api/accounts/<user_id>` - Get all user accounts

### Budget Management

- **POST** `/api/budgets` - Create a budget
- **GET** `/api/budgets/<user_id>` - Get all budgets for user
- **GET** `/api/budget-status/<user_id>` - Get budget status with spending analysis

### Transactions

- **POST** `/api/transactions` - Record a transaction
- **GET** `/api/transactions/<user_id>` - Get all transactions
- **GET** `/api/transactions/<user_id>/monthly` - Get monthly transactions (add `?month=YYYY-MM`)

### Savings Goals

- **POST** `/api/goals` - Create a savings goal
- **GET** `/api/goals/<user_id>` - Get all goals for user
- **PUT** `/api/goals/<goal_id>/progress` - Update goal progress

### Financial Planning

- **GET** `/api/planning/forecast/<user_id>` - Get financial forecast (add `?months=3`)
- **GET** `/api/planning/recommendations/<user_id>` - Get personalized recommendations

### Analytics

- **GET** `/api/analytics/<user_id>/summary` - Get comprehensive financial summary

### Health Check

- **GET** `/api/health` - Check API and database status

## Example Requests

### Register a User
```json
POST /api/users/register
{
  "name": "John Doe",
  "email": "john@example.com",
  "password": "secure_password"
}
```

### Create an Account
```json
POST /api/accounts
{
  "user_id": 1,
  "account_name": "Checking Account",
  "account_type": "checking",
  "balance": 5000.00
}
```

### Record a Transaction
```json
POST /api/transactions
{
  "user_id": 1,
  "category_id": 1,
  "amount": 100.00,
  "transaction_type": "expense",
  "description": "Grocery shopping"
}
```

### Create a Savings Goal
```json
POST /api/goals
{
  "user_id": 1,
  "goal_name": "Vacation Fund",
  "target_amount": 5000.00,
  "current_amount": 1000.00,
  "deadline": "2026-12-31"
}
```

### Get Financial Summary
```
GET /api/analytics/1/summary
```

## Testing the API

Use tools like:
- **Postman** - GUI for testing endpoints
- **cURL** - Command line testing
- **Insomnia** - REST client

Example with cURL:
```bash
curl -X POST http://127.0.0.1:5000/api/users/register \
  -H "Content-Type: application/json" \
  -d '{"name":"John","email":"john@test.com","password":"pass123"}'
```

## Database Schema

The API expects the following table structures:

**users**: id, name, email, password, created_at

**accounts**: id, user_id, account_name, account_type, balance, created_at

**categories**: id, user_id, category_id, name, budget_limit, month, created_at

**transactions**: id, user_id, category_id, amount, transaction_type, description, transaction_date, created_at

**savings_goals**: id, user_id, goal_name, target_amount, current_amount, deadline, status, created_at

## Error Handling

All endpoints return standard JSON error responses:

```json
{
  "error": "Error description"
}
```

HTTP Status Codes:
- `200` - Success
- `201` - Created
- `400` - Bad request
- `401` - Unauthorized
- `404` - Not found
- `500` - Server error

## Notes

- Passwords are hashed using SHA-256
- All monetary values are stored as DECIMAL(15,2)
- The API uses CORS for cross-origin requests
- Debug mode is enabled for development

## Security Considerations

For production:
1. Use environment variables for sensitive credentials
2. Implement JWT authentication
3. Use HTTPS instead of HTTP
4. Disable debug mode
5. Use stronger password hashing (bcrypt)
6. Add rate limiting
7. Implement input validation and sanitization
