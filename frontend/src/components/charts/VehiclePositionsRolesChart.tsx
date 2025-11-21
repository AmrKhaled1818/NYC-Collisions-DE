import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Cell } from 'recharts';

interface VehiclePositionsRolesData {
  vehicle_positions?: any[];
  person_roles?: any[];
  [key: string]: any;
}

interface VehiclePositionsRolesChartProps {
  data: VehiclePositionsRolesData;
}

// Gradient from red to yellow through orange
const colors = ['rgb(13, 23, 174)', 'rgb(13, 23, 174)', 'rgb(13, 23, 174)', 'rgb(13, 23, 174)', 'rgb(13, 23, 174)', 'rgb(13, 23, 174)'];

// Function to abbreviate long position names
const abbreviatePosition = (position: string): string => {
  if (!position) return '';
  
  // Common abbreviations
  const abbreviations: Record<string, string> = {
    'riding/hanging on outside': 'Riding Outside',
    "if one person is seated on another person's lap": 'Lap Seating',
    'any person in the rear of a station wagon, pick-up truck, all passengers on a bus, etc': 'Rear/Bus Passengers',
    'does not apply': 'N/A',
    'right rear passenger or motorcycle sidecar passenger': 'Right Rear/Sidecar',
    'middle rear seat': 'Middle Rear',
    'driver': 'Driver',
    'middle front seat, or passenger lying across a seat': 'Middle Front/Lying',
    'passenger lying across a seat': 'Lying Across Seat',
    'left rear passenger': 'Left Rear',
    'front passenger, if two or more persons, including the driver, are in the front seat': 'Front Passenger',
  };
  
  // Check for exact match first
  if (abbreviations[position]) {
    return abbreviations[position];
  }
  
  // If no match, truncate to 20 characters
  if (position.length > 20) {
    return position.substring(0, 17) + '...';
  }
  
  return position;
};

export default function VehiclePositionsRolesChart({ data }: VehiclePositionsRolesChartProps) {
  // Extract only vehicle positions
  let positions: any[] = [];
  let positionNameKey = '';

  if (data.vehicle_positions && Array.isArray(data.vehicle_positions) && data.vehicle_positions.length > 0) {
    positions = data.vehicle_positions;
    // Try to find position key - check for 'position' first, then other variations
    positionNameKey = Object.keys(positions[0]).find(
      (key) => key.toLowerCase() === 'position'
    ) || Object.keys(positions[0]).find(
      (key) =>
        key.toLowerCase().includes('position') ||
        key.toLowerCase().includes('vehicle') ||
        (key !== 'total_collisions' && key !== 'severity_rate' && key !== 'injury_rate' && !key.includes('NUMBER'))
    ) || '';
  }

  // Process positions only
  const processedData = positions
    .map((item: any) => {
      const rawName = item[positionNameKey] || item.position || 'Unknown';
      const fullName = String(rawName);
      return {
        name: abbreviatePosition(fullName),
        fullName: fullName, // Keep full name for tooltip
        severityRate: item.severity_rate || 0,
        collisions: item.total_collisions || 0,
        injured: item['NUMBER OF PERSONS INJURED'] || 0,
        killed: item['NUMBER OF PERSONS KILLED'] || 0,
      };
    })
    .filter((item: any) => item.fullName && item.fullName !== 'Unknown' && item.fullName !== '' && item.fullName !== 'nan')
    .sort((a: any, b: any) => b.severityRate - a.severityRate)
    .slice(0, 10);

  if (processedData.length === 0) {
    return (
      <div className="flex items-center justify-center h-[400px] text-neutral-400">
        No data available
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={400}>
      <BarChart data={processedData} margin={{ top: 20, right: 30, left: 20, bottom: 60 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis
          dataKey="name"
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '11px' }}
          angle={-45}
          textAnchor="end"
          height={80}
          interval={0}
        />
        <YAxis
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '12px' }}
          label={{ value: 'Fatality Rate (%)', angle: -90, position: 'insideLeft', style: { fill: 'rgba(255,255,255,0.5)' } }}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: 'rgba(0,0,0,0.9)',
            border: '1px solid rgba(255,255,255,0.2)',
            borderRadius: '8px',
            backdropFilter: 'blur(12px)',
            color: '#ffffff',
          }}
          labelStyle={{ color: '#fff' }}
          itemStyle={{ color: '#fff' }}
          formatter={(value: number, name: string) => {
            if (name === 'Fatality Rate (%)') {
              return [`${value.toFixed(2)}%`, 'Fatality Rate'];
            }
            return [value, name];
          }}
          labelFormatter={(label) => {
            const fullName = processedData.find(d => d.name === label)?.fullName || label;
            return `Position: ${fullName}`;
          }}
        />
        <Legend 
          wrapperStyle={{ paddingTop: '20px', color: '#ffffff' }} 
          iconType="square"
        />
        <Bar dataKey="severityRate" name="Fatality Rate (%)" radius={[8, 8, 0, 0]}>
          {processedData.map((_, index) => (
            <Cell key={`cell-${index}`} fill={colors[index % colors.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

