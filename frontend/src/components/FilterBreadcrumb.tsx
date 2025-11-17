import { Filter, FileText, X } from 'lucide-react';

interface Filter {
  key: string;
  label: string;
  value: string | number | string[];
}

interface FilterBreadcrumbProps {
  filters: Filter[];
  onRemoveFilter: (key: string) => void;
  onAddFilter: () => void;
}

export default function FilterBreadcrumb({ filters, onRemoveFilter, onAddFilter }: FilterBreadcrumbProps) {
  const formatValue = (value: string | number | string[]): string => {
    if (Array.isArray(value)) {
      return value.join(', ');
    }
    return String(value);
  };

  return (
    <div className="sticky top-20 z-40 backdrop-blur-xl bg-black/20 border-b border-white/5">
      <div className="container mx-auto px-6 py-4">
        <div className="flex items-center gap-4">
          {/* Filter Label */}
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-neutral-400" />
            <span className="text-sm text-neutral-400">Active Filters:</span>
          </div>

          {/* Filter Pills */}
          <div className="flex items-center gap-2 flex-wrap flex-1">
            {filters.length === 0 ? (
              <span className="text-sm text-neutral-500">No filters applied</span>
            ) : (
              filters.map((filter) => (
                <div
                  key={filter.key}
                  className="group flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white/10 backdrop-blur-md border border-white/20 transition-all hover:bg-white/15"
                >
                  <span className="text-xs text-neutral-400">{filter.label}:</span>
                  <span className="text-sm text-white">{formatValue(filter.value)}</span>
                  <button
                    onClick={() => onRemoveFilter(filter.key)}
                    className="ml-1 p-0.5 rounded hover:bg-white/20 transition-colors"
                  >
                    <X className="w-3 h-3 text-neutral-400 group-hover:text-white" />
                  </button>
                </div>
              ))
            )}
          </div>

          {/* Generate Report Button */}
          <button
            onClick={onAddFilter}
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-white/20 to-white/10 backdrop-blur-md border border-white/30 text-white transition-all duration-300 whitespace-nowrap hover:from-white/30 hover:to-white/20 hover:shadow-lg hover:shadow-white/20"
          >
            <FileText className="w-4 h-4" />
            <span className="text-sm">Generate Report</span>
          </button>
        </div>
      </div>
    </div>
  );
}

