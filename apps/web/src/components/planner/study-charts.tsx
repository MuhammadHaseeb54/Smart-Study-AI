"use client";

import type { DailyStudyPoint } from "@smartstudy/shared-types";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatMinutesCompact } from "@/lib/planner-api";

const PALETTE = ["#2547C7", "#E65B45", "#718875", "#4F6FE0", "#B45309", "#0F766E"];

interface WeeklyStudyChartProps {
  points: DailyStudyPoint[];
  weeklyTotalMinutes: number;
  averageDailyMinutes: number;
}

export function WeeklyStudyChart({
  points,
  weeklyTotalMinutes,
  averageDailyMinutes,
}: WeeklyStudyChartProps) {
  const maxVal = Math.max(
    60,
    ...points.map((p) => Math.max(p.minutes, p.target_minutes))
  );

  return (
    <Card>
      <CardHeader className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div>
          <CardTitle>Last 7 Days Study Time</CardTitle>
          <p className="mt-1 text-xs text-brand-muted">
            Actual logged study minutes compared against your daily target.
          </p>
        </div>
        <div className="flex items-center gap-4 text-xs font-bold">
          <span className="text-brand-blue">
            Total: {formatMinutesCompact(weeklyTotalMinutes)}
          </span>
          <span className="text-brand-muted">Avg: {averageDailyMinutes}m/day</span>
        </div>
      </CardHeader>
      <CardContent>
        <div className="w-full overflow-x-auto">
          <svg
            viewBox="0 0 560 220"
            role="img"
            aria-label="Weekly study time bar chart"
            className="h-56 w-full min-w-[320px]"
          >
            {/* Horizontal guidelines */}
            {[0.25, 0.5, 0.75, 1].map((ratio) => {
              const y = 175 - ratio * 145;
              const labelVal = Math.round(maxVal * ratio);
              return (
                <g key={ratio}>
                  <line
                    x1={42}
                    y1={y}
                    x2={545}
                    y2={y}
                    stroke="#E7E1D3"
                    strokeDasharray="4 4"
                    strokeWidth={1}
                  />
                  <text x={4} y={y + 4} fontSize={10} fill="#6B6B6B" fontWeight={600}>
                    {labelVal}m
                  </text>
                </g>
              );
            })}

            {points.map((point, index) => {
              const slotWidth = 70;
              const centerX = 76 + index * slotWidth;
              const barWidth = 34;
              const barHeight = Math.max(2, (point.minutes / maxVal) * 145);
              const targetY = 175 - (point.target_minutes / maxVal) * 145;
              const achieved = point.minutes >= point.target_minutes && point.target_minutes > 0;

              return (
                <g key={point.date}>
                  {/* Target marker line */}
                  <line
                    x1={centerX - barWidth / 2 - 4}
                    y1={targetY}
                    x2={centerX + barWidth / 2 + 4}
                    y2={targetY}
                    stroke="#E65B45"
                    strokeWidth={2}
                    strokeLinecap="round"
                  />
                  {/* Actual study bar */}
                  <rect
                    x={centerX - barWidth / 2}
                    y={175 - barHeight}
                    width={barWidth}
                    height={barHeight}
                    rx={8}
                    fill={achieved ? "#718875" : "#2547C7"}
                  />
                  {/* Value label */}
                  <text
                    x={centerX}
                    y={168 - barHeight}
                    textAnchor="middle"
                    fontSize={10}
                    fontWeight={700}
                    fill="#353535"
                  >
                    {point.minutes}m
                  </text>
                  {/* Day label */}
                  <text
                    x={centerX}
                    y={196}
                    textAnchor="middle"
                    fontSize={11}
                    fontWeight={700}
                    fill="#353535"
                  >
                    {point.label}
                  </text>
                  <text
                    x={centerX}
                    y={211}
                    textAnchor="middle"
                    fontSize={9}
                    fill="#6B6B6B"
                  >
                    {point.date.slice(5)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-brand-muted">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm bg-brand-blue" /> Logged study time
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-sm bg-brand-green" /> Daily goal met
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-0.5 w-4 bg-brand-coral" /> Target minutes
          </span>
        </div>
      </CardContent>
    </Card>
  );
}

interface SubjectDistributionChartProps {
  items: Array<{
    subject_id: string;
    subject_name: string;
    total_minutes: number;
    share_percentage: number;
  }>;
}

export function SubjectDistributionChart({ items }: SubjectDistributionChartProps) {
  const totalMinutes = items.reduce((acc, item) => acc + item.total_minutes, 0);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Subject Study Distribution</CardTitle>
        <p className="mt-1 text-xs text-brand-muted">
          Time share across your selected subjects from recorded study sessions.
        </p>
      </CardHeader>
      <CardContent className="space-y-4">
        {totalMinutes === 0 ? (
          <div className="rounded-2xl border border-dashed border-brand-cream-dark bg-brand-cream/40 p-6 text-center text-sm text-brand-muted">
            No study sessions have been logged yet. Complete a study session to see your subject
            time distribution.
          </div>
        ) : (
          <>
            <div className="flex h-4 w-full overflow-hidden rounded-full bg-brand-cream">
              {items
                .filter((i) => i.total_minutes > 0)
                .map((item, idx) => (
                  <div
                    key={item.subject_id}
                    title={`${item.subject_name}: ${item.total_minutes} min (${item.share_percentage}%)`}
                    style={{
                      width: `${item.share_percentage}%`,
                      backgroundColor: PALETTE[idx % PALETTE.length],
                    }}
                  />
                ))}
            </div>

            <div className="space-y-2.5">
              {items.map((item, idx) => (
                <div
                  key={item.subject_id}
                  className="flex items-center justify-between gap-3 text-sm"
                >
                  <div className="flex items-center gap-2.5">
                    <span
                      className="h-3 w-3 shrink-0 rounded-full"
                      style={{ backgroundColor: PALETTE[idx % PALETTE.length] }}
                    />
                    <span className="font-bold text-brand-ink">{item.subject_name}</span>
                  </div>
                  <div className="flex items-center gap-3 text-xs font-semibold text-brand-muted">
                    <span>{formatMinutesCompact(item.total_minutes)}</span>
                    <span className="w-12 text-right font-bold text-brand-ink">
                      {item.share_percentage.toFixed(1)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
