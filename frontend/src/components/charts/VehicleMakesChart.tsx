import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Cell } from 'recharts';

interface VehicleMakesData {
  [key: string]: any;
  count: number;
}

interface VehicleMakesChartProps {
  data: VehicleMakesData[];
}

// Gradient from red to yellow through orange
const colors = ['#ef4444', '#f97316', '#fb923c', '#fdba74', '#fcd34d', '#fbbf24', '#f59e0b'];

export default function VehicleMakesChart({ data }: VehicleMakesChartProps) {
  // Find the make column name
  const makeKey = Object.keys(data[0] || {}).find(
    (key) =>
      key.toLowerCase().includes('make') ||
      (key !== 'count' && key.toLowerCase().includes('vehicle'))
  );

  const processedData = (data || [])
    .map((item) => ({
      make: item[makeKey || ''] || item.type || 'Unknown',
      count: item.count || 0,
    }))
    .filter((item) => item.make && item.make !== 'Unknown' && item.make !== '')
    .sort((a, b) => b.count - a.count)
    .slice(0, 10);

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={processedData} layout="vertical">
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis type="number" stroke="rgba(255,255,255,0.5)" style={{ fontSize: '12px' }} />
        <YAxis
          type="category"
          dataKey="make"
          width={100}
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '12px' }}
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
        />
        <Legend 
          wrapperStyle={{ paddingTop: '20px', color: '#ffffff' }} 
          iconType="square"
        />
        <Bar dataKey="count" name="Incidents" radius={[0, 8, 8, 0]}>
          {processedData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={colors[index % colors.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

