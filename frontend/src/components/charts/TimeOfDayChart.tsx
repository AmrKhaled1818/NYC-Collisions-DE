import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

interface TimeOfDayData {
  TIME_PERIOD?: string;
  total_collisions: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
}

interface TimeOfDayChartProps {
  data: TimeOfDayData[];
}

export default function TimeOfDayChart({ data }: TimeOfDayChartProps) {
  const periodOrder = ['Morning', 'Afternoon', 'Evening', 'Night'];
  const processedData = data
    .map((item) => ({
      period: item.TIME_PERIOD || 'Unknown',
      incidents: item.total_collisions,
    }))
    .sort((a, b) => {
      const aIndex = periodOrder.indexOf(a.period);
      const bIndex = periodOrder.indexOf(b.period);
      return (aIndex === -1 ? 999 : aIndex) - (bIndex === -1 ? 999 : bIndex);
    });

  return (
    <ResponsiveContainer width="100%" height={300}>
      <AreaChart data={processedData}>
        <defs>
          <linearGradient id="colorIncidents" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#d4d4d4" stopOpacity={0.3} />
            <stop offset="95%" stopColor="#d4d4d4" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis
          dataKey="period"
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '12px' }}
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
        <Area
          type="monotone"
          dataKey="incidents"
          stroke="#d4d4d4"
          strokeWidth={2}
          fill="url(#colorIncidents)"
          name="Incidents"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}

