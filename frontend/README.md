# NYC Traffic Collision Analytics Dashboard - Frontend

A modern React + TypeScript dashboard for visualizing NYC traffic collision data with a glassmorphic 3D carousel interface.

## Features

- 🎨 Glassmorphic UI design with dark theme
- 🔄 3D carousel navigation between chart pages
- 📊 10 interactive charts using Recharts
- 🔍 Filter system with breadcrumb navigation
- 📱 Responsive design (mobile and desktop)

## Prerequisites

- Node.js 18+ and npm/yarn
- Backend server running on `http://localhost:5002`

## Installation

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

## Development

Start the development server:
```bash
npm run dev
```

The application will be available at `http://localhost:3001`

## Building for Production

Build the application:
```bash
npm run build
```

Preview the production build:
```bash
npm run preview
```

## Project Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── charts/          # Chart components (10 charts)
│   │   ├── Navbar.tsx       # Navigation bar
│   │   ├── FilterBreadcrumb.tsx  # Filter pills
│   │   ├── Carousel3D.tsx   # 3D carousel component
│   │   ├── PageLayout.tsx   # Page container
│   │   ├── ChartCard.tsx    # Chart wrapper card
│   │   └── DashboardCarousel.tsx  # Main dashboard logic
│   ├── App.tsx              # Root component
│   ├── main.tsx             # Entry point
│   └── index.css            # Global styles
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
└── tailwind.config.js
```

## Research Questions Covered

The dashboard displays 10 charts answering research questions:

1. **Day of Week Analysis** (Hamza) - Collisions by day of week
2. **Severity Over Years** (Hamza) - Injury trends over time
3. **Traffic Control Devices** (Amr) - Impact of traffic devices
4. **Weather Conditions** (Amr) - Weather impact on collisions
5. **Time of Day** (Eyad Hussein) - Collision patterns by time period
6. **Borough Locations** (Eyad Hussein) - Collisions by borough
7. **Driver Gender** (Aly Hussam) - Male vs female driver statistics
8. **Vehicle Makes** (Aly Hussam) - Most common vehicle makes
9. **Injury Severity by Age** (Eyad Ibrahim) - Age group analysis
10. **Vehicle Positions & Roles** (Eyad Ibrahim) - Position and role analysis

## Technologies

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool and dev server
- **Tailwind CSS** - Styling
- **Recharts** - Chart library
- **Lucide React** - Icons

## API Integration

The frontend communicates with the backend API at `http://localhost:5002` (configured via Vite proxy). Endpoints used:

- `/api/research/day-of-week`
- `/api/research/severity-over-years`
- `/api/research/traffic-control-devices`
- `/api/research/weather-conditions`
- `/api/research/time-of-day`
- `/api/research/borough-locations`
- `/api/research/driver-gender`
- `/api/research/vehicle-makes`
- `/api/research/injury-severity-by-age`
- `/api/research/vehicle-positions-roles`

All endpoints accept POST requests with optional `filters` in the request body.

