# CVD Assistance App - Setup Guide

This guide will help you set up and run the CVD (Color Vision Deficiency) Assistance application.

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Node.js 16+ (for web frontend, if using React/Next.js)
- API keys:
  - Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))
  - OpenWeatherMap API key ([Get one here](https://openweathermap.org/api)) - Optional, for outfit buddy

## 🚀 Quick Start

### 1. Clone and Navigate

```bash
cd MultiTaskVisionAI
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```env
GEMINI_API_KEY=your_actual_gemini_api_key
WEATHER_API_KEY=your_actual_weather_api_key
JWT_SECRET_KEY=your-random-secret-key-here
```

### 5. Start the API Server

```bash
cd api
python main.py
```

Or using uvicorn directly:

```bash
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### 6. Test the API

Visit `http://localhost:8000` in your browser to see the API health check.

Visit `http://localhost:8000/docs` for interactive API documentation (Swagger UI).

## 📁 Project Structure

```
MultiTaskVisionAI/
├── api/
│   └── main.py              # FastAPI application
├── services/                # Service classes (business logic)
│   ├── base_service.py      # Base class with Gemini AI integration
│   ├── outfit_service.py    # Outfit analysis with weather
│   ├── charts_service.py    # Chart/graph analysis
│   ├── traffic_service.py   # Traffic signal detection
│   ├── food_service.py      # Food freshness analysis
│   ├── colorshade_service.py # Color detection & CVD simulation
│   └── firebase_service.py  # Firebase storage operations
├── frontend/                # React web application
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── services/        # API client
│   │   └── contexts/        # Auth & Settings contexts
│   └── package.json
├── multimodal_agents/       # Legacy Python scripts
├── data/                    # Sample data & images
├── .env                     # Environment variables (create from .env.example)
├── .env.example             # Environment template
├── requirements.txt         # Python dependencies
└── README.md                # Project documentation
```

## 🔐 Authentication

The API uses JWT (JSON Web Tokens) for authentication.

### Register a User

```bash
curl -X POST "http://localhost:8000/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "password123",
    "email": "test@example.com",
    "cvd_type": "deuteranomaly"
  }'
```

### Login

```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "password123"
  }'
```

Save the `access_token` from the response.

### Use Authenticated Endpoints

```bash
curl -X POST "http://localhost:8000/api/outfit/analyze" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "file=@path/to/image.jpg" \
  -F "city=New York"
```

## 🎯 API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get token
- `GET /api/auth/me` - Get current user profile

### Features
- `POST /api/outfit/analyze` - Analyze outfit with weather
- `POST /api/charts/analyze` - Analyze charts/graphs
- `POST /api/traffic/analyze` - Analyze traffic signals
- `POST /api/food/analyze` - Analyze food freshness
- `POST /api/colorshade/analyze` - Analyze colors
- `POST /api/colorshade/simulate` - Simulate CVD view

### Health
- `GET /` - API health check
- `GET /api/health` - Detailed health check

## 🌐 Web Frontend

The existing web frontend in `app/` can be used, or you can build a new one.

### Using Existing Frontend

```bash
cd app
python -m http.server 8080
```

Then open `http://localhost:8080` in your browser.

### Building New Frontend (React/Next.js)

See the frontend setup section below.

## 🐛 Troubleshooting

### API Key Issues

- **Gemini API Error**: Make sure `GEMINI_API_KEY` is set correctly in `.env`
- **Weather API Error**: Weather is optional; outfit buddy will work without it

### Import Errors

If you see import errors, make sure:
1. You're in the virtual environment
2. All dependencies are installed: `pip install -r requirements.txt`
3. You're running from the project root

### Port Already in Use

If port 8000 is taken, change it in `main.py`:

```python
uvicorn.run(app, host="0.0.0.0", port=8001)  # Use different port
```

## 📝 CVD Types Supported

- `protanopia` - Missing red cones (severe)
- `protanomaly` - Weak red cones (mild)
- `deuteranopia` - Missing green cones (severe)
- `deuteranomaly` - Weak green cones (mild, most common)
- `tritanopia` - Missing blue cones (severe)
- `tritanomaly` - Weak blue cones (mild)
- `normal` - Normal color vision

## 🔒 Security Notes

- **Never commit `.env` file** - It contains secrets
- Change `JWT_SECRET_KEY` to a random string in production
- Use HTTPS in production
- Consider using environment-specific secrets management (AWS Secrets Manager, etc.)

## 🚀 Deployment

### Backend (FastAPI)

Deploy to:
- **Render**: Connect GitHub repo, set environment variables
- **Railway**: Connect repo, add environment variables
- **AWS/GCP**: Use container services (ECS, Cloud Run, etc.)

### Frontend

Deploy static files to:
- **Netlify**
- **Vercel**
- **GitHub Pages**
- **AWS S3 + CloudFront**

## 📚 Next Steps

1. Set up Firebase for user storage (replace in-memory database)
2. Add rate limiting
3. Add image size/resolution limits
4. Implement background job processing for heavy operations
5. Add analytics and monitoring

## 💡 Development Tips

- Use `--reload` flag with uvicorn for auto-reload during development
- Check `/docs` endpoint for interactive API documentation
- Use Postman or curl to test endpoints
- Check logs for detailed error messages

## 📞 Support

For issues or questions, check the code comments or create an issue in the repository.

