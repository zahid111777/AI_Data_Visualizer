# AI Data Visualizer

An intelligent, AI-powered data visualization platform that combines modern web technologies with advanced analytics. Upload your datasets, generate interactive dashboards, and chat with your data using multiple LLM providers.

## 🌟 Features

- **Data Upload & Processing**: Upload CSV files with automatic validation and data quality checks
- **Interactive Dashboards**: Create customizable dashboards with drag-and-drop chart widgets
- **AI-Powered Analytics**: Generate insights and recommendations using multiple LLM providers
- **Smart Chart Recommendations**: AI suggests optimal chart types for your data
- **Natural Language Queries**: Chat with your data using natural language
- **Multiple LLM Support**: Seamless integration with OpenAI, Groq, Gemini, and OpenRouter
- **Data Export**: Export processed data in multiple formats
- **User Management**: Role-based access control (Admin, User)
- **Real-time Collaboration**: Share datasets and dashboards
- **Data Quality Monitoring**: Automatic alerts for data quality issues

## 🛠️ Tech Stack

### Backend
- **Framework**: FastAPI
- **Database**: SQLAlchemy ORM with SQL database
- **Auth**: JWT with Python-Jose
- **Data Processing**: Pandas, NumPy
- **Export**: ReportLab, Openpyxl
- **Visualization**: Matplotlib
- **API Server**: Uvicorn

### Frontend
- **Framework**: Next.js 16 with React 19
- **Styling**: Tailwind CSS
- **Charts**: Recharts
- **State Management**: Zustand
- **UI Components**: Lucide React icons
- **File Upload**: React Dropzone
- **Dashboard Layout**: React Grid Layout
- **HTTP Client**: Axios

## 📁 Project Structure

```
AI_Data_Visualizer/
├── backend/                    # FastAPI application
│   ├── main.py                # App entry point
│   ├── database.py            # Database configuration
│   ├── requirements.txt        # Python dependencies
│   ├── models/                # SQLAlchemy models
│   │   ├── user.py
│   │   ├── dataset.py
│   │   ├── dashboard.py
│   │   ├── chart_config.py
│   │   ├── chat_message.py
│   │   └── ...
│   ├── routers/               # API endpoints
│   │   ├── auth.py
│   │   ├── datasets.py
│   │   ├── dashboards.py
│   │   ├── charts.py
│   │   ├── analysis.py
│   │   ├── chat.py
│   │   ├── export.py
│   │   ├── settings.py
│   │   └── admin.py
│   ├── schemas/               # Pydantic models
│   ├── services/              # Business logic
│   │   ├── auth_service.py
│   │   ├── llm_service.py
│   │   ├── chart_recommendation_service.py
│   │   ├── data_processing_service.py
│   │   └── ...
│   └── uploads/               # Uploaded files storage
│
├── frontend/                   # Next.js application
│   ├── src/
│   │   ├── app/              # Page routes
│   │   │   ├── dashboard/
│   │   │   ├── datasets/
│   │   │   ├── login/
│   │   │   ├── profile/
│   │   │   ├── upload/
│   │   │   └── ...
│   │   ├── components/        # React components
│   │   ├── hooks/            # Custom hooks
│   │   └── lib/              # Utilities & helpers
│   ├── package.json
│   └── tsconfig.json
│
└── README.md                  # This file
```

## 🚀 Prerequisites

- **Python 3.8+** (Backend)
- **Node.js 18+** and npm/yarn (Frontend)
- **SQLite, PostgreSQL, or MySQL** (Database)
- **LLM API Keys** (at least one of: OpenAI, Groq, Gemini, OpenRouter)

## 📦 Installation

### Clone the Repository

```bash
git clone <repository-url>
cd AI_Data_Visualizer
```

### Backend Setup

1. **Create Python Virtual Environment**:
   ```bash
   python -m venv .venv
   
   # On Windows
   .venv\Scripts\activate
   
   # On macOS/Linux
   source .venv/bin/activate
   ```

2. **Install Python Dependencies**:
   ```bash
   cd backend
   pip install -r requirements.txt
   cd ..
   ```

3. **Configure Environment Variables**:
   Create `.env` file in the `backend/` directory:
   ```
   # Database
   DATABASE_URL=sqlite:///./test.db
   
   # JWT
   SECRET_KEY=your-secret-key-here
   ALGORITHM=HS256
   
   # LLM Providers
   OPENAI_API_KEY=your-openai-key
   GROQ_API_KEY=your-groq-key
   GEMINI_API_KEY=your-gemini-key
   OPENROUTER_API_KEY=your-openrouter-key
   
   # CORS
   FRONTEND_URL=http://localhost:3000
   ```

### Frontend Setup

1. **Install Node Dependencies**:
   ```bash
   cd frontend
   npm install
   cd ..
   ```

2. **Configure Environment Variables**:
   Create `.env.local` file in the `frontend/` directory:
   ```
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```

## ▶️ Running the Project

### Start Backend Server

```bash
cd backend
python -m uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Start Frontend Development Server

```bash
cd frontend
npm run dev
```

The application will be available at `http://localhost:3000`

## 📖 API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Main API Endpoints

- **Authentication**: `/api/auth/` - Login, register, refresh token
- **Datasets**: `/api/datasets/` - Upload, list, delete datasets
- **Dashboards**: `/api/dashboards/` - Create, update, delete dashboards
- **Charts**: `/api/charts/` - Generate, configure charts
- **Analysis**: `/api/analysis/` - Data analysis and insights
- **Chat**: `/api/chat/` - Chat with your data
- **Export**: `/api/export/` - Export data and reports
- **Settings**: `/api/settings/` - User preferences

## 🔐 Environment Variables

### Backend (.env)

```
DATABASE_URL=sqlite:///./test.db          # Database connection string
SECRET_KEY=your-secret-key               # JWT secret key
ALGORITHM=HS256                          # JWT algorithm
OPENAI_API_KEY=sk-...                    # OpenAI API key
GROQ_API_KEY=gsk_...                     # Groq API key
GEMINI_API_KEY=...                       # Google Gemini API key
OPENROUTER_API_KEY=sk-...                # OpenRouter API key
FRONTEND_URL=http://localhost:3000       # Frontend URL for CORS
```

### Frontend (.env.local)

```
NEXT_PUBLIC_API_URL=http://localhost:8000  # Backend API URL
```

## 🎯 Usage

### 1. Register/Login
   - Create an account or login with existing credentials

### 2. Upload Dataset
   - Navigate to "Upload" page
   - Select CSV file
   - Review data preview and quality metrics

### 3. Create Dashboard
   - Go to "Dashboards" page
   - Create new dashboard
   - Add charts from your datasets

### 4. Generate Charts
   - Select dataset and columns
   - Use AI recommendation for chart type
   - Customize chart configuration

### 5. Chat with Data
   - Use chat panel to ask questions
   - Get AI-powered insights
   - Export analysis results

## 🔧 Development

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

### Linting & Formatting

```bash
# Backend (with pylint or flake8)
cd backend
flake8 .

# Frontend
cd frontend
npm run lint
```

### Building for Production

```bash
# Backend
cd backend
gunicorn -w 4 -b 0.0.0.0:8000 main:app

# Frontend
cd frontend
npm run build
npm start
```

## 📝 License

This project is licensed under the MIT License - see LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📧 Support

For issues and questions:
- Create an issue on GitHub
- Check existing documentation
- Review API docs at `/docs`

## 🙏 Acknowledgments

- FastAPI for backend framework
- Next.js for frontend framework
- Recharts for visualization
- LLM providers: OpenAI, Groq, Google Gemini, OpenRouter
