# MultiTask Vision AI - React Frontend

Modern React frontend for the MultiTask Vision AI colorblind assistance application.

## Features

- 🔐 **Authentication**: Login and registration with JWT tokens
- 🎨 **5 AI Services**:
  - Outfit Buddy - Weather-based outfit recommendations
  - Color Assistant - Color detection and CVD simulation
  - Chart Analyzer - Professional chart analysis
  - Food Assistant - Food freshness and safety checking
  - Traffic Assistant - Position-based traffic signal detection
- 📱 **Responsive Design**: Works on desktop, tablet, and mobile
- 🎯 **Accessible**: CVD-friendly UI with high contrast and clear indicators
- ⚡ **Fast**: Built with Vite for optimal performance

## Tech Stack

- **React 18** - UI library
- **React Router 6** - Routing
- **Axios** - HTTP client
- **Vite** - Build tool and dev server
- **Font Awesome** - Icons

## Setup

### Prerequisites

- Node.js 16+ and npm/yarn
- Backend API running on `http://localhost:8000` (or configure via environment variable)

### Installation

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create a `.env` file (optional):
```bash
VITE_API_URL=http://localhost:8000
```

4. Start the development server:
```bash
npm run dev
```

The app will be available at `http://localhost:3000`

## Project Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── auth/          # Login and Register components
│   │   ├── common/        # Reusable components (Toast, Loading, ImageUpload)
│   │   ├── layout/        # Navbar and layout components
│   │   └── services/      # Service-specific components
│   ├── contexts/          # React Context (AuthContext)
│   ├── pages/             # Page components (Home, Services)
│   ├── services/          # API service layer
│   ├── App.jsx            # Main app component with routing
│   ├── main.jsx           # Entry point
│   └── index.css          # Global styles
├── index.html
├── package.json
├── vite.config.js
└── README.md
```

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build

## Environment Variables

- `VITE_API_URL` - Backend API URL (default: `http://localhost:8000`)

## Authentication Flow

1. User registers/logs in via `/login` or `/register`
2. JWT token is stored in `localStorage`
3. Token is automatically included in API requests via axios interceptor
4. Protected routes require authentication
5. Token expiry is handled automatically (redirects to login)

## API Integration

All API calls are made through the `services/api.js` module:

- `authAPI` - Authentication endpoints
- `serviceAPI` - Feature endpoints (outfit, charts, traffic, food, color)

## Building for Production

```bash
npm run build
```

The production build will be in the `dist/` directory. You can serve it with any static file server or deploy to platforms like:
- Vercel
- Netlify
- GitHub Pages
- AWS S3 + CloudFront

## Development Notes

- The app uses React Context for global state management (authentication)
- Toast notifications are managed via a custom hook
- All service components follow a similar pattern for consistency
- CSS variables are used for theming (defined in `index.css`)

## Troubleshooting

### CORS Issues
Make sure the backend API has CORS enabled for `http://localhost:3000`

### API Connection Errors
- Verify the backend is running on the correct port
- Check `VITE_API_URL` environment variable
- Ensure the backend API is accessible

### Authentication Issues
- Clear `localStorage` if tokens are corrupted
- Check browser console for error messages
- Verify JWT token format in Network tab

## Contributing

When adding new features:
1. Follow the existing component structure
2. Use the common components (Toast, Loading, ImageUpload) when possible
3. Add proper error handling
4. Update this README if needed

## License

Same as the main project.

