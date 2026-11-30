import type { DistrictSummary } from '../types';

interface MPMapProps {
  districts: DistrictSummary[];
  selectedDistrict: string;
  onSelectDistrict: (district: string) => void;
}

// Stylized schematic coordinates inside the Madhya Pradesh boundary box (viewBox 0 0 640 420)
const DISTRICT_COORDS: Record<string, { x: number; y: number; region: string }> = {
  Gwalior: { x: 315, y: 74, region: 'Northern MP (Gird)' },
  Ujjain: { x: 168, y: 215, region: 'Western Malwa' },
  Indore: { x: 182, y: 266, region: 'Malwa Commercial Hub' },
  Bhopal: { x: 295, y: 222, region: 'Central MP Capital' },
  Jabalpur: { x: 458, y: 225, region: 'Mahakoshal (Eastern-Central)' },
};

function hotspotColor(score: number): { fill: string; stroke: string } {
  if (score >= 70) return { fill: '#e11d48', stroke: '#9f1239' };
  if (score >= 55) return { fill: '#d97706', stroke: '#92400e' };
  return { fill: '#0d9488', stroke: '#115e59' };
}

export function MPMap({ districts, selectedDistrict, onSelectDistrict }: MPMapProps) {
  const byName = new Map(districts.map((d) => [d.district, d]));

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            Madhya Pradesh District Hotspot Map (Aggregated Schematic)
          </h3>
          <p className="text-xs text-slate-500">
            Click a district node to filter zone metrics. No personal addresses or street coordinates are plotted.
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs text-slate-600">
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-rose-600" /> High Hotspot (&ge;70)
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-amber-600" /> Elevated (55–69)
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-teal-600" /> Moderate (&lt;55)
          </span>
        </div>
      </div>

      <div className="relative overflow-hidden rounded-lg border border-slate-100 bg-slate-50 p-2">
        <svg
          viewBox="0 0 640 420"
          className="h-auto w-full max-h-[360px]"
          role="img"
          aria-label="Interactive Madhya Pradesh district grievance hotspot map"
        >
          {/* Stylized Madhya Pradesh boundary polygon */}
          <path
            d="M285,30 L345,42 L370,88 L430,115 L520,128 L592,162 L575,235 L522,285 L445,320 L352,326 L280,350 L195,358 L112,322 L72,265 L98,195 L165,152 L225,130 L262,78 Z"
            fill="#eef2f6"
            stroke="#94a3b8"
            strokeWidth="2.5"
            strokeLinejoin="round"
          />

          {/* Subtle transit corridor lines */}
          <line x1="182" y1="266" x2="295" y2="222" stroke="#cbd5e1" strokeDasharray="4 4" strokeWidth="1.5" />
          <line x1="295" y1="222" x2="458" y2="225" stroke="#cbd5e1" strokeDasharray="4 4" strokeWidth="1.5" />
          <line x1="295" y1="222" x2="315" y2="74" stroke="#cbd5e1" strokeDasharray="4 4" strokeWidth="1.5" />
          <line x1="168" y1="215" x2="182" y2="266" stroke="#cbd5e1" strokeDasharray="4 4" strokeWidth="1.5" />

          <text x="24" y="395" fill="#64748b" fontSize="11" fontWeight="500">
            Schematic MP District Overlay — Aggregated Ward/Zone Intelligence Only
          </text>

          {Object.entries(DISTRICT_COORDS).map(([name, pos]) => {
            const summary = byName.get(name);
            const score = summary?.hotspot_score ?? 0;
            const total = summary?.total_complaints ?? 0;
            const repeatPct = summary?.repeat_rate_pct ?? 0;
            const isSelected = selectedDistrict === name;
            const radius = summary ? Math.max(15, Math.min(28, 12 + total * 0.38)) : 13;
            const colors = summary ? hotspotColor(score) : { fill: '#94a3b8', stroke: '#64748b' };

            return (
              <g
                key={name}
                transform={`translate(${pos.x}, ${pos.y})`}
                onClick={() => onSelectDistrict(isSelected ? '' : name)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectDistrict(isSelected ? '' : name);
                  }
                }}
                tabIndex={0}
                role="button"
                aria-pressed={isSelected}
                aria-label={`${name} district: ${total} complaints, ${repeatPct}% repeat rate, hotspot score ${score}`}
                className="cursor-pointer outline-none"
              >
                {isSelected && (
                  <circle r={radius + 7} fill="none" stroke="#0f1c32" strokeWidth="2.5" strokeDasharray="3 2" />
                )}
                <circle
                  r={radius}
                  fill={colors.fill}
                  fillOpacity={summary ? 0.88 : 0.4}
                  stroke={isSelected ? '#0f1c32' : colors.stroke}
                  strokeWidth={isSelected ? 2.5 : 1.5}
                />
                <text
                  y="4"
                  textAnchor="middle"
                  fill="#ffffff"
                  fontSize="11"
                  fontWeight="700"
                >
                  {summary ? total : '—'}
                </text>
                <text
                  y={radius + 15}
                  textAnchor="middle"
                  fill="#0f172a"
                  fontSize="12"
                  fontWeight="700"
                >
                  {name}
                </text>
                {summary && (
                  <text
                    y={radius + 28}
                    textAnchor="middle"
                    fill="#475569"
                    fontSize="10"
                  >
                    {repeatPct}% repeat · HS {score}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
