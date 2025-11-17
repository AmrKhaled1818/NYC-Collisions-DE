import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

interface SeverityOverYearsData {
  YEAR?: number;
  Year?: number;
  year?: number;
  total_collisions: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
  total_injured?: number;
  total_killed?: number;
}

interface SeverityOverYearsChartProps {
  data: SeverityOverYearsData[];
}

export default function SeverityOverYearsChart({ data }: SeverityOverYearsChartProps) {
  const processedData = data
    .map((item) => ({
      year: item.YEAR || item.Year || item.year || 0,
      injured: item.total_injured || item['NUMBER OF PERSONS INJURED'] || 0,
      killed: item.total_killed || item['NUMBER OF PERSONS KILLED'] || 0,
    }))
    .sort((a, b) => a.year - b.year);

  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={processedData}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis
          dataKey="year"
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
          iconType="line"
        />
        <Line
          type="monotone"
          dataKey="injured"
          stroke="rgb(15, 149, 215)"
          strokeWidth={2}
          dot={{ fill: 'rgb(34, 13, 227)', r: 3 }}
          name="Injured"
        />
        <Line
          type="monotone"
          dataKey="killed"
          stroke="rgb(103, 101, 236)"
          strokeWidth={2}
          dot={{ fill: 'rgb(76, 20, 197)', r: 3 }}
          name="Killed"
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

