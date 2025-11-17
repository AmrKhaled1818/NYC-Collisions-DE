import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from 'recharts';

interface DriverGenderData {
  [key: string]: any;
  total_collisions: number;
  percentage?: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
}

interface DriverGenderChartProps {
  data: DriverGenderData[];
}

// Gradient from red to yellow
const colors = ['rgb(30, 178, 224)', 'rgb(30, 98, 224)', 'rgb(30, 59, 224)', 'rgb(10, 15, 180)'];

export default function DriverGenderChart({ data }: DriverGenderChartProps) {
  // Find the gender column name
  const genderKey = Object.keys(data[0] || {}).find(
    (key) =>
      key.toLowerCase().includes('gender') ||
      (key !== 'total_collisions' && key !== 'percentage' && !key.includes('NUMBER'))
  );

  const processedData = data
    .map((item) => ({
      name: item[genderKey || ''] || 'Unknown',
      value: item.total_collisions || 0,
      percentage: item.percentage || 0,
    }))
    .filter((item) => item.name && item.name !== 'Unknown' && item.name !== '');

  if (processedData.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <PieChart>
        <Pie
          data={processedData}
          cx="50%"
          cy="50%"
          labelLine={false}
          label={({ name, percentage }) => `${name}: ${percentage.toFixed(1)}%`}
          outerRadius={100}
          fill="#8884d8"
          dataKey="value"
        >
          {processedData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={colors[index % colors.length]} />
          ))}
        </Pie>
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
          formatter={(value: number, name: string, props: any) => [
            `${value.toLocaleString()} (${props.payload.percentage.toFixed(2)}%)`,
            'Collisions'
          ]}
        />
        <Legend 
          wrapperStyle={{ paddingTop: '20px', color: '#ffffff' }} 
          iconType="circle"
        />
      </PieChart>
    </ResponsiveContainer>
  );
}

