import { useState } from 'react';
import Navbar from './components/Navbar';
import FilterBreadcrumb from './components/FilterBreadcrumb';
import DashboardCarousel from './components/DashboardCarousel';

interface Filter {
  key: string;
  label: string;
  value: string | number | string[];
}

function App() {
  const [activeCategory, setActiveCategory] = useState('research');
  const [filters, setFilters] = useState<Filter[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);

  const handleCategoryChange = (category: string) => {
    setActiveCategory(category);
  };

  const handleRemoveFilter = (key: string) => {
    setFilters((prev) => prev.filter((filter) => filter.key !== key));
    // Trigger refresh when filter is removed
    setRefreshKey((prev) => prev + 1);
  };

  const handleAddFilter = (filter: Filter) => {
    setFilters((prev) => {
      // Check if filter already exists
      const existingIndex = prev.findIndex((f) => f.key === filter.key);
      if (existingIndex >= 0) {
        // Update existing filter
        const updated = [...prev];
        updated[existingIndex] = filter;
        return updated;
      }
      // Add new filter
      return [...prev, filter];
    });
    // Trigger refresh when filter is added
    setRefreshKey((prev) => prev + 1);
  };

  const handleGenerateReport = () => {
    // Trigger data refresh by updating refreshKey
    // This will cause DashboardCarousel to reload data with current filters
    setRefreshKey((prev) => prev + 1);
  };

  // Convert filters array to API format
  const filtersObject: Record<string, any> = {};
  filters.forEach((filter) => {
    filtersObject[filter.key] = filter.value;
  });

  return (
    <div className="min-h-screen bg-gradient-to-br from-neutral-950 via-neutral-900 to-neutral-950">
      <Navbar activeCategory={activeCategory} onCategoryChange={handleCategoryChange} />
      <FilterBreadcrumb
        filters={filters}
        onRemoveFilter={handleRemoveFilter}
        onAddFilter={handleGenerateReport}
        onAddFilterTag={handleAddFilter}
      />
      <main className="container mx-auto px-6 py-8 pb-16 min-h-screen">
        <DashboardCarousel category={activeCategory} filters={filtersObject} refreshKey={refreshKey} />
      </main>
    </div>
  );
}

export default App;

