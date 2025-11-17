import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Cell } from 'recharts';

interface TrafficControlData {
  [key: string]: any;
  total_collisions: number;
  injury_rate?: number;
  fatality_rate?: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
}

interface TrafficControlDevicesChartProps {
  data: TrafficControlData[];
}

// Gradient from red to yellow through orange
const colors = ['#ef4444', '#f97316', '#fb923c', '#fdba74', '#fcd34d', '#fbbf24'];

export default function TrafficControlDevicesChart({ data }: TrafficControlDevicesChartProps) {
  // Find the device column name
  const deviceKey = Object.keys(data[0] || {}).find(
    (key) =>
      key.toLowerCase().includes('traffic') ||
      key.toLowerCase().includes('control') ||
      (key !== 'total_collisions' && key !== 'injury_rate' && key !== 'fatality_rate' && !key.includes('NUMBER'))
  );

  const processedData = data
    .map((item) => ({
      device: item[deviceKey || ''] || 'Unknown',
      injuryRate: item.injury_rate || 0,
      fatalityRate: item.fatality_rate || 0,
      collisions: item.total_collisions,
    }))
    .filter((item) => item.device && item.device !== 'Unknown' && item.device !== '')
    .slice(0, 10)
    .sort((a, b) => b.injuryRate - a.injuryRate);

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={processedData} layout="vertical">
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis type="number" stroke="rgba(255,255,255,0.5)" style={{ fontSize: '12px' }} />
        <YAxis
          type="category"
          dataKey="device"
          width={150}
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
        <Bar dataKey="injuryRate" name="Injury Rate (%)" radius={[0, 8, 8, 0]}>
          {processedData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={colors[index % colors.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

