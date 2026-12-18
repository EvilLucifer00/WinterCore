"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function ComparisonChart({ before, after }) {
  if (!before || !after) return null;

  const data = [
    {
      metric: "Impact Score",
      Before: before.impact_score,
      After: after.impact_score,
    },
    {
      metric: "Schedule Delay (m)",
      Before: before.schedule_delay_minutes,
      After: after.schedule_delay_minutes,
    },
    {
      metric: "Disrupted Nodes (x10)",
      Before: before.disrupted_arrangements * 10,
      After: after.disrupted_arrangements * 10,
    },
    {
      metric: "Affected %",
      Before: Math.round((before.affected_attendees / Math.max(1, before.affected_attendees)) * 100),
      After: Math.round((after.affected_attendees / Math.max(1, before.affected_attendees)) * 100),
    },
  ];

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border-main)" vertical={false} />
          <XAxis dataKey="metric" stroke="var(--text-secondary)" fontSize={11} tickLine={false} />
          <YAxis stroke="var(--text-secondary)" fontSize={11} tickLine={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-main)",
              borderRadius: "10px",
              color: "var(--text-primary)",
              fontSize: "12px",
            }}
          />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Bar dataKey="Before" fill="#EF4444" radius={[6, 6, 0, 0]} />
          <Bar dataKey="After" fill="#22C55E" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
