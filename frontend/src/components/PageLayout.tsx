import { TrendingUp } from 'lucide-react';
import { ReactNode } from 'react';
import ChartCard from './ChartCard';

interface Chart {
  title: string;
  description: string;
  chart: ReactNode;
}

interface PageLayoutProps {
  pageTitle: string;
  pageDescription: string;
  charts: Chart[];
}

export default function PageLayout({ pageTitle, pageDescription, charts }: PageLayoutProps) {
  return (
    <div className="w-full pb-8">
      {/* Page Header Card */}
      <div className="mb-8 rounded-2xl backdrop-blur-xl bg-gradient-to-br from-white/15 to-white/5 border border-white/30 p-8 shadow-2xl shadow-black/40">
        <div className="flex items-start gap-4">
          <div className="p-3 rounded-xl bg-white/20 backdrop-blur-md border border-white/30">
            <TrendingUp className="w-6 h-6 text-white" />
          </div>
          <div className="flex-1">
            <h2 className="text-white mb-3 text-xl font-medium">{pageTitle}</h2>
            <p className="text-neutral-300 leading-relaxed">{pageDescription}</p>
          </div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {charts.map((chart, index) => (
          <ChartCard key={index} title={chart.title} description={chart.description}>
            {chart.chart}
          </ChartCard>
        ))}
      </div>
    </div>
  );
}

