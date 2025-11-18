import { useEffect } from 'react';
import { MapContainer, TileLayer, GeoJSON, useMap } from 'react-leaflet';
import L from 'leaflet';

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

// NYC Borough GeoJSON data (simplified coordinates)
const nycBoroughsGeoJSON = {
  type: 'FeatureCollection',
  features: [
    {
      type: 'Feature',
      properties: { name: 'Manhattan', borough: 'MANHATTAN' },
      geometry: {
        type: 'Polygon',
        coordinates: [[
          [-74.0479, 40.6829],
          [-73.9389, 40.6829],
          [-73.9389, 40.8820],
          [-74.0479, 40.8820],
          [-74.0479, 40.6829]
        ]]
      }
    },
    {
      type: 'Feature',
      properties: { name: 'Brooklyn', borough: 'BROOKLYN' },
      geometry: {
        type: 'Polygon',
        coordinates: [[
          [-74.0421, 40.5707],
          [-73.8334, 40.5707],
          [-73.8334, 40.7394],
          [-74.0421, 40.7394],
          [-74.0421, 40.5707]
        ]]
      }
    },
    {
      type: 'Feature',
      properties: { name: 'Queens', borough: 'QUEENS' },
      geometry: {
        type: 'Polygon',
        coordinates: [[
          [-73.9626, 40.5431],
          [-73.7004, 40.5431],
          [-73.7004, 40.8006],
          [-73.9626, 40.8006],
          [-73.9626, 40.5431]
        ]]
      }
    },
    {
      type: 'Feature',
      properties: { name: 'Bronx', borough: 'BRONX' },
      geometry: {
        type: 'Polygon',
        coordinates: [[
          [-73.9339, 40.7855],
          [-73.7658, 40.7855],
          [-73.7658, 40.9176],
          [-73.9339, 40.9176],
          [-73.9339, 40.7855]
        ]]
      }
    },
    {
      type: 'Feature',
      properties: { name: 'Staten Island', borough: 'STATEN ISLAND' },
      geometry: {
        type: 'Polygon',
        coordinates: [[
          [-74.2572, 40.4774],
          [-74.0421, 40.4774],
          [-74.0421, 40.6515],
          [-74.2572, 40.6515],
          [-74.2572, 40.4774]
        ]]
      }
    }
  ]
};

// Component to adjust map bounds
function MapBounds({ bounds }: { bounds: [[number, number], [number, number]] }) {
  const map = useMap();

  useEffect(() => {
    if (map) {
      map.fitBounds(bounds, { padding: [20, 20] });
    }
  }, [map, bounds]);

  return <></>;
}

// Component to style GeoJSON features
function BoroughGeoJSON({ data, boroughMap, maxCollisions }: { data: any; boroughMap: Map<string, number>; maxCollisions: number }) {
  const getColor = (collisions: number, max: number): string => {
    if (max === 0) return '#404040';
    const ratio = collisions / max;
    if (ratio >= 0.8) return '#ef4444';
    if (ratio >= 0.6) return '#f97316';
    if (ratio >= 0.4) return '#fb923c';
    if (ratio >= 0.2) return '#fdba74';
    if (ratio > 0) return '#fcd34d';
    return '#525252';
  };

  const style = (feature: any) => {
    const borough = feature.properties.borough;
    const collisions = boroughMap.get(borough) || 0;
    return {
      fillColor: getColor(collisions, maxCollisions),
      weight: 2,
      opacity: 1,
      color: 'rgba(255,255,255,0.3)',
      dashArray: '',
      fillOpacity: 0.7
    };
  };

  const onEachFeature = (feature: any, layer: L.Layer) => {
    const borough = feature.properties.borough;
    const collisions = boroughMap.get(borough) || 0;
    const boroughName = feature.properties.name;
    
    layer.bindTooltip(
      `<div style="color: white; font-weight: 600;">${boroughName}</div>
       <div style="color: white;">Collisions: ${collisions.toLocaleString()}</div>`,
      { 
        permanent: false, 
        direction: 'top',
        className: 'custom-tooltip'
      }
    );
  };

  return <GeoJSON data={data} style={style} onEachFeature={onEachFeature} />;
}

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

  processedData.forEach((item) => {
    boroughMap.set(item.borough, item.collisions);
    if (item.collisions > maxCollisions) {
      maxCollisions = item.collisions;
    }
  });

  if (processedData.length === 0) {
    return (
      <div className="flex items-center justify-center h-[300px] text-neutral-400">
        No data available
      </div>
    );
  }

  return (
    <div className="w-full h-[300px] flex flex-col relative">
      <MapContainer
        center={[40.7128, -73.9352]}
        zoom={10}
        style={{ height: '100%', width: '100%', borderRadius: '8px', zIndex: 1 }}
        zoomControl={true}
        attributionControl={false}
        key="nyc-map"
      >
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
        />
        <MapBounds bounds={[[40.4774, -74.2572], [40.9176, -73.7004]]} />
        <BoroughGeoJSON 
          data={nycBoroughsGeoJSON as any} 
          boroughMap={boroughMap}
          maxCollisions={maxCollisions}
        />
      </MapContainer>
      
      {/* Legend */}
      <div className="absolute bottom-2 left-2 bg-black/80 backdrop-blur-md border border-white/20 rounded-lg px-3 py-2 z-10">
        <div className="text-xs text-white mb-1 font-medium">Collisions</div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-neutral-400">Lower</span>
          <div className="flex gap-1">
            {['rgb(30, 178, 224)',  'rgb(30, 117, 224)',  'rgb(30, 95, 224)',  'rgb(30, 62, 224)',  'rgb(36, 30, 224)',  'rgb(30, 43, 224)'].map((color, i) => (
              <div key={i} className="w-5 h-3 rounded" style={{ backgroundColor: color }} />
            ))}
          </div>
          <span className="text-xs text-neutral-400">Higher</span>
        </div>
      </div>

      <style>{`
        .leaflet-container {
          background: #171717 !important;
        }
        .leaflet-tooltip.custom-tooltip {
          background: rgba(0,0,0,0.9) !important;
          border: 1px solid rgba(255,255,255,0.2) !important;
          border-radius: 8px !important;
          color: white !important;
          padding: 8px !important;
        }
        .leaflet-tooltip-top:before {
          border-top-color: rgba(255,255,255,0.2) !important;
        }
      `}</style>
    </div>
  );
}
