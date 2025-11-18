import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

interface DayOfWeekData {
  day_of_week?: string;
  DAY_OF_WEEK?: string;
  total_collisions: number;
  total_injured: number;
  total_killed: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
}

interface DayOfWeekChartProps {
  data: DayOfWeekData[];
}

export default function DayOfWeekChart({ data }: DayOfWeekChartProps) {
  const dayOrder = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  const processedData = data
    .map((item) => ({
      day: item.day_of_week || item.DAY_OF_WEEK || 'Unknown',
      collisions: item.total_collisions,
      injured: item.total_injured || item['NUMBER OF PERSONS INJURED'] || 0,
      killed: item.total_killed || item['NUMBER OF PERSONS KILLED'] || 0,
    }))
    .sort((a, b) => {
      const aIndex = dayOrder.indexOf(a.day);
      const bIndex = dayOrder.indexOf(b.day);
      return (aIndex === -1 ? 999 : aIndex) - (bIndex === -1 ? 999 : bIndex);
    });

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={processedData} margin={{ top: 20, right: 30, left: 20, bottom: 80 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis
          dataKey="day"
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '12px' }}
          angle={-45}
          textAnchor="end"
          height={80}
          interval={0}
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
        <Bar dataKey="collisions" fill="rgb(13, 123, 227)" radius={[8, 8, 0, 0]} name="Total Collisions" />
        <Bar dataKey="injured" fill="rgb(20, 8, 235)" radius={[8, 8, 0, 0]} name="Total Injured" />
        <Bar dataKey="killed" fill="rgb(24, 8, 125)" radius={[8, 8, 0, 0]} name="Total Killed" />
      </BarChart>
    </ResponsiveContainer>
  );
}

