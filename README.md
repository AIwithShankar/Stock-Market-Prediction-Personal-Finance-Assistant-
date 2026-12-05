# 📈 AI Stock Market Prediction & Student Budget Investor

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0+-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Scikit-Learn](https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-47A248?style=for-the-badge&logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)

An intelligent, full-stack financial management and AI-powered stock market prediction platform designed specifically for students and novice investors. The platform combines machine-learning-driven stock return forecasting with personal budgeting, virtual portfolio tracking, and an interactive AI financial assistant.

---

## 🚀 Key Features

### 1. 🤖 AI-Driven Stock Market Prediction
- **Machine Learning Architecture**: Powered by a `RandomForestRegressor` trained on multi-symbol historical time-series data.
- **Technical Feature Engineering**:
  - **Moving Averages**: SMA-5, SMA-20, EMA-12, EMA-26
  - **Momentum Indicators**: Relative Strength Index (RSI, 14-day), MACD, Signal Line, MACD Histogram
  - **Volatility & Bands**: 20-day Rolling Volatility, Bollinger Upper & Lower Bands, Bollinger %B
- **Leakage-Free Validation**: Employs chronological 80/20 train/test splits per symbol to avoid look-ahead bias.
- **Confidence Scoring**: Dynamically calculates projection confidence based on ensemble estimator consensus.

### 2. 💰 Student Budget & Expense Manager
- **Income & Expense Tracking**: Log recurring and one-off income/expenses categorized by food, rent, study materials, transport, entertainment, etc.
- **Category Breakdown & Visuals**: Visual expenditure charts highlighting spending habits.
- **Budget Limits & Alerts**: Set monthly spending targets with alerts to keep student spending disciplined.

### 3. 📊 Virtual Portfolio & Watchlist
- **Paper Trading**: Simulate buying and selling shares with real-time profit & loss (P&L) tracking without risking capital.
- **Watchlist**: Track favorite stocks and monitor market movements.
- **Market Data Modes**: Supports demo mode with realistic generated OHLCV time-series, or live data via TwelveData API.

### 4. 💬 AI Financial Assistant
- Integrated conversational assistant trained to answer questions on student budgeting, compound interest, risk diversification, and investment fundamentals.

### 5. 🛠️ Administrative Control Center
- **User Management**: Monitor registered users, roles, and account statuses.
- **ML Lifecycle Management**: Trigger model retraining directly from the UI and review live evaluation metrics ($R^2$, MAE, RMSE).
- **System Controls**: Toggle platform maintenance mode, configure stock data provider keys, and inspect system health.

---

## 🏗️ Project Architecture

```plaintext
student-budget-investor/
├── backend/
│   ├── app.py                     # Flask application entry point & route registration
│   ├── config.py                  # Environment-driven configuration
│   ├── create_admin.py            # Utility script to bootstrap initial administrator
│   ├── requirements.txt           # Python backend dependencies
│   ├── ml/
│   │   ├── feature_engineering.py # Technical indicator calculations (RSI, MACD, etc.)
│   │   ├── train_model.py         # Model training script and evaluation
│   │   └── predict.py             # Inference engine using trained weights
│   ├── models/                    # Data models (Budget, Expense, Portfolio, Stock, etc.)
│   ├── routes/                    # Blueprint API endpoints
│   ├── services/                  # Business logic & external market provider integration
│   └── utils/                     # JWT authentication, MongoDB connection, responses
├── frontend/                      # Responsive HTML5/CSS3/JavaScript interface
│   ├── css/                       # Dark-mode styling, glassmorphism design system
│   ├── js/                        # API client, charting, auth handlers
│   ├── dashboard.html             # User overview dashboard
│   ├── predictions.html           # AI stock prediction interface
│   ├── portfolio.html             # Portfolio & paper trading
│   ├── budget.html                # Budgeting tools
│   ├── assistant.html             # AI assistant interface
│   └── admin-*.html               # Admin dashboards and control pages
├── data/
│   ├── generate_sample_data.py    # Generates realistic synthetic multi-stock datasets
│   └── sample_stock_data.csv      # Historical dataset for initial training & demo
├── run_server.bat                 # One-click Windows startup script
├── .env.example                   # Template environment variables
└── .gitignore                     # Git exclusion rules
```

---

## ⚙️ Getting Started

### Prerequisites
- **Python**: 3.10 or later
- **MongoDB**: Community Server running locally (`mongodb://localhost:27017`) or a free [MongoDB Atlas](https://www.mongodb.com/atlas) cluster.
- **Git**: Installed and configured.

### 1. Clone the Repository
```bash
git clone https://github.com/DhruvSolanki07/Ai-Stock-Market-Prediction.git
cd Ai-Stock-Market-Prediction
```

### 2. Set Up Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate on Windows:
.\venv\Scripts\activate

# Activate on macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your settings:
```bash
cp .env.example .env
```

```env
MONGO_URI=mongodb://localhost:27017/student_budget_investor
JWT_SECRET=your_super_secret_jwt_key_here
PORT=5000
FLASK_ENV=development

# Optional TwelveData Live Market Provider (leave blank for built-in demo mode)
STOCK_API_PROVIDER=
STOCK_API_KEY=
STOCK_API_BASE_URL=

# Admin Bootstrap Credentials
ADMIN_NAME=System Admin
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=YourSecurePassword123!
```

### 5. Initialize the Database & Admin Account
```bash
python backend/create_admin.py
```

### 6. Train the AI Model (Optional)
A model can be trained locally on the sample data:
```bash
python backend/ml/train_model.py
```
*(You can also trigger training directly from the Admin Dashboard after launch!)*

### 7. Run the Application
#### Windows Shortcut:
Double-click `run_server.bat` or run:
```cmd
run_server.bat
```

#### Manual Run:
```bash
python backend/app.py
```

Access the application in your browser:
👉 **`http://localhost:5000`**

---

## 📡 Core API Overview

| Method | Endpoint | Description | Access |
|---|---|---|---|
| `POST` | `/api/auth/register` | Register new student account | Public |
| `POST` | `/api/auth/login` | Authenticate and obtain JWT token | Public |
| `GET` | `/api/stocks` | Fetch available stocks and latest quotes | Authenticated |
| `GET` | `/api/predictions/:symbol` | Get AI price forecast and confidence score | Authenticated |
| `GET` | `/api/portfolio` | Retrieve user holdings and profit/loss | Authenticated |
| `POST` | `/api/portfolio/trade` | Execute paper buy/sell order | Authenticated |
| `GET` | `/api/budget` | Fetch monthly budget and category limits | Authenticated |
| `POST` | `/api/expenses` | Record a new expense | Authenticated |
| `POST` | `/api/assistant/chat` | Query the AI financial assistant | Authenticated |
| `POST` | `/api/admin/model/train` | Retrain machine learning prediction model | Admin Only |

---

## 🔒 Security Best Practices
- Passwords hashed using `werkzeug.security` (PBKDF2/scrypt).
- Stateless JWT authentication with expiration headers.
- Route guards on sensitive student data and administrator controls.
- Safe `.gitignore` configuration preventing accidental commits of secrets and environment variables.

---

## 👨‍💻 Author

- **Dhruv Solanki** - [@DhruvSolanki07](https://github.com/DhruvSolanki07)

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
