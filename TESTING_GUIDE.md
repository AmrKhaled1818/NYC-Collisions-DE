# NYC Collisions Project - Complete Testing Guide

## What Was Fixed
✅ **Backend Issue**: The `severity-over-years` endpoint was failing because it tried to extract the year from a TEXT column. Fixed by casting `crash_date::DATE` in the SQL query.

## Current Status
- ✅ PostgreSQL database with 5,757,039 records
- ✅ Backend running on http://127.0.0.1:5002
- ✅ All 10 research endpoints working
- ✅ Fast query performance (< 1 second)

---

## How to Test the Whole Project

### Step 1: Test the Backend (API)

#### 1.1 Verify Backend is Running
```bash
cd ~/Desktop/NYC-Collisions-DE-V/backend

# Check if backend is running
curl http://127.0.0.1:5002/health
```

**Expected output:**
```json
{
    "status": "healthy",
    "records_loaded": 0,
    "memory_usage_mb": 120.25,
    "system_memory_percent": 32.6,
    "cache_size": 0
}
```

If not running, start it:
```bash
./start_backend.sh
```

#### 1.2 Test All Research Endpoints

Run this test script to verify all endpoints:
```bash
# Save this as test_backend.sh
cd ~/Desktop/NYC-Collisions-DE-V/backend

echo "Testing All Backend Endpoints"
echo "==============================="

endpoints=(
    "day-of-week"
    "severity-over-years"
    "traffic-control-devices"
    "contributing-factors"
    "time-of-day"
    "borough-locations"
    "driver-gender"
    "vehicle-makes"
    "injury-severity-by-age"
    "vehicle-positions-roles"
)

for endpoint in "${endpoints[@]}"; do
    echo -n "Testing $endpoint... "
    response=$(curl -s -X POST "http://localhost:5002/api/research/$endpoint" \
        -H "Content-Type: application/json" \
        -d '{"filters": {}}' \
        --max-time 10)

    success=$(echo "$response" | python3 -c "import sys, json; print(json.load(sys.stdin).get('success', False))")

    if [ "$success" = "True" ]; then
        echo "✅ OK"
    else
        echo "❌ FAILED"
    fi
done

echo ""
echo "Backend testing complete!"
```

Make it executable and run it:
```bash
chmod +x test_backend.sh
./test_backend.sh
```

#### 1.3 Test with Filters

Test endpoints with filters to ensure filtering works:
```bash
# Test filtering by borough
curl -X POST http://localhost:5002/api/research/borough-locations \
  -H "Content-Type: application/json" \
  -d '{"filters": {"borough": ["brooklyn", "manhattan"]}}'

# Test filtering by day of week
curl -X POST http://localhost:5002/api/research/day-of-week \
  -H "Content-Type: application/json" \
  -d '{"filters": {"day_of_week": ["Friday", "Saturday"]}}'
```

---

### Step 2: Test the Frontend

#### 2.1 Check Frontend Files
```bash
cd ~/Desktop/NYC-Collisions-DE-V/frontend

# Verify frontend files exist
ls -la src/
```

#### 2.2 Install Frontend Dependencies (if not already done)
```bash
npm install
```

#### 2.3 Start Frontend Development Server
```bash
npm run dev
```

**Expected output:**
```
  VITE v5.x.x  ready in XXX ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
```

#### 2.4 Open in Browser
Open your browser and go to:
```
http://localhost:5173
```

#### 2.5 Test Frontend Features

**Visual Tests:**
1. **Dashboard Loads**: The main dashboard should display
2. **Charts Render**: Check that charts/visualizations appear
3. **Filter Panel**: Verify filter panel is visible and interactive
4. **Navigation**: Test navigation between different sections

**Functional Tests:**
1. **Apply Filters**:
   - Select a borough (e.g., Brooklyn)
   - Select a day of week (e.g., Friday)
   - Click "Apply Filters" button
   - Verify charts update with filtered data

2. **Reset Filters**:
   - Click "Reset" or "Clear Filters"
   - Verify charts show all data again

3. **Research Questions**:
   - Navigate through each research question/chart
   - Verify data loads for each one:
     - Day of Week Analysis
     - Severity Over Years
     - Traffic Control Devices
     - Contributing Factors
     - Time of Day
     - Borough Locations
     - Driver Gender
     - Vehicle Makes
     - Injury Severity by Age
     - Vehicle Positions/Roles

4. **Check Network Requests**:
   - Open browser DevTools (F12)
   - Go to Network tab
   - Refresh page or apply filters
   - Verify API calls to `http://127.0.0.1:5002/api/research/*` are successful (Status 200)

---

### Step 3: Test the Full Stack Together

#### 3.1 End-to-End Test

With both backend and frontend running:

1. **Open frontend** in browser: http://localhost:5173
2. **Select filters**:
   - Borough: Manhattan
   - Time: Morning (or select hour range)
3. **Apply filters**
4. **Verify**:
   - Charts update immediately
   - Loading indicators appear and disappear
   - Data reflects the filters applied
   - No errors in browser console
   - No errors in backend terminal

#### 3.2 Performance Test

Test with different filter combinations:
```bash
# Test 1: Single borough
# Frontend: Select "Brooklyn" → Apply
# Expected: Fast response (< 1 second)

# Test 2: Multiple filters
# Frontend: Select "Brooklyn", "Friday", "Evening" → Apply
# Expected: Fast response (< 2 seconds)

# Test 3: No filters (all data)
# Frontend: Clear all filters → Apply
# Expected: Response in < 1 second (5.7M rows aggregated)
```

#### 3.3 Check Console Logs

**Backend Terminal:**
```bash
# Should see requests like:
127.0.0.1 - - [21/Nov/2025 15:25:42] "POST /api/research/day-of-week HTTP/1.1" 200 -
127.0.0.1 - - [21/Nov/2025 15:25:51] "POST /api/research/borough-locations HTTP/1.1" 200 -
```

**Frontend Browser Console:**
- Should see no errors
- API responses should return `success: true`

---

## Quick Test Commands

### Test Backend Only
```bash
# Terminal 1: Start backend
cd ~/Desktop/NYC-Collisions-DE-V/backend
./start_backend.sh

# Terminal 2: Test endpoints
curl http://127.0.0.1:5002/health
curl -X POST http://localhost:5002/api/research/day-of-week \
  -H "Content-Type: application/json" -d '{"filters": {}}'
```

### Test Full Stack
```bash
# Terminal 1: Backend
cd ~/Desktop/NYC-Collisions-DE-V/backend
./start_backend.sh

# Terminal 2: Frontend
cd ~/Desktop/NYC-Collisions-DE-V/frontend
npm run dev

# Browser: Open http://localhost:5173
```

---

## Expected Results Summary

### Backend Tests
✅ All 10 endpoints return `{"success": true}`
✅ Query response time < 1 second
✅ Memory usage stays under 200 MB
✅ Database has 5,757,039 rows

### Frontend Tests
✅ Dashboard loads without errors
✅ All charts render correctly
✅ Filters work and update charts
✅ No console errors
✅ Smooth navigation between views

### Full Stack Tests
✅ Frontend successfully calls backend API
✅ Charts update when filters applied
✅ Data matches filter selections
✅ No CORS errors
✅ Fast response times

---

## Troubleshooting

### Backend Issues

**Problem**: Backend won't start
```bash
# Check PostgreSQL is running
systemctl is-active postgresql

# If not, start it
sudo systemctl start postgresql

# Restart backend
cd ~/Desktop/NYC-Collisions-DE-V/backend
pkill -f "python.*app.py"
./start_backend.sh
```

**Problem**: Endpoints return errors
```bash
# Check backend logs in terminal
# Verify database has data
psql -d collisions_db -c "SELECT COUNT(*) FROM collisions"
```

### Frontend Issues

**Problem**: Frontend won't start
```bash
# Reinstall dependencies
cd ~/Desktop/NYC-Collisions-DE-V/frontend
rm -rf node_modules package-lock.json
npm install
npm run dev
```

**Problem**: API calls fail (CORS errors)
- Check backend is running on port 5002
- Verify CORS is enabled in `backend/app.py` (it is)
- Check browser console for exact error

**Problem**: Charts don't load
- Check browser console for JavaScript errors
- Verify API responses in Network tab
- Check that backend endpoints return data

---

## Production Deployment Notes

When ready to deploy:

### Backend
1. Use a production WSGI server (e.g., Gunicorn):
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5002 app:app
   ```

2. Set up PostgreSQL for production
3. Configure environment variables
4. Enable SSL/HTTPS

### Frontend
1. Build for production:
   ```bash
   npm run build
   ```

2. Serve with Nginx or Apache
3. Update API endpoint URLs to production backend
4. Enable HTTPS

---

## Summary

Your NYC Collisions project is fully functional with:
- ✅ PostgreSQL database (5.7M records)
- ✅ Flask backend with 10 research endpoints
- ✅ React/TypeScript frontend with visualizations
- ✅ Fast performance (< 1s queries)
- ✅ Filtering and aggregation working

**To test everything:**
1. Start backend: `cd backend && ./start_backend.sh`
2. Start frontend: `cd frontend && npm run dev`
3. Open browser: http://localhost:5173
4. Apply filters and verify charts update

All set! 🚀
