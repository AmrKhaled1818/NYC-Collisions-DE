import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

interface SafetyEquipmentData {
  SAFETY_CATEGORY?: string;
  PERSON_CATEGORY?: string;
  total_incidents: number;
  injury_rate: number;
  fatality_rate: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
}

interface SafetyEquipmentChartProps {
  data: SafetyEquipmentData[];
}

// Gradient from red to yellow through orange
const colors = ['#ef4444', '#f97316', '#fb923c', '#fdba74', '#fcd34d', '#fbbf24', '#f59e0b'];

export default function SafetyEquipmentChart({ data }: SafetyEquipmentChartProps) {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  // Group data by safety category for stacked bars
  const safetyCategories = Array.from(new Set(data.map(item => String(item.SAFETY_CATEGORY || 'Unknown'))));
  const personCategories = Array.from(new Set(data.map(item => String(item.PERSON_CATEGORY || 'Unknown'))));

  // Create data structure for stacked bar chart
  const chartData = safetyCategories.map(safety => {
    const row: any = { safety };
    personCategories.forEach(person => {
      const match = data.find(
        d => String(d.SAFETY_CATEGORY || 'Unknown') === safety && String(d.PERSON_CATEGORY || 'Unknown') === person
      );
      row[person] = match ? match.fatality_rate : 0;
    });
    return row;
  });

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 60 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis
          dataKey="safety"
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '12px' }}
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
        {personCategories.map((person, index) => (
          <Bar 
            key={person} 
            dataKey={person} 
            stackId="a" 
            fill={colors[index % colors.length]} 
            name={person}
            radius={index === personCategories.length - 1 ? [8, 8, 0, 0] : [0, 0, 0, 0]}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

