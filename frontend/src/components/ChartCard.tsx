import { Info } from 'lucide-react';
import { ReactNode } from 'react';

interface ChartCardProps {
  title: string;
  description: string;
  children: ReactNode;
}

export default function ChartCard({ title, description, children }: ChartCardProps) {
  return (
    <div className="group h-full">
      <div className="h-full rounded-2xl backdrop-blur-xl bg-gradient-to-br from-white/10 to-white/5 border border-white/20 shadow-2xl shadow-black/40 transition-all duration-300 overflow-hidden hover:border-white/30 hover:shadow-black/60">
        {/* Header Section */}
        <div className="p-6 border-b border-white/10 bg-gradient-to-br from-white/5 to-transparent">
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-white/10 backdrop-blur-md border border-white/20">
              <Info className="w-4 h-4 text-white" />
            </div>
            <div className="flex-1">
              <h3 className="text-white mb-2 text-lg font-medium">{title}</h3>
              <p className="text-sm text-neutral-400 leading-relaxed">{description}</p>
            </div>
          </div>
        </div>

        {/* Chart Content Section */}
        <div className="p-6">{children}</div>
      </div>
    </div>
  );
}

