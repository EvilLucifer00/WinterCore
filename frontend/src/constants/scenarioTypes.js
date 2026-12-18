export const SCENARIO_FAILURE_FIELDS = {
  venue_unavailable: [
    { name: "target_node", label: "Affected Venue", type: "node_select", required: true },
    { name: "time_remaining_minutes", label: "Time Remaining Before Event (min)", type: "number", defaultValue: 90, min: 0 },
  ],
  vendor_cancellation: [
    { name: "target_node", label: "Cancelled Vendor", type: "node_select", required: true },
    { name: "cancellation_time_minutes", label: "Notice Before Start (min)", type: "number", defaultValue: 120, min: 0 },
  ],
  power_failure: [
    { name: "target_node", label: "Power Source", type: "node_select", required: true },
    { name: "percentage_lost", label: "Power Capacity Lost (%)", type: "number", defaultValue: 100, min: 1, max: 100 },
  ],
  merchandise_shortage: [
    { name: "target_node", label: "Product / Booth", type: "node_select", required: true },
    { name: "shortage_quantity", label: "Shortage Quantity", type: "number", defaultValue: 400, min: 1 },
  ],
  dense_fog: [
    { name: "target_node", label: "Primary Impacted Node", type: "node_select", required: true },
    { name: "delay_duration_minutes", label: "Expected Delay Duration (min)", type: "number", defaultValue: 90, min: 5 },
  ],
  winter_rainfall: [
    { name: "target_node", label: "Exposed Node", type: "node_select", required: true },
    { name: "intensity_mm", label: "Rainfall Intensity (mm/hr)", type: "number", defaultValue: 35, min: 1 },
  ],
  cold_wave: [
    { name: "target_node", label: "Temperature-Sensitive Node", type: "node_select", required: true },
    { name: "temp_drop_c", label: "Temperature Drop (°C)", type: "number", defaultValue: 8, min: 1 },
  ],
  transportation_delay: [
    { name: "target_node", label: "Transport / Logistics Node", type: "node_select", required: true },
    { name: "delay_duration_minutes", label: "Delay Duration (min)", type: "number", defaultValue: 60, min: 5 },
  ],
  volunteer_shortage: [
    { name: "target_node", label: "Staffing Node", type: "node_select", required: true },
    { name: "unavailable_count", label: "Volunteers Unavailable", type: "number", defaultValue: 18, min: 1 },
  ],
  visitor_surge: [
    { name: "target_node", label: "Crowd Entry / Seating Node", type: "node_select", required: true },
    { name: "additional_attendance_pct", label: "Additional Attendance (%)", type: "number", defaultValue: 35, min: 5, max: 200 },
  ],
};
