import { ResponsiveContainer, ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, Cell } from 'recharts';

interface BoroughData {
  BOROUGH?: string;
  Borough?: string;
  borough?: string;
  total_collisions: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
  collision_rate?: number;
}

interface BoroughLocationsChartProps {
  data: BoroughData[];
}

const boroughNames: { [key: string]: string } = {
  'MANHATTAN': 'Manhattan',
  'BROOKLYN': 'Brooklyn',
  'QUEENS': 'Queens',
  'BRONX': 'Bronx',
  'STATEN ISLAND': 'Staten Island'
};

// Borough positions (approximate NYC layout)
const boroughPositions: { [key: string]: { x: number; y: number } } = {
  'MANHATTAN': { x: 45, y: 45 },
  'BROOKLYN': { x: 55, y: 60 },
  'QUEENS': { x: 70, y: 50 },
  'BRONX': { x: 50, y: 25 },
  'STATEN ISLAND': { x: 25, y: 70 }
};

// Smooth gradient color interpolation
const getColor = (ratio: number): string => {
  if (ratio <= 0) return '#525252';
  
  // Blue gradient colors
  const colors = [
    { r: 30, g: 178, b: 224 },   // Lightest blue
    { r: 30, g: 117, b: 224 },   // Light blue
    { r: 30, g: 95, b: 224 },    // Medium blue
    { r: 30, g: 62, b: 224 },    // Medium-dark blue
    { r: 36, g: 30, b: 224 },    // Dark blue
    { r: 12, g: 23, b: 170 }     // Darkest blue
  ];
  
  // Interpolate between colors for smooth gradient
  const segment = ratio * (colors.length - 1);
  const index = Math.floor(segment);
  const t = segment - index;
  
  if (index >= colors.length - 1) {
    return `rgb(${colors[colors.length - 1].r}, ${colors[colors.length - 1].g}, ${colors[colors.length - 1].b})`;
  }
  
  const c1 = colors[index];
  const c2 = colors[index + 1];
  
  const r = Math.round(c1.r + (c2.r - c1.r) * t);
  const g = Math.round(c1.g + (c2.g - c1.g) * t);
  const b = Math.round(c1.b + (c2.b - c1.b) * t);
  
  return `rgb(${r}, ${g}, ${b})`;
};

export default function BoroughLocationsChart({ data }: BoroughLocationsChartProps) {
  const processedData = data
    .map((item) => {
      const borough = (item.BOROUGH || item.Borough || item.borough || 'Unknown').toUpperCase();
      return {
        borough,
        collisions: item.total_collisions || 0,
        injuries: item['NUMBER OF PERSONS INJURED'] || 0,
      };
    })
    .filter((item) => item.borough && item.borough !== 'UNKNOWN');

  // Create a map of borough to collision count
  const boroughMap = new Map<string, number>();
  let maxCollisions = 0;
  let minCollisions = Infinity;

  processedData.forEach((item) => {
    boroughMap.set(item.borough, item.collisions);
    if (item.collisions > maxCollisions) {
      maxCollisions = item.collisions;
    }
    if (item.collisions < minCollisions) {
      minCollisions = item.collisions;
    }
  });

  if (processedData.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  // Prepare bubble chart data
  const bubbleData = Array.from(boroughMap.entries()).map(([borough, collisions]) => {
    const position = boroughPositions[borough] || { x: 50, y: 50 };
    const ratio = maxCollisions > 0 ? collisions / maxCollisions : 0;
    // Scale bubble size (radius) between 30 and 120 based on collision count
    const size = minCollisions === maxCollisions 
      ? 60 
      : 30 + ((collisions - minCollisions) / (maxCollisions - minCollisions)) * 90;
    
    return {
      name: boroughNames[borough] || borough,
      borough,
      x: position.x,
      y: position.y,
      z: collisions,
      size,
      color: getColor(ratio),
      ratio
    };
  });

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-black/95 backdrop-blur-xl border border-white/30 rounded-lg px-4 py-2.5 text-white shadow-2xl">
          <p className="font-semibold text-sm mb-1">{data.name}</p>
          <p className="text-xs text-neutral-300">Collisions: {data.z.toLocaleString()}</p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="w-full h-[300px] flex flex-col relative rounded-2xl bg-gradient-to-br from-neutral-900 via-neutral-950 to-neutral-900">
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
          <XAxis 
            type="number" 
            dataKey="x" 
            domain={[0, 100]}
            hide={true}
            stroke="rgba(255,255,255,0.5)"
          />
          <YAxis 
            type="number" 
            dataKey="y" 
            domain={[0, 100]}
            hide={true}
            stroke="rgba(255,255,255,0.5)"
          />
          <Tooltip content={<CustomTooltip />} />
          <Scatter 
            name="Boroughs" 
            data={bubbleData} 
            fill="#8884d8"
            shape={(props: any) => {
              const { cx, cy, payload } = props;
              return (
                <circle
                  cx={cx}
                  cy={cy}
                  r={payload.size / 2}
                  fill={payload.color}
                  fillOpacity="0.8"
                  stroke="rgba(255,255,255,0.4)"
                  strokeWidth="2"
                  className="transition-all duration-200 hover:fill-opacity-90 hover:stroke-white hover:stroke-width-3 cursor-pointer"
                />
              );
            }}
          >
            {bubbleData.map((entry, index) => (
              <Cell 
                key={`cell-${index}`} 
                fill={entry.color}
              />
            ))}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>

      {/* Borough labels */}
      <div className="absolute inset-0 pointer-events-none">
        {bubbleData.map((entry) => (
          <div
            key={entry.borough}
            className="absolute text-white text-xs font-medium"
            style={{
              left: `${entry.x}%`,
              top: `${entry.y}%`,
              transform: 'translate(-50%, -50%)',
              textShadow: '0 1px 2px rgba(0,0,0,0.8)',
              marginTop: `${entry.size / 2 + 10}px`
            }}
          >
            {entry.name}
          </div>
        ))}
      </div>

      {/* Legend */}
      <div className="absolute bottom-3 left-3 bg-black/80 backdrop-blur-xl border border-white/20 rounded-lg px-4 py-2.5 z-10 shadow-lg">
        <div className="text-xs text-white mb-2.5 font-medium">Collisions</div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-neutral-400 font-medium">Lower</span>
          <div className="flex gap-0.5">
            {['rgb(30, 178, 224)', 'rgb(30, 117, 224)', 'rgb(30, 95, 224)', 'rgb(30, 62, 224)', 'rgb(36, 30, 224)', 'rgb(12, 23, 170)'].map((color, i) => (
              <div 
                key={i} 
                className="h-3 rounded-sm transition-all duration-200 hover:scale-110" 
                style={{ 
                  backgroundColor: color,
                  width: '18px'
                }} 
              />
            ))}
          </div>
          <span className="text-xs text-neutral-400 font-medium">Higher Collisions</span>
        </div>
      </div>
    </div>
  );
}
