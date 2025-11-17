interface InjurySeverityByAgeData {
  BOROUGH?: string;
  Borough?: string;
  borough?: string;
  AGE_GROUP?: string;
  AGE_GROUP_GROUP?: string;
  total_collisions: number;
  'NUMBER OF PERSONS INJURED'?: number;
  'NUMBER OF PERSONS KILLED'?: number;
}

interface InjurySeverityByAgeChartProps {
  data: InjurySeverityByAgeData[];
}

export default function InjurySeverityByAgeChart({ data }: InjurySeverityByAgeChartProps) {
  // Group by borough and age group
  const boroughAgeMap = new Map<string, Map<string, { injured: number; killed: number; collisions: number }>>();
  
  data.forEach((item) => {
    const borough = (item.BOROUGH || item.Borough || item.borough || 'Unknown').toUpperCase();
    const ageGroup = item.AGE_GROUP || item.AGE_GROUP_GROUP || 'Unknown';
    const injured = item['NUMBER OF PERSONS INJURED'] || 0;
    const killed = item['NUMBER OF PERSONS KILLED'] || 0;
    const collisions = item.total_collisions || 0;

    if (!boroughAgeMap.has(borough)) {
      boroughAgeMap.set(borough, new Map());
    }

    const ageMap = boroughAgeMap.get(borough)!;
    if (!ageMap.has(ageGroup)) {
      ageMap.set(ageGroup, { injured: 0, killed: 0, collisions: 0 });
    }

    const group = ageMap.get(ageGroup)!;
    group.injured += injured;
    group.killed += killed;
    group.collisions += collisions;
  });

  const ageOrder = ['Under 18', '18-29', '30-44', '45-59', '60-74', '75+'];
  const boroughOrder = ['BRONX', 'BROOKLYN', 'MANHATTAN', 'QUEENS', 'STATEN ISLAND'];

  // Filter and sort boroughs
  const availableBoroughs = Array.from(boroughAgeMap.keys())
    .filter(b => b !== 'UNKNOWN')
    .sort((a, b) => {
      const aIndex = boroughOrder.indexOf(a.toUpperCase());
      const bIndex = boroughOrder.indexOf(b.toUpperCase());
      return (aIndex === -1 ? 999 : aIndex) - (bIndex === -1 ? 999 : bIndex);
    });

  // Create heatmap data matrix
  const heatmapMatrix: Map<string, Map<string, number>> = new Map();
  let maxSeverityRate = 0;

  availableBoroughs.forEach((borough) => {
    const ageMap = boroughAgeMap.get(borough)!;
    const boroughMatrix = new Map<string, number>();
    
    ageOrder.forEach((ageGroup) => {
      const values = ageMap.get(ageGroup) || { injured: 0, killed: 0, collisions: 0 };
      const severityRate = values.collisions > 0 ? (values.killed / values.collisions) * 100 : 0;
      boroughMatrix.set(ageGroup, severityRate);
      
      if (severityRate > maxSeverityRate) {
        maxSeverityRate = severityRate;
      }
    });
    
    heatmapMatrix.set(borough, boroughMatrix);
  });

  if (heatmapMatrix.size === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  // Function to get color based on severity rate
  const getColor = (value: number, max: number): string => {
    if (max === 0) return '#404040';
    const ratio = value / max;
  
    if (ratio >= 0.8) return '#0a1d6c'; // Dark navy blue
    if (ratio >= 0.6) return '#143d9c'; // Deep blue
    if (ratio >= 0.4) return '#1d4ed8'; // Medium blue
    if (ratio >= 0.2) return '#60a5fa'; // Light sky blue
    if (ratio > 0) return '#93c5fd';    // Very light blue
    return '#525252'; // Dark gray for zero
  };
  

  const cellWidth = 80;
  const cellHeight = 35;
  const startX = 100;
  const startY = 50;
  const boroughLabelsWidth = 90;

  return (
    <div className="w-full h-[300px] flex flex-col items-center justify-center relative">
      <svg width="100%" height="100%" viewBox="0 0 600 300" className="max-h-[280px]">
        {/* Background */}
        <rect width="600" height="300" fill="transparent" />
        
        {/* Y-axis label (Age Groups) */}
        <text
          x="10"
          y="160"
          fill="rgba(255,255,255,0.9)"
          fontSize="11"
          fontWeight="600"
          transform="rotate(-90 10 160)"
          textAnchor="middle"
        >
          Age Groups
        </text>

        {/* Age group labels (Y-axis) */}
        {ageOrder.map((ageGroup, ageIndex) => (
          <text
            key={ageGroup}
            x={boroughLabelsWidth}
            y={startY + ageIndex * cellHeight + cellHeight / 2 + 5}
            fill="rgba(255,255,255,0.8)"
            fontSize="10"
            textAnchor="end"
            dominantBaseline="middle"
          >
            {ageGroup}
          </text>
        ))}

        {/* Borough labels (X-axis) */}
        {availableBoroughs.map((borough, boroughIndex) => (
          <text
            key={borough}
            x={startX + boroughIndex * cellWidth + cellWidth / 2}
            y={startY - 10}
            fill="rgba(255,255,255,0.8)"
            fontSize="10"
            textAnchor="middle"
            transform={`rotate(-45 ${startX + boroughIndex * cellWidth + cellWidth / 2} ${startY - 10})`}
          >
            {borough.charAt(0) + borough.slice(1).toLowerCase()}
          </text>
        ))}

        {/* Heatmap cells */}
        {ageOrder.map((ageGroup, ageIndex) => {
          return availableBoroughs.map((borough, boroughIndex) => {
            const severityRate = heatmapMatrix.get(borough)?.get(ageGroup) || 0;
            const color = getColor(severityRate, maxSeverityRate);
            const x = startX + boroughIndex * cellWidth;
            const y = startY + ageIndex * cellHeight;

            return (
              <g key={`${borough}-${ageGroup}`}>
                <rect
                  x={x}
                  y={y}
                  width={cellWidth - 2}
                  height={cellHeight - 2}
                  fill={color}
                  stroke="rgba(104, 192, 255, 0.1)"
                  strokeWidth="1"
                  className="cursor-pointer hover:opacity-80 transition-opacity"
                  data-borough={borough}
                  data-age={ageGroup}
                  data-rate={severityRate.toFixed(2)}
                />
                {severityRate > 0 && (
                  <text
                    x={x + cellWidth / 2}
                    y={y + cellHeight / 2}
                    fill={severityRate > maxSeverityRate * 0.5 ? '#ffffff' : 'rgba(255,255,255,0.9)'}
                    fontSize="9"
                    textAnchor="middle"
                    dominantBaseline="middle"
                    fontWeight="500"
                  >
                    {severityRate.toFixed(1)}%
                  </text>
                )}
              </g>
            );
          });
        })}

        {/* X-axis label */}
        <text
          x="350"
          y="285"
          fill="rgba(255,255,255,0.9)"
          fontSize="11"
          fontWeight="600"
          textAnchor="middle"
        >
          Boroughs
        </text>
      </svg>

      {/* Legend */}
      <div className="flex justify-center items-center gap-4 mt-2">
        <span className="text-xs text-neutral-400">Lower</span>
        <div className="flex gap-1">
          {['#525252', '#93c5fd', '#60a5fa', '#1d4ed8', '#143d9c', '#0a1d6c'].map((color, i) => (
            <div key={i} className="w-6 h-3 rounded" style={{ backgroundColor: color }} />
          ))}
        </div>
        <span className="text-xs text-neutral-400">Higher (Fatality Rate %)</span>
      </div>
    </div>
  );
}
