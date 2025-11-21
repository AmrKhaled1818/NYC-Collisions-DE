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

// Colors for m, f, and others
const colors = ['rgb(30, 178, 224)', 'rgb(30, 98, 224)', 'rgb(100, 100, 200)'];

export default function DriverGenderChart({ data }: DriverGenderChartProps) {
  // Find the gender column name
  const genderKey = Object.keys(data[0] || {}).find(
    (key) =>
      key.toLowerCase().includes('gender') ||
      (key !== 'total_collisions' && key !== 'percentage' && !key.includes('NUMBER'))
  );

  // Process data and group "u" and "no_person" into "others"
  const genderData: { [key: string]: { value: number; percentage: number } } = {};
  let totalCollisions = 0;

  data.forEach((item) => {
    const rawName = item[genderKey || ''];
    const name = String(rawName || '').trim();
    const value = item.total_collisions || 0;

    if (!name || name === '') return;

    totalCollisions += value;

    // Map gender values to m, f, or others
    let category: string;
    const normalizedName = name.toLowerCase();
    
    if (normalizedName === 'm' || normalizedName === 'male') {
      category = 'm';
    } else if (normalizedName === 'f' || normalizedName === 'female') {
      category = 'f';
    } else {
      // Group "u", "no_person", and any other values into "others"
      category = 'others';
    }
    
    if (!genderData[category]) {
      genderData[category] = { value: 0, percentage: 0 };
    }
    genderData[category].value += value;
  });

  // Calculate percentages and format data
  const processedData = Object.entries(genderData).map(([name, data]) => ({
    name: name === 'm' ? 'm' : name === 'f' ? 'f' : 'others',
    value: data.value,
    percentage: totalCollisions > 0 ? (data.value / totalCollisions) * 100 : 0,
  })).sort((a, b) => {
    // Sort: m first, f second, others last
    const order: { [key: string]: number } = { m: 0, f: 1, others: 2 };
    return (order[a.name] ?? 999) - (order[b.name] ?? 999);
  });

  if (processedData.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <PieChart margin={{top:20, right:0, left:0, bottom:0}}>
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
          {processedData.map((_, index) => (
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
          formatter={(value: number, _: string, props: any) => [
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

