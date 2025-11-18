import {
  ResponsiveContainer, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend
} from 'recharts';
import {
  ResponsiveContainer, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend
} from 'recharts';

interface ContributingFactorsData {
  FACTOR_CATEGORY?: string;
  VEHICLE_CATEGORY?: string;
  total_incidents: number;
  injury_rate: number;
  fatality_rate: number;
}

interface ContributingFactorsSeverityChartProps {
  data: ContributingFactorsData[];
}

const colors = [
  '#4CC9F0', '#4895EF', '#4361EE', '#3A0CA3',
  '#7209B7', '#B5179E', '#F72585', '#FF8FA3'
];

// Helper to shorten long names
const short = (name: string) =>
  name.length > 20 ? name.slice(0, 18) + "…" : name;
const colors = [
  '#4CC9F0', '#4895EF', '#4361EE', '#3A0CA3',
  '#7209B7', '#B5179E', '#F72585', '#FF8FA3'
];

// Helper to shorten long names
const short = (name: string) =>
  name.length > 20 ? name.slice(0, 18) + "…" : name;

export default function ContributingFactorsSeverityChart({ data }: ContributingFactorsSeverityChartProps) {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  // --- GROUP VEHICLE CATEGORIES ---
  const vehicleCounts: Record<string, number> = {};
  data.forEach(d => {
    const v = d.VEHICLE_CATEGORY || "Unknown";
    vehicleCounts[v] = (vehicleCounts[v] || 0) + 1;
  });

  const sortedVehicles = Object.entries(vehicleCounts)
    .sort((a, b) => b[1] - a[1])
    .map(v => v[0]);

  const mainVehicles = sortedVehicles.slice(0, 4); // Show top 4

  const groupedData = data.map(d => ({
    ...d,
    VEHICLE_GROUP: mainVehicles.includes(d.VEHICLE_CATEGORY || "")
      ? d.VEHICLE_CATEGORY
      : "Other Vehicles"
  }));

  const factors = Array.from(new Set(groupedData.map(d => d.FACTOR_CATEGORY)));
  const chartData = factors.map(factor => {
    const row: any = { factor: short(factor || "Unknown") };
    mainVehicles.concat("Other Vehicles").forEach(vehicle => {
      const match = groupedData
        .filter(d => d.FACTOR_CATEGORY === factor && d.VEHICLE_GROUP === vehicle);
      // average fatality rate * 10 for scaling
      const avg =
        match.length > 0
          ? (match.reduce((s, m) => s + m.fatality_rate, 0) / match.length) * 10
          : 0;
      row[vehicle] = avg;
    });

    return row;
  });

  return (
    <ResponsiveContainer width="100%" height={350}>
      <BarChart
        data={chartData}
        margin={{ top: 40, right: 40, left: 20, bottom: 100 }}
      >
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.15)" />
        <XAxis
          dataKey="factor"
          tick={{ fill: "#ccc", fontSize: 12 }}
          angle={-25}
          tick={{ fill: "#ccc", fontSize: 12 }}
          angle={-25}
          textAnchor="end"
        />
        <YAxis                    
          stroke="#ccc"
          tick={{ fill: "#ccc" }}
          label={{
          value: 'Fatalities per 1000 Incidents',
          angle: -90,
          position: 'insideLeft',
          dy: 70,
          fill: '#ccc',
          fontSize: 11
            }}
        /> 
        <Tooltip
          contentStyle={{
            backgroundColor: "rgba(30,30,30,0.9)",
            borderRadius: "8px",
            border: "1px solid rgba(255,255,255,0.1)",
            color: '#ffffff'
          }}
          labelStyle={{ color: '#fff' }}
          itemStyle={{ color: '#fff' }}
          formatter={(v: number) => [`${v.toFixed(2)}`, "Fatalities"]}
        />
        <Legend wrapperStyle={{ paddingTop: 30, color: '#ffffff' }} />
        {mainVehicles.concat("Other Vehicles").map((vehicle, i) => (
          <Bar
            key={vehicle}
            dataKey={vehicle}
            fill={colors[i % colors.length]}
            name={vehicle}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}
