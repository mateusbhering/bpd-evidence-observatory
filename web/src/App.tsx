import React from 'react';
import { Analytics } from '@vercel/analytics/react';
import { EvidenceTimelineSection } from './components/EvidenceTimelineSection';
import { GlobalLandscapeSection } from './components/GlobalLandscapeSection';
import { HeroSection } from './components/HeroSection';
import { LongitudinalRemissionSection } from './components/LongitudinalRemissionSection';
import { MethodologyFooter } from './components/MethodologyFooter';
import { Navbar } from './components/Navbar';
import { StudyExplorerSection } from './components/StudyExplorerSection';
import { TherapyEfficacySection } from './components/TherapyEfficacySection';
import { useObservatoryData } from './hooks/useObservatoryData';

export const App: React.FC = () => {
  const data = useObservatoryData();

  return (
    <div className="min-h-screen bg-[#FAF8F5] text-[#1C2526]">
      <Navbar />

      <main>
        <HeroSection kpisSlice={data.overviewKpis} metadataSlice={data.metadata} />
        <TherapyEfficacySection slice={data.therapyEfficacy} />
        <EvidenceTimelineSection slice={data.evidenceTimeline} />
        <GlobalLandscapeSection slice={data.globalLandscape} />
        <LongitudinalRemissionSection slice={data.longitudinalBenchmarks} />
        <StudyExplorerSection slice={data.studyExplorer} />
      </main>

      <MethodologyFooter slice={data.metadata} />
      <Analytics />
    </div>
  );
};

export default App;
