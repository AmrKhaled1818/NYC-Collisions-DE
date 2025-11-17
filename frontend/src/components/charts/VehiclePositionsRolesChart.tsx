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
const colors = ['#ef4444', '#f97316', '#fb923c', '#fdba74', '#fcd34d', '#fbbf24'];

export default function VehiclePositionsRolesChart({ data }: VehiclePositionsRolesChartProps) {
  // Extract only vehicle positions
  let positions: any[] = [];
  let positionNameKey = '';

  if (data.vehicle_positions && Array.isArray(data.vehicle_positions) && data.vehicle_positions.length > 0) {
    positions = data.vehicle_positions;
    positionNameKey = Object.keys(positions[0]).find(
      (key) =>
        key.toLowerCase().includes('position') ||
        key.toLowerCase().includes('vehicle') ||
        (key !== 'total_collisions' && key !== 'severity_rate' && key !== 'injury_rate' && !key.includes('NUMBER'))
    ) || '';
  }

  // Process positions only
  const processedData = positions
    .map((item: any) => ({
      name: item[positionNameKey] || 'Unknown',
      severityRate: item.severity_rate || 0,
      collisions: item.total_collisions || 0,
    }))
    .filter((item: any) => item.name && item.name !== 'Unknown' && item.name !== '')
    .sort((a: any, b: any) => b.severityRate - a.severityRate)
    .slice(0, 10);

  if (processedData.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={processedData} margin={{ top: 20, right: 30, left: 20, bottom: 80 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis
          dataKey="name"
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '11px' }}
          angle={-45}
          textAnchor="end"
          height={100}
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
          formatter={(value: number) => [`${value.toFixed(2)}%`, 'Fatality Rate']}
        />
        <Legend 
          wrapperStyle={{ paddingTop: '20px', color: '#ffffff' }} 
          iconType="square"
        />
        <Bar dataKey="severityRate" name="Fatality Rate (%)" radius={[8, 8, 0, 0]}>
          {processedData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={colors[index % colors.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

