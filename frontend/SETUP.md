# React Frontend Setup Guide

## Quick Start

1. **Install Dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure Environment (Optional)**
   Create a `.env` file:
   ```
   VITE_API_URL=http://localhost:8000
   ```

3. **Start Development Server**
   ```bash
   npm run dev
   ```

4. **Access the Application**
   Open your browser to `http://localhost:3000`

## Prerequisites

- Node.js 16+ and npm
- Backend API running on port 8000 (or configure via `.env`)

## Project Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── auth/          # Login, Register
│   │   ├── common/         # Toast, Loading, ImageUpload
│   │   ├── layout/         # Navbar
│   │   └── services/       # Service components
│   ├── contexts/          # AuthContext, ToastContext
│   ├── pages/             # Home, Services
│   ├── services/          # API client
│   ├── App.jsx            # Main app with routing
│   └── main.jsx           # Entry point
├── index.html
├── package.json
├── vite.config.js
└── README.md
```

## Features

✅ JWT Authentication
✅ Protected Routes
✅ 5 AI Services (Outfit, Charts, Traffic, Food, Color)
✅ Toast Notifications
✅ Loading States
✅ Image Upload with Drag & Drop
✅ Responsive Design
✅ CVD-Friendly UI

## Troubleshooting

### Port Already in Use
Change the port in `vite.config.js` or use:
```bash
npm run dev -- --port 3001
```

### API Connection Issues
- Verify backend is running: `http://localhost:8000`
- Check CORS settings in backend
- Verify `.env` file has correct `VITE_API_URL`

### Build Issues
Clear cache and reinstall:
```bash
rm -rf node_modules package-lock.json
npm install
```

## Production Build

```bash
npm run build
```

Output will be in `dist/` directory.

