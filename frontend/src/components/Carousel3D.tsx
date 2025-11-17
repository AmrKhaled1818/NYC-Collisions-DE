import { ChevronLeft, ChevronRight } from 'lucide-react';
import { ReactNode, useState } from 'react';

interface Carousel3DProps {
  pages: ReactNode[];
}

export default function Carousel3D({ pages }: Carousel3DProps) {
  const [currentPage, setCurrentPage] = useState(0);

  const goToPrevious = () => {
    setCurrentPage((prev) => (prev > 0 ? prev - 1 : pages.length - 1));
  };

  const goToNext = () => {
    setCurrentPage((prev) => (prev < pages.length - 1 ? prev + 1 : 0));
  };

  const goToPage = (index: number) => {
    setCurrentPage(index);
  };

  const getPageStyle = (index: number): React.CSSProperties => {
    const diff = index - currentPage;
    const baseStyle: React.CSSProperties = {
      position: 'absolute',
      top: 0,
      left: 0,
      width: '100%',
      transition: 'all 700ms ease-out',
      transformStyle: 'preserve-3d',
    };

    if (diff === 0) {
      // Active page
      return {
        ...baseStyle,
        transform: 'translateX(0) translateZ(0) scale(1) rotateY(0deg)',
        opacity: 1,
        zIndex: 30,
        pointerEvents: 'auto',
        filter: 'blur(0px)',
      };
    } else {
      // All other pages - completely hidden
      return {
        ...baseStyle,
        transform: 'translateX(0) translateZ(-800px) scale(0.5) rotateY(0deg)',
        opacity: 0,
        zIndex: 0,
        pointerEvents: 'none',
        visibility: 'hidden',
      };
    }
  };

  return (
    <div className="relative px-20 py-12">
      {/* Perspective Container */}
      <div
        className="relative overflow-visible"
        style={{
          perspective: '2000px',
          perspectiveOrigin: 'center center',
        }}
      >
        {/* Carousel Wrapper */}
        <div className="relative w-full" style={{ minHeight: '1000px' }}>
          {/* Content Container */}
          <div className="relative w-full h-full flex items-start justify-center">
            {/* Pages */}
            {pages.map((page, index) => (
              <div key={index} style={getPageStyle(index)}>
                {page}
              </div>
            ))}

            {/* Navigation Buttons */}
            {pages.length > 1 && (
              <>
                <button
                  onClick={goToPrevious}
                  className="group absolute z-40 w-14 h-14 rounded-full backdrop-blur-md bg-white/10 border border-white/20 text-white transition-all duration-300 shadow-lg shadow-black/40 flex items-center justify-center hover:bg-white/20 hover:scale-110 hover:-translate-x-2"
                  style={{ top: '50vh', transform: 'translateY(-50%)', left: '-100px' }}
                >
                  <ChevronLeft className="w-6 h-6" />
                </button>
                <button
                  onClick={goToNext}
                  className="group absolute z-40 w-14 h-14 rounded-full backdrop-blur-md bg-white/10 border border-white/20 text-white transition-all duration-300 shadow-lg shadow-black/40 flex items-center justify-center hover:bg-white/20 hover:scale-110 hover:translate-x-2"
                  style={{ top: '50vh', transform: 'translateY(-50%)', right: '-100px' }}
                >
                  <ChevronRight className="w-6 h-6" />
                </button>
              </>
            )}

            {/* Page Indicators */}
            {pages.length > 1 && (
              <div className="flex items-center justify-center gap-2 mt-8" style={{ position: 'relative', zIndex: 40 }}>
                {pages.map((_, index) => (
                  <button
                    key={index}
                    onClick={() => goToPage(index)}
                    className={`h-2 rounded-full transition-all duration-300 ${
                      index === currentPage
                        ? 'w-8 bg-white/80'
                        : 'w-2 bg-white/30 hover:bg-white/50'
                    }`}
                  />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

