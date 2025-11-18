import { useState, useEffect, useMemo } from 'react';
import Carousel3D from './Carousel3D';
import PageLayout from './PageLayout';
import DayOfWeekChart from './charts/DayOfWeekChart';
import SeverityOverYearsChart from './charts/SeverityOverYearsChart';
import TrafficControlDevicesChart from './charts/TrafficControlDevicesChart';
import ContributingFactorsSeverityChart from './charts/ContributingFactorsSeverityChart';
import TimeOfDayChart from './charts/TimeOfDayChart';
import BoroughLocationsChart from './charts/BoroughLocationsChart';
import DriverGenderChart from './charts/DriverGenderChart';
import VehicleMakesChart from './charts/VehicleMakesChart';
import InjurySeverityByAgeChart from './charts/InjurySeverityByAgeChart';
import VehiclePositionsRolesChart from './charts/VehiclePositionsRolesChart';

interface DashboardCarouselProps {
  category: string;
  filters: Record<string, any>;
  refreshKey?: number;
}

const API_BASE = '/api/research';

export default function DashboardCarousel({ category, filters, refreshKey = 0 }: DashboardCarouselProps) {
  const [data, setData] = useState<Record<string, any>>({});
  const [loading, setLoading] = useState<Record<string, boolean>>({});
  const [error, setError] = useState<Record<string, string>>({});

  const endpoints = useMemo(() => {
    if (category !== 'research') return [];
    return [
      'day-of-week',
      'severity-over-years',
      'traffic-control-devices',
      'contributing-factors',
      'time-of-day',
      'borough-locations',
      'driver-gender',
      'vehicle-makes',
      'injury-severity-by-age',
      'vehicle-positions-roles',
    ];
  }, [category]);

  useEffect(() => {
    if (category !== 'research') return;

    // Use streaming for better performance and live updates
    const useStreaming = true; // Toggle to use streaming or regular fetch

    endpoints.forEach((endpoint) => {
      setLoading((prev) => ({ ...prev, [endpoint]: true }));
      setError((prev) => ({ ...prev, [endpoint]: '' }));

      if (useStreaming) {
        // Use streaming endpoint
        const streamUrl = `${API_BASE}/stream/${endpoint}`;
        
        fetch(streamUrl, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ filters }),
        })
          .then((response) => {
            if (!response.ok) {
              throw new Error(`HTTP error! status: ${response.status}`);
            }

            const reader = response.body?.getReader();
            const decoder = new TextDecoder();
            let accumulatedData: any[] = [];

            if (!reader) {
              throw new Error('No response body');
            }

            const readStream = () => {
              reader.read().then(({ done, value }) => {
                if (done) {
                  setLoading((prev) => ({ ...prev, [endpoint]: false }));
                  return;
                }

                const chunk = decoder.decode(value, { stream: true });
                const lines = chunk.split('\n');

                for (const line of lines) {
                  if (line.startsWith('data: ')) {
                    try {
                      const message = JSON.parse(line.slice(6));

                      switch (message.type) {
                        case 'data':
                          if (message.chunk) {
                            // Handle both array chunks and object chunks (e.g., { vehicle_positions: [...] })
                            if (Array.isArray(message.chunk)) {
                              accumulatedData = [...accumulatedData, ...message.chunk];
                              setData((prev) => ({ ...prev, [endpoint]: accumulatedData }));
                            } else if (typeof message.chunk === 'object') {
                              // For structured data (e.g., { vehicle_positions: [...] }), use the object directly
                              setData((prev) => ({ ...prev, [endpoint]: message.chunk }));
                            }
                          }
                          break;

                        case 'complete':
                          setLoading((prev) => ({ ...prev, [endpoint]: false }));
                          break;

                        case 'error':
                          setError((prev) => ({ ...prev, [endpoint]: message.message || 'Unknown error' }));
                          setLoading((prev) => ({ ...prev, [endpoint]: false }));
                          break;
                      }
                    } catch (e) {
                      console.error('Error parsing SSE message:', e);
                    }
                  }
                }

                readStream();
              });
            };

            readStream();
          })
          .catch((err) => {
            setError((prev) => ({ ...prev, [endpoint]: err.message }));
            setLoading((prev) => ({ ...prev, [endpoint]: false }));
          });
      } else {
        // Fallback to regular fetch
        fetch(`${API_BASE}/${endpoint}`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ filters }),
        })
          .then((res) => res.json())
          .then((result) => {
            if (result.success) {
              setData((prev) => ({ ...prev, [endpoint]: result.data || result }));
              setError((prev) => ({ ...prev, [endpoint]: '' }));
            } else {
              setError((prev) => ({ ...prev, [endpoint]: result.message || 'Failed to load data' }));
              setData((prev) => ({ ...prev, [endpoint]: [] }));
            }
          })
          .catch((err) => {
            setError((prev) => ({ ...prev, [endpoint]: err.message }));
          })
          .finally(() => {
            setLoading((prev) => ({ ...prev, [endpoint]: false }));
          });
      }
    });
  }, [category, filters, endpoints, refreshKey]);

  const pages = useMemo(() => {
    if (category !== 'research') {
      return [];
    }

    // Page 1: Hamza's and Amr's questions (4 charts)
    const page1 = (
      <PageLayout
        pageTitle="Collision Frequency & Severity Analysis"
        pageDescription="Understanding collision patterns across time periods and environmental factors"
        charts={[
          {
            title: 'Collisions by Day of Week',
            description: 'Hamza: How does the frequency and severity of motor vehicle collisions vary across different days of the week in NYC?',
            chart: loading['day-of-week'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['day-of-week'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['day-of-week']}</div>
            ) : (
              <DayOfWeekChart data={data['day-of-week'] || []} />
            ),
          },
          {
            title: 'Severity Trends Over Years',
            description: 'Hamza: How has the severity of motor vehicle collisions (injuries and fatalities) changed over the years in NYC?',
            chart: loading['severity-over-years'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['severity-over-years'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['severity-over-years']}</div>
            ) : (
              <SeverityOverYearsChart data={data['severity-over-years'] || []} />
            ),
          },
          {
            title: 'Traffic Control Devices Impact',
            description: 'Amr: How do traffic control devices (traffic signals, stop signs, pavement markings) impact collision outcomes?',
            chart: loading['traffic-control-devices'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['traffic-control-devices'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['traffic-control-devices']}</div>
            ) : (
              <TrafficControlDevicesChart data={data['traffic-control-devices'] || []} />
            ),
          },
          {
            title: 'Contributing Factors & Severity',
            description: 'Amr: How do contributing factors (driver inattention, following too closely, failure to yield, etc.) relate to collision severity across different vehicle types?',
            chart: loading['contributing-factors'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['contributing-factors'] ? (
              <div className="flex flex-col items-center justify-center h-[300px] text-center px-6">
                <p className="text-red-400 mb-2 font-medium">Data Not Available</p>
                <p className="text-neutral-400 text-sm max-w-md">{error['contributing-factors']}</p>
              </div>
            ) : (
              <ContributingFactorsSeverityChart data={data['contributing-factors'] || []} />
            ),
          },
        ]}
      />
    );

    // Page 2: Eyad Hussein's and Aly Hussam's questions (4 charts)
    const page2 = (
      <PageLayout
        pageTitle="Temporal & Demographic Analysis"
        pageDescription="Exploring time patterns and demographic factors in collision data"
        charts={[
          {
            title: 'Time of Day Patterns',
            description: 'Eyad Hussein: Does the time of day (morning, afternoon, night) significantly affect the frequency or severity of collisions in NYC?',
            chart: loading['time-of-day'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['time-of-day'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['time-of-day']}</div>
            ) : (
              <TimeOfDayChart data={data['time-of-day'] || []} />
            ),
          },
          {
            title: 'Collisions by Borough',
            description: 'Eyad Hussein: Are collisions more likely to occur in certain boroughs or locations within NYC?',
            chart: loading['borough-locations'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['borough-locations'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['borough-locations']}</div>
            ) : (
              <BoroughLocationsChart data={data['borough-locations'] || []} />
            ),
          },
          {
            title: 'Driver Gender Analysis',
            description: 'Aly Hussam: Is there a significant difference in the number of collision records between male and female drivers in NYC?',
            chart: loading['driver-gender'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['driver-gender'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['driver-gender']}</div>
            ) : (
              <DriverGenderChart data={data['driver-gender'] || []} />
            ),
          },
          {
            title: 'Vehicle Makes in Collisions',
            description: 'Aly Hussam: Is there a particular vehicle make that is more frequently involved in motor vehicle collisions in NYC than others?',
            chart: loading['vehicle-makes'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['vehicle-makes'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['vehicle-makes']}</div>
            ) : (
              <VehicleMakesChart data={data['vehicle-makes'] || []} />
            ),
          },
        ]}
      />
    );

    // Page 3: Eyad Ibrahim's questions (2 charts)
    const page3 = (
      <PageLayout
        pageTitle="Injury Severity & Vehicle Position Analysis"
        pageDescription="Deep dive into injury patterns by demographics and vehicle characteristics"
        charts={[
          {
            title: 'Injury Severity by Age Group',
            description: 'Eyad Ibrahim: How does injury severity vary by age group across different boroughs, and which age groups are at highest risk?',
            chart: loading['injury-severity-by-age'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['injury-severity-by-age'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['injury-severity-by-age']}</div>
            ) : (
              <InjurySeverityByAgeChart data={data['injury-severity-by-age'] || []} />
            ),
          },
          {
            title: 'Vehicle Positions',
            description: 'Eyad Ibrahim: What vehicle positions are most associated with severe or fatal injuries?',
            chart: loading['vehicle-positions-roles'] ? (
              <div className="flex items-center justify-center h-[300px] text-neutral-400">Loading...</div>
            ) : error['vehicle-positions-roles'] ? (
              <div className="flex items-center justify-center h-[300px] text-red-400">{error['vehicle-positions-roles']}</div>
            ) : (
              <VehiclePositionsRolesChart data={data['vehicle-positions-roles'] || {}} />
            ),
          },
        ]}
      />
    );

    return [page1, page2, page3];
  }, [category, data, loading, error]);

  if (category !== 'research') {
    return (
      <div className="flex items-center justify-center min-h-[60vh] text-neutral-400">
        Select a category from the navbar to view charts
      </div>
    );
  }

  return <Carousel3D pages={pages} />;
  
}

