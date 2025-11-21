import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Cell } from 'recharts';

interface WeatherData {
  [key: string]: any;
  total_collisions: number;
  injury_rate?: number;
  fatality_rate?: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
}

interface WeatherConditionsChartProps {
  data: WeatherData[];
}

// Gradient from red to yellow through orange
const colors = ['#ef4444', '#f97316', '#fb923c', '#fdba74', '#fcd34d', '#fbbf24', '#f59e0b'];

export default function WeatherConditionsChart({ data }: WeatherConditionsChartProps) {
  // Find the weather column name
  const weatherKey = Object.keys(data[0] || {}).find(
    (key) =>
      key.toLowerCase().includes('weather') ||
      (key !== 'total_collisions' && key !== 'injury_rate' && key !== 'fatality_rate' && !key.includes('NUMBER'))
  );

  const processedData = data
    .map((item) => ({
      weather: String(item[weatherKey || ''] || 'Unknown'),
      collisions: item.total_collisions,
      injured: item['NUMBER OF PERSONS INJURED'] || 0,
      killed: item['NUMBER OF PERSONS KILLED'] || 0,
    }))
    .filter((item) => item.weather && item.weather !== 'Unknown' && item.weather !== '')
    .sort((a, b) => b.collisions - a.collisions)
    .slice(0, 10);

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={processedData}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis
          dataKey="weather"
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '12px' }}
          angle={-45}
          textAnchor="end"
          height={100}
        />
        <YAxis stroke="rgba(255,255,255,0.5)" style={{ fontSize: '12px' }} />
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
        <Bar dataKey="collisions" name="Total Collisions" radius={[8, 8, 0, 0]}>
          {processedData.map((_entry, index) => (
            <Cell key={`cell-${index}`} fill={colors[index % colors.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

