import { useState, useEffect, useRef } from 'react';

interface StreamMessage {
  type: 'start' | 'progress' | 'data' | 'complete' | 'error';
  message?: string;
  total?: number;
  loaded?: number;
  chunk?: any[];
  offset?: number;
}

interface UseStreamingDataOptions {
  endpoint: string;
  filters: Record<string, any>;
  enabled?: boolean;
}

export function useStreamingData({ endpoint, filters, enabled = true }: UseStreamingDataOptions) {
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState({ loaded: 0, total: 0 });
  const eventSourceRef = useRef<EventSource | null>(null);
  const accumulatedDataRef = useRef<any[]>([]);

  useEffect(() => {
    if (!enabled) return;

    // Cleanup previous connection
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }

    setLoading(true);
    setError(null);
    setProgress({ loaded: 0, total: 0 });
    accumulatedDataRef.current = [];

    // Use EventSource for SSE (Note: EventSource doesn't support POST, so we'll use fetch with ReadableStream)
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:5002';
    const streamUrl = `${apiUrl}/api/research/stream/${endpoint}`;

    // Use fetch with streaming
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

        if (!reader) {
          throw new Error('No response body');
        }

        const readStream = () => {
          reader.read().then(({ done, value }) => {
            if (done) {
              setLoading(false);
              return;
            }

            const chunk = decoder.decode(value, { stream: true });
            const lines = chunk.split('\n');

            for (const line of lines) {
              if (line.startsWith('data: ')) {
                try {
                  const message: StreamMessage = JSON.parse(line.slice(6));

                  switch (message.type) {
                    case 'start':
                      setLoading(true);
                      break;

                    case 'progress':
                      if (message.total !== undefined && message.loaded !== undefined) {
                        setProgress({ loaded: message.loaded, total: message.total });
                      }
                      break;

                    case 'data':
                      if (message.chunk) {
                        // Accumulate data chunks
                        accumulatedDataRef.current = [
                          ...accumulatedDataRef.current,
                          ...message.chunk,
                        ];
                        setData([...accumulatedDataRef.current]);
                      }
                      break;

                    case 'complete':
                      setLoading(false);
                      setProgress({ loaded: message.total || 0, total: message.total || 0 });
                      break;

                    case 'error':
                      setError(message.message || 'Unknown error');
                      setLoading(false);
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
        setError(err.message);
        setLoading(false);
      });

    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, [endpoint, JSON.stringify(filters), enabled]);

  return { data, loading, error, progress };
}

