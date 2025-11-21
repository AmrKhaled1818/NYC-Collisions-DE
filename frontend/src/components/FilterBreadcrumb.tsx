import { useState, useEffect, useRef } from 'react';
import { Search, X, Tag, ChevronRight } from 'lucide-react';

interface Filter {
  key: string;
  label: string;
  value: string | number | string[];
}

interface FilterBreadcrumbProps {
  filters: Filter[];
  onRemoveFilter: (key: string) => void;
  onAddFilter: () => void;
  onAddFilterTag?: (filter: Filter) => void;
}

interface FilterOptions {
  [key: string]: string[] | { min: number; max: number; available: number[] };
}

const filterLabels: { [key: string]: string } = {
  borough: 'Borough',
  year: 'Year',
  vehicle_type: 'Vehicle Type',
  contributing_factor: 'Contributing Factor',
  injury_type: 'Injury Type',
  time_of_day: 'Time of Day',
  driver_gender: 'Driver Gender',
  vehicle_make: 'Vehicle Make',
  weather: 'Weather',
  traffic_control: 'Traffic Control'
};

export default function FilterBreadcrumb({ filters, onRemoveFilter, onAddFilter, onAddFilterTag }: FilterBreadcrumbProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [filterOptions, setFilterOptions] = useState<FilterOptions>({});
  const [selectedAttribute, setSelectedAttribute] = useState<string | null>(null);
  const [valueSuggestions, setValueSuggestions] = useState<string[]>([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [showAttributeTags, setShowAttributeTags] = useState(false);
  const searchInputRef = useRef<HTMLInputElement>(null);
  const suggestionsRef = useRef<HTMLDivElement>(null);

  // Fetch filter options on mount
  useEffect(() => {
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:5002';
    fetch(`${apiUrl}/api/filters/options`)
      .then(res => {
        if (!res.ok) {
          throw new Error(`HTTP error! status: ${res.status}`);
        }
        return res.json();
      })
      .then(data => {
        console.log('Filter options received:', data);
        setFilterOptions(data || {});
      })
      .catch(err => {
        console.error('Error fetching filter options:', err);
        const errorMsg = err.message?.includes('ECONNREFUSED') || err.message?.includes('socket hang up')
          ? 'Backend server is not running. Please start the backend on port 5002.'
          : err.message || 'Failed to connect to backend';
        console.error('Connection error:', errorMsg);
        // Set fallback empty options - at least structure is there
        setFilterOptions({});
      });
  }, []);

  // Standard filter attributes - always available
  const standardAttributes = ['borough', 'year', 'vehicle_type', 'contributing_factor', 
    'driver_gender', 'vehicle_make', 'weather', 'traffic_control', 'injury_type', 'time_of_day'];
  
  // Always show standard attributes - they should exist in the backend
  const availableAttributes = standardAttributes;

  // Update value suggestions when attribute is selected or query changes
  useEffect(() => {
    if (!selectedAttribute) {
      setValueSuggestions([]);
      return;
    }

    const options = filterOptions[selectedAttribute];
    if (!options) {
      setValueSuggestions([]);
      return;
    }

    const query = searchQuery.toLowerCase().trim();
    let suggestions: string[] = [];

    if (Array.isArray(options)) {
      suggestions = options.filter(option => 
        option.toLowerCase().includes(query)
      );
    } else if ('available' in options) {
      suggestions = options.available
        .map(year => year.toString())
        .filter(year => year.includes(query));
    }

    // Limit to 20 suggestions
    setValueSuggestions(suggestions.slice(0, 20));
  }, [selectedAttribute, searchQuery, filterOptions]);

  // Handle clicking outside to close suggestions
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        suggestionsRef.current &&
        !suggestionsRef.current.contains(event.target as Node) &&
        searchInputRef.current &&
        !searchInputRef.current.contains(event.target as Node)
      ) {
        setShowSuggestions(false);
        setShowAttributeTags(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleAttributeSelect = (attributeKey: string) => {
    setSelectedAttribute(attributeKey);
    setSearchQuery('');
    setShowAttributeTags(false);
    setShowSuggestions(true);
    // Focus on input after selection
    setTimeout(() => {
      searchInputRef.current?.focus();
    }, 50);
  };

  const handleValueSelect = (value: string) => {
    if (!selectedAttribute) return;

    const newFilter: Filter = {
      key: selectedAttribute,
      label: filterLabels[selectedAttribute] || selectedAttribute,
      value: value
    };
    
    if (onAddFilterTag) {
      onAddFilterTag(newFilter);
    } else {
      setTimeout(() => {
        onAddFilter();
      }, 100);
    }
    
    // Reset search
    setSearchQuery('');
    setSelectedAttribute(null);
    setShowSuggestions(false);
    setValueSuggestions([]);
  };

  const handleInputFocus = () => {
    if (!selectedAttribute) {
      // Show attribute tags when input is focused and no attribute selected
      setShowAttributeTags(true);
    } else {
      // Show value suggestions if attribute is selected
      setShowSuggestions(true);
    }
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setSearchQuery(value);
    
    if (selectedAttribute) {
      // If attribute is selected, show value suggestions
      setShowSuggestions(true);
    } else {
      // If no attribute selected, filter attribute tags
      setShowAttributeTags(true);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && selectedAttribute && valueSuggestions.length > 0) {
      handleValueSelect(valueSuggestions[0]);
    } else if (e.key === 'Escape') {
      if (selectedAttribute) {
        // Clear attribute selection
        setSelectedAttribute(null);
        setSearchQuery('');
        setValueSuggestions([]);
        setShowSuggestions(false);
        setShowAttributeTags(true);
      } else {
        setShowAttributeTags(false);
        setShowSuggestions(false);
      }
    } else if (e.key === 'Backspace' && !searchQuery && selectedAttribute) {
      // Clear attribute selection on backspace when input is empty
      setSelectedAttribute(null);
      setValueSuggestions([]);
      setShowSuggestions(false);
      setShowAttributeTags(true);
    }
  };

  const formatValue = (value: string | number | string[]): string => {
    if (Array.isArray(value)) {
      return value.join(', ');
    }
    return String(value);
  };

  // Filter attributes based on search query when no attribute is selected
  const filteredAttributes = availableAttributes.filter(key => {
    if (!searchQuery.trim()) return true;
    const query = searchQuery.toLowerCase();
    const label = filterLabels[key] || key;
    return key.toLowerCase().includes(query) || label.toLowerCase().includes(query);
  });

  return (
    <div className="sticky top-20 z-40 backdrop-blur-xl bg-black/20 border-b border-white/5">
      <div className="container mx-auto px-6 py-4">
        <div className="flex items-center gap-4 flex-wrap">
          {/* Search Bar */}
          <div className="flex-1 relative min-w-[300px]">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-neutral-400" />
              <div className="flex items-center">
                {selectedAttribute && (
                  <div className="flex items-center gap-2 px-3 py-2.5 rounded-l-lg bg-white/15 backdrop-blur-md border-l border-y border-white/20">
                    <Tag className="w-4 h-4 text-white" />
                    <span className="text-sm text-white font-medium">{filterLabels[selectedAttribute] || selectedAttribute}</span>
                    <ChevronRight className="w-4 h-4 text-neutral-400" />
                  </div>
                )}
                <input
                  ref={searchInputRef}
                  type="text"
                  value={searchQuery}
                  onChange={handleInputChange}
                  onFocus={handleInputFocus}
                  onKeyDown={handleKeyDown}
                  placeholder={selectedAttribute 
                    ? `Enter ${filterLabels[selectedAttribute] || selectedAttribute} value...`
                    : "Select an attribute to filter by (e.g., Borough, Year, Vehicle Type)"
                  }
                  className={`${selectedAttribute ? 'rounded-r-lg border-l-0' : 'rounded-lg'} w-full pl-10 pr-4 py-2.5 bg-white/10 backdrop-blur-md border border-white/20 text-white placeholder-neutral-400 focus:outline-none focus:ring-2 focus:ring-white/30 focus:border-white/30 transition-all`}
                />
              </div>
            </div>

            {/* Attribute Tags Dropdown */}
            {showAttributeTags && !selectedAttribute && (
              <div
                ref={suggestionsRef}
                className="absolute top-full left-0 right-0 mt-2 bg-black/95 backdrop-blur-xl border border-white/20 rounded-lg shadow-2xl z-50 p-3"
              >
                <div className="text-xs text-neutral-400 mb-2 px-2">Select an attribute:</div>
                <div className="flex flex-wrap gap-2">
                  {filteredAttributes.map((key) => (
                    <button
                      key={key}
                      onClick={() => handleAttributeSelect(key)}
                      className="flex items-center gap-2 px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 border border-white/20 text-white transition-all duration-200 hover:border-white/30 hover:scale-105"
                    >
                      <Tag className="w-3 h-3 text-neutral-400" />
                      <span className="text-sm">{filterLabels[key] || key}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Value Suggestions Dropdown */}
            {showSuggestions && selectedAttribute && valueSuggestions.length > 0 && (
              <div
                ref={suggestionsRef}
                className="absolute top-full left-0 right-0 mt-2 bg-black/95 backdrop-blur-xl border border-white/20 rounded-lg shadow-2xl z-50 max-h-64 overflow-y-auto"
              >
                {valueSuggestions.map((value, index) => (
                  <button
                    key={`${selectedAttribute}-${value}-${index}`}
                    onClick={() => handleValueSelect(value)}
                    className="w-full px-4 py-2.5 text-left hover:bg-white/10 transition-colors border-b border-white/5 last:border-b-0 flex items-center gap-3"
                  >
                    <span className="text-sm text-white">{value}</span>
                  </button>
                ))}
              </div>
            )}

            {/* No results message */}
            {showSuggestions && selectedAttribute && valueSuggestions.length === 0 && searchQuery.trim() && (
              <div
                ref={suggestionsRef}
                className="absolute top-full left-0 right-0 mt-2 bg-black/95 backdrop-blur-xl border border-white/20 rounded-lg shadow-2xl z-50 p-4 text-center"
              >
                <span className="text-sm text-neutral-400">No values found matching "{searchQuery}"</span>
              </div>
            )}
          </div>

          {/* Active Filter Breadcrumbs */}
          {filters.length > 0 && (
            <div className="flex items-center gap-2 flex-wrap">
              {filters.map((filter) => (
                <div
                  key={filter.key}
                  className="group flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white/10 backdrop-blur-md border border-white/20 transition-all hover:bg-white/15"
                >
                  <Tag className="w-3 h-3 text-neutral-400" />
                  <span className="text-xs text-neutral-400">{filter.label}:</span>
                  <span className="text-sm text-white">{formatValue(filter.value)}</span>
                  <button
                    onClick={() => onRemoveFilter(filter.key)}
                    className="ml-1 p-0.5 rounded hover:bg-white/20 transition-colors"
                  >
                    <X className="w-3 h-3 text-neutral-400 group-hover:text-white" />
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Empty State */}
          {filters.length === 0 && !selectedAttribute && searchQuery === '' && !showAttributeTags && (
            <span className="text-sm text-neutral-500">No filters applied</span>
          )}
        </div>
      </div>
    </div>
  );
}
