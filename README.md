# BakeryIQ - AI-Powered Bakery Inventory Management System

[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/flask-3.0+-green.svg)](https://flask.palletsprojects.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)]()

> An intelligent inventory management system for bakery chains, leveraging AI to optimize stock levels, predict demand, and minimize waste.

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Data Format](#data-format)
- [API Documentation](#api-documentation)
- [Authentication](#authentication)
- [Screenshots](#screenshots)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)
- [Changelog](#changelog)

## Overview

BakeryIQ is a state-of-the-art inventory management platform specifically engineered for bakery operations. By integrating machine learning algorithms with real-time data analytics, it empowers bakery managers to make data-driven decisions that reduce operational costs, minimize product waste, and maximize profitability.

The system processes historical sales data, inventory levels, manufacturing batches, and supplier information to provide actionable insights through an intuitive web interface.

## Key Features

### 📊 Executive Dashboard
- **Real-time KPIs**: Total revenue, order volume, average order value, stockout risks, and inventory valuation
- **Revenue Analytics**: Trend analysis with 7-day rolling averages
- **Category Insights**: Sales distribution across product categories
- **Location Performance**: Revenue and quantity metrics by store location
- **Top Products**: Best-selling items by revenue
- **Stock Health Monitoring**: Visual gauge of inventory status

### 🤖 AI Demand Forecasting
- **Machine Learning Model**: Random Forest Regression trained on historical sales data
- **Feature Engineering**: Incorporates day-of-week, weekend indicators, seasonality, and lag features
- **Flexible Horizons**: Forecast up to 60 days ahead
- **Model Validation**: MAE and RMSE metrics with feature importance analysis
- **Per-Product Training**: Individual models for each product to capture unique demand patterns

### 📦 Smart Inventory Optimization
- **Reorder Point Calculation**: Dynamic ROP based on demand variability and lead times
- **Safety Stock**: Z-score method at 95% service level (Z × σ × √L)
- **Economic Order Quantity (EOQ)**: Minimizes total inventory costs
- **ABC Analysis**: Pareto principle-based product classification
- **Supplier Matrix**: Cost vs. flexibility analysis for procurement decisions

### 🗓️ Expiry Risk Simulation (FEFO)
- **First-Expired-First-Out**: Simulates batch consumption to predict wastage
- **Waste Forecasting**: Quantifies potential losses over specified time horizons
- **Batch Tracking**: Considers manufacturing dates and expiration dates
- **Interactive Visualizations**: Bar charts showing daily wastage breakdown

### 📑 Model Performance Validation
- **Cross-Validation**: K-fold validation on top-selling products
- **Performance Grading**: Color-coded assessment (Good/Review/Poor)
- **Comparative Analysis**: MAE vs RMSE across products
- **Model Reliability**: Ensures forecasting accuracy before deployment

### 💬 AI Assistant Chatbot
- **Natural Language Processing**: Powered by Anthropic Claude
- **Context-Aware Responses**: Accesses live inventory and sales data
- **Conversational History**: Maintains context across interactions
- **Expert Knowledge**: Specialized in bakery operations and inventory management

### 📤 Export & Reporting
- **PDF Reports**: Professional formatted reports with charts and tables
- **Excel Exports**: Raw data and analysis in spreadsheet format
- **Automated Generation**: Timestamped files for record-keeping
- **Comprehensive Coverage**: Includes all dashboard metrics and optimization results

### 🔐 Role-Based Access Control
- **User Roles**: Admin, Manager, and Viewer with granular permissions
- **Secure Authentication**: SHA-256 hashed passwords with session management
- **Permission Matrix**: Feature access based on organizational hierarchy

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web Frontend  │    │   Flask Backend │    │   Data Layer    │
│   (HTML/CSS/JS) │◄──►│   (Python)      │◄──►│   (CSV Files)   │
│                 │    │                 │    │                 │
│ - Dashboard UI  │    │ - API Endpoints │    │ - Sales Data    │
│ - Charts        │    │ - Auth System   │    │ - Inventory     │
│ - Forms         │    │ - ML Models     │    │ - Manufacturing │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   AI/ML Layer   │
                       │   (Scikit-learn)│
                       │                 │
                       │ - Forecasting   │
                       │ - Optimization  │
                       │ - Simulation    │
                       └─────────────────┘
```

The system follows a modular architecture with clear separation of concerns:
- **Frontend**: Responsive web interface served statically
- **Backend**: RESTful API handling business logic and data processing
- **Data Layer**: CSV-based storage with in-memory caching
- **AI Layer**: Machine learning models for predictive analytics

## Technology Stack

### Core Framework
- **Flask 3.0+**: Lightweight web framework for API development
- **Streamlit**: Alternative interactive UI (optional)

### Data Science & ML
- **Pandas**: Data manipulation and analysis
- **NumPy**: Numerical computing
- **Scikit-learn**: Machine learning algorithms
- **Statsmodels**: Statistical modeling
- **SciPy**: Scientific computing

### Visualization & Reporting
- **Plotly**: Interactive charts and graphs
- **ReportLab**: PDF generation
- **OpenPyXL**: Excel file handling

### AI & NLP
- **Anthropic Claude**: Conversational AI for chatbot functionality

### Utilities
- **Datetime**: Date and time handling
- **Hashlib/HMAC**: Secure authentication
- **JSON**: Data serialization
- **IO**: File stream handling

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Git (for cloning the repository)

### Step-by-Step Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/yourusername/inventory-management-system.git
   cd inventory-management-system
   ```

2. **Create Virtual Environment** (Recommended)
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Prepare Data Files**
   Place your CSV data files in the project root directory:
   - `bakery_sales_INR.csv`
   - `bakery_inventory_INR.csv`
   - `bakery_manufacturing_INR.csv`
   - `bakery_suppliers_INR.csv`

   Sample data files are included for testing purposes.

5. **Verify Installation**
   ```bash
   python -c "import flask, pandas, sklearn; print('All dependencies installed successfully')"
   ```

## Configuration

### Environment Variables
Create a `.env` file in the project root (optional):

```env
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
ANTHROPIC_API_KEY=your-api-key-here
```

### Application Settings
Modify `server.py` for custom configurations:
- Database connections (if extending beyond CSV)
- API rate limits
- Logging levels
- CORS settings

## Usage

### Starting the Application

#### Flask Web Application (Recommended)
```bash
python server.py
```
Access at: `http://localhost:5000`

#### Streamlit Application (Alternative)
```bash
pip install streamlit  # If not already installed
streamlit run app.py
```

### First-Time Setup
1. Open the application in your web browser
2. Log in using default credentials (see Authentication section)
3. Upload CSV files via the sidebar (or ensure they're in the project root)
4. Navigate through different sections to explore features

### Workflow
1. **Data Upload**: Upload or place CSV files
2. **Dashboard Review**: Monitor KPIs and trends
3. **Forecasting**: Generate demand predictions
4. **Optimization**: Review replenishment plans
5. **Risk Assessment**: Simulate expiry scenarios
6. **Export**: Generate reports for stakeholders

## Data Format

The system expects four CSV files with specific column structures:

### Sales Data (`bakery_sales_INR.csv`)
| Column | Type | Description |
|--------|------|-------------|
| Date of Sale | Date | Transaction date |
| Product Name | String | Product name |
| Product ID | String | Unique product identifier |
| Quantity Sold | Integer | Units sold |
| Unit Price (INR) | Float | Price per unit |
| Total Sale Value (INR) | Float | Total transaction value |
| Store Location | String | Store identifier |

### Inventory Data (`bakery_inventory_INR.csv`)
| Column | Type | Description |
|--------|------|-------------|
| Product Name | String | Product name |
| Product ID | String | Unique product identifier |
| Category | String | Product category |
| Current Stock Level | Integer | Current inventory |
| Reorder Level | Integer | Minimum stock threshold |
| Lead Time (Days) | Integer | Supplier lead time |
| Status | String | Stock status (Adequate/Reorder/Overstock) |

### Manufacturing Data (`bakery_manufacturing_INR.csv`)
| Column | Type | Description |
|--------|------|-------------|
| Product Name | String | Product name |
| Product ID | String | Unique product identifier |
| Manufacturing Date | Date | Production date |
| Expiration Date | Date | Expiry date |
| Quantity Produced | Integer | Batch size |
| Batch ID | String | Unique batch identifier |

### Suppliers Data (`bakery_suppliers_INR.csv`)
| Column | Type | Description |
|--------|------|-------------|
| Supplier Name | String | Supplier name |
| Product Supplied | String | Product name |
| Product ID | String | Unique product identifier |
| Procurement Cost (INR) | Float | Cost per unit |
| Minimum Order Quantity | Integer | MOQ requirement |
| Lead Time (Days) | Integer | Delivery time |

## API Documentation

The Flask backend provides RESTful APIs for programmatic access:

### Authentication Endpoints
- `POST /api/login` - User authentication
- `POST /api/logout` - Session termination
- `GET /api/me` - Current user info

### Data Endpoints
- `POST /api/data/upload` - Upload CSV files
- `GET /api/data/status` - Check data load status

### Feature Endpoints
- `GET /api/dashboard` - Executive dashboard data
- `GET /api/products` - Product list
- `POST /api/forecast` - Demand forecasting
- `GET /api/inventory` - Inventory optimization
- `POST /api/fefo` - Expiry simulation
- `POST /api/model_performance` - Model validation
- `POST /api/chat` - Chatbot interaction
- `POST /api/chat/clear` - Clear chat history

### Export Endpoints
- `GET /api/export/pdf` - Generate PDF report
- `GET /api/export/excel` - Generate Excel report

All endpoints require authentication and return JSON responses.

## Authentication

### Default User Accounts
| Role | Username | Password | Permissions |
|------|----------|----------|-------------|
| Admin | admin | admin123 | Full access |
| Manager | manager | manager123 | Dashboard, Forecasting, Inventory, Expiry, Chat, Export |
| Viewer | viewer | viewer123 | Dashboard, Chat |

### Security Features
- SHA-256 password hashing
- Session-based authentication
- Role-based access control
- Secure API key handling for external services

## Screenshots

### Executive Dashboard
![Dashboard Screenshot](screenshots/dashboard.png)
*Real-time KPIs and revenue trends visualization*

### AI Forecasting Interface
![Forecasting Screenshot](screenshots/forecasting.png)
*Demand prediction with feature importance analysis*

### Inventory Optimization
![Inventory Screenshot](screenshots/inventory.png)
*Replenishment plan with ABC analysis*

*(Screenshots will be added to the `screenshots/` directory)*

## Troubleshooting

### Common Issues

**Application won't start**
- Ensure Python 3.8+ is installed
- Check if all dependencies are installed: `pip install -r requirements.txt`
- Verify CSV files are in the correct location

**Data not loading**
- Check CSV file formats match expected schema
- Ensure column names are exact matches
- Verify date formats are consistent

**Forecasting errors**
- Ensure sufficient historical data (minimum 14 days)
- Check for missing values in sales data
- Verify product IDs are consistent across files

**Chatbot not responding**
- Provide valid Anthropic API key
- Check internet connection for API calls
- Ensure data is loaded before using chatbot

**Export failures**
- Verify write permissions in the directory
- Check available disk space
- Ensure required libraries are installed

### Performance Optimization
- For large datasets, consider database migration
- Use virtual environment to avoid dependency conflicts
- Monitor memory usage with large CSV files

### Getting Help
- Check the [Issues](https://github.com/yourusername/inventory-management-system/issues) page
- Review the code documentation in individual modules
- Contact maintainers for support

## Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes and add tests
4. Ensure all tests pass: `python -m pytest` (if tests are added)
5. Commit your changes: `git commit -am 'Add new feature'`
6. Push to the branch: `git push origin feature/your-feature`
7. Submit a pull request

### Development Guidelines
- Follow PEP 8 style guidelines
- Add docstrings to new functions
- Update README for new features
- Test changes thoroughly

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Changelog

### Version 1.0.0 (Current)
- Initial release with core features
- Flask backend with static frontend
- AI forecasting and optimization modules
- Role-based authentication
- PDF/Excel export functionality

### Future Releases
- Database integration
- Multi-tenant support
- Advanced analytics dashboard
- Mobile application
- API rate limiting and caching

---

**BakeryIQ** - Transforming bakery operations through intelligent inventory management.
