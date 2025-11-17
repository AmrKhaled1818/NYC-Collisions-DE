import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, Cell } from 'recharts';

interface ContributingFactorsData {
  FACTOR_CATEGORY?: string;
  VEHICLE_CATEGORY?: string;
  total_incidents: number;
  injury_rate: number;
  fatality_rate: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
}

interface ContributingFactorsSeverityChartProps {
  data: ContributingFactorsData[];
}

// Gradient from red to yellow through orange
const colors = ['rgb(30, 178, 224)',  'rgb(30, 117, 224)',  'rgb(30, 95, 224)',  'rgb(30, 62, 224)',  'rgb(36, 30, 224)',  'rgb(12, 23, 170)'];


export default function ContributingFactorsSeverityChart({ data }: ContributingFactorsSeverityChartProps) {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  // Group data by contributing factor for stacked bars
  const factorCategories = Array.from(new Set(data.map(item => item.FACTOR_CATEGORY || 'Unknown')));
  const vehicleCategories = Array.from(new Set(data.map(item => item.VEHICLE_CATEGORY || 'Unknown')));

  // Create data structure for stacked bar chart showing fatality rate
  // Convert percentage to per 1000 incidents for better visibility
  const chartData = factorCategories.map(factor => {
    const row: any = { factor };
    vehicleCategories.forEach(vehicle => {
      const match = data.find(
        d => d.FACTOR_CATEGORY === factor && d.VEHICLE_CATEGORY === vehicle
      );
      // Convert from percentage (0-100) to per 1000 (multiply by 10)
      // e.g., 0.5% = 5 per 1000 incidents
      row[vehicle] = match ? match.fatality_rate * 10 : 0;
    });
    return row;
  });

  // Sort by total fatality rate (sum across all vehicle types) descending
  chartData.sort((a, b) => {
    const totalA = vehicleCategories.reduce((sum, vehicle) => sum + (a[vehicle] || 0), 0);
    const totalB = vehicleCategories.reduce((sum, vehicle) => sum + (b[vehicle] || 0), 0);
    return totalB - totalA;
  });

  // Limit to top 8 factors for readability
  const displayData = chartData.slice(0, 8);

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={displayData} margin={{ top: 20, right: 30, left: 20, bottom: 100 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
        <XAxis
          dataKey="factor"
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '11px' }}
          angle={-45}
          textAnchor="end"
          height={120}
        />
        <YAxis
          stroke="rgba(255,255,255,0.5)"
          style={{ fontSize: '12px' }}
          domain={[0, 'auto']}
          label={{ value: 'Fatalities per 1000 Incidents', angle: -90, position: 'insideLeft', style: { fill: 'rgba(255,255,255,0.5)' } }}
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
          formatter={(value: number) => [`${value.toFixed(2)} per 1000`, 'Fatalities']}
        />
        <Legend 
          wrapperStyle={{ paddingTop: '20px', color: '#ffffff' }} 
          iconType="square"
        />
        {vehicleCategories.map((vehicle, index) => (
          <Bar 
            key={vehicle} 
            dataKey={vehicle} 
            stackId="a" 
            fill={colors[index % colors.length]} 
            name={vehicle}
            radius={index === vehicleCategories.length - 1 ? [8, 8, 0, 0] : [0, 0, 0, 0]}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

