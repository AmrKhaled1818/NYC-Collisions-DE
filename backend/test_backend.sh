#!/bin/bash
# Quick Backend Test Script
# Tests all research endpoints

cd "$(dirname "$0")"

echo "🧪 Testing NYC Collisions Backend"
echo "=================================="
echo ""

# Check if backend is running
if ! curl -s http://127.0.0.1:5002/health > /dev/null 2>&1; then
    echo "❌ Backend is not running!"
    echo "Please start it with: ./start_backend.sh"
    exit 1
fi

echo "✅ Backend is running"
echo ""

# Test health endpoint
echo "Testing /health endpoint..."
health_response=$(curl -s http://127.0.0.1:5002/health)
records=$(echo "$health_response" | python3 -c "import sys, json; print(json.load(sys.stdin).get('records_loaded', 0))" 2>/dev/null || echo "0")
echo "   Records loaded: $records"
echo ""

# Array of endpoints to test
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

echo "Testing Research Endpoints:"
echo "---------------------------"

passed=0
failed=0

for endpoint in "${endpoints[@]}"; do
    echo -n "  $endpoint... "

    response=$(curl -s -X POST "http://localhost:5002/api/research/$endpoint" \
        -H "Content-Type: application/json" \
        -d '{"filters": {}}' \
        --max-time 10 2>/dev/null)

    if [ $? -ne 0 ]; then
        echo "❌ TIMEOUT/ERROR"
        ((failed++))
        continue
    fi

    success=$(echo "$response" | python3 -c "import sys, json; print(json.load(sys.stdin).get('success', False))" 2>/dev/null)

    if [ "$success" = "True" ]; then
        data_count=$(echo "$response" | python3 -c "import sys, json; d=json.load(sys.stdin); print(len(d.get('data', [])))" 2>/dev/null || echo "?")
        echo "✅ OK ($data_count items)"
        ((passed++))
    else
        message=$(echo "$response" | python3 -c "import sys, json; print(json.load(sys.stdin).get('message', 'Unknown error'))" 2>/dev/null || echo "Parse error")
        echo "❌ FAILED - $message"
        ((failed++))
    fi
done

echo ""
echo "=================================="
echo "Results: $passed passed, $failed failed"
echo ""

if [ $failed -eq 0 ]; then
    echo "✅ All tests passed! Backend is working correctly."
    exit 0
else
    echo "⚠️  Some tests failed. Check the backend logs for details."
    exit 1
fi
