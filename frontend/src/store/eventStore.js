import { create } from "zustand";

const initialDetails = {
  name: "Winter Solstice Music Festival",
  occasion: "concert",
  location: "New Delhi Open Grounds",
  start_datetime: "2026-12-21T18:00",
  duration_minutes: 240,
  expected_attendees: 5000,
  venue_type: "outdoor",
  budget_inr: 1000000,
  emergency_budget_inr: 100000,
  available_volunteers: 45,
  description: "",
};

export const useEventStore = create((set) => ({
  wizardStep: 1,
  selectedOccasion: "concert",
  eventDetails: initialDetails,
  // Map of arrangementId -> { selected, quantity, priority, attributes, backup }
  arrangementsConfig: {},
  customArrangements: [],
  activeArrangementId: null,
  lastCreatedEventId: "evt_001",

  setWizardStep: (step) => set({ wizardStep: step }),
  setSelectedOccasion: (occasion, defaults = null) =>
    set((state) => ({
      selectedOccasion: occasion,
      arrangementsConfig: {},
      customArrangements: [],
      activeArrangementId: null,
      eventDetails: {
        ...state.eventDetails,
        occasion,
        ...(defaults || {}),
      },
    })),

  setEventDetails: (details) =>
    set((state) => ({
      eventDetails: { ...state.eventDetails, ...details },
    })),

  initializeFromTemplate: (template) =>
    set((state) => {
      if (!template?.categories) return state;
      if (Object.keys(state.arrangementsConfig).length > 0) return state;
      const next = {};
      let firstSelected = null;
      template.categories.forEach((cat) => {
        cat.arrangements.forEach((arr) => {
          const attrs = {};
          (arr.fields || []).forEach((f) => {
            if (f.defaultValue !== undefined) attrs[f.name] = f.defaultValue;
          });
          const selected = Boolean(arr.defaultSelected);
          if (selected && !firstSelected) firstSelected = arr.id;
          next[arr.id] = {
            id: arr.id,
            label: arr.label,
            category: cat.id,
            priority: arr.priority || "medium",
            selected,
            quantity: attrs.quantity ?? 1,
            depends_on: arr.depends_on || [],
            attributes: attrs,
            backup: {
              backup_available: arr.id === "outdoor_venue" || arr.id === "power_supply",
              backup_name:
                arr.id === "outdoor_venue"
                  ? "Indoor Auditorium Hall B"
                  : arr.id === "power_supply"
                  ? "Dual 200kVA Silent Generators"
                  : "",
              available_quantity: arr.id === "power_supply" ? 2 : 1,
              backup_capacity: arr.id === "outdoor_venue" ? 3000 : arr.id === "power_supply" ? 400 : 0,
              activation_cost_inr: arr.id === "outdoor_venue" ? 60000 : arr.id === "power_supply" ? 45000 : 0,
              activation_time_minutes: arr.id === "outdoor_venue" ? 90 : 15,
              availability_status: "standby",
              primary_resource_id: arr.id,
            },
          };
        });
      });
      return {
        arrangementsConfig: next,
        activeArrangementId: firstSelected,
      };
    }),

  toggleArrangement: (id) =>
    set((state) => {
      const current = state.arrangementsConfig[id];
      if (!current) return state;
      return {
        arrangementsConfig: {
          ...state.arrangementsConfig,
          [id]: { ...current, selected: !current.selected },
        },
      };
    }),

  updateArrangementQuantity: (id, quantity) =>
    set((state) => {
      const current = state.arrangementsConfig[id];
      if (!current) return state;
      const safeQty = Math.max(1, Number(quantity) || 1);
      return {
        arrangementsConfig: {
          ...state.arrangementsConfig,
          [id]: {
            ...current,
            quantity: safeQty,
            attributes: { ...current.attributes, quantity: safeQty },
          },
        },
      };
    }),

  updateArrangementConfig: (id, patch) =>
    set((state) => {
      const current = state.arrangementsConfig[id];
      if (!current) return state;
      return {
        arrangementsConfig: {
          ...state.arrangementsConfig,
          [id]: {
            ...current,
            ...patch,
            attributes: { ...current.attributes, ...(patch.attributes || {}) },
            backup: { ...current.backup, ...(patch.backup || {}) },
          },
        },
      };
    }),

  addCustomArrangement: (custom) =>
    set((state) => {
      const id = `custom_${Date.now().toString(36)}`;
      const item = {
        id,
        label: custom.label,
        category: custom.category,
        priority: custom.priority,
        behaviour: custom.behaviour,
        selected: true,
        quantity: 1,
        depends_on: [],
        attributes: {
          capacity: custom.capacity,
          booking_cost_inr: custom.booking_cost_inr,
        },
        backup: {
          backup_available: false,
          backup_name: "",
          available_quantity: 1,
          backup_capacity: 0,
          activation_cost_inr: 0,
          activation_time_minutes: 30,
          availability_status: "standby",
          primary_resource_id: id,
        },
        fields: [
          { name: "capacity", label: "Capacity", type: "number", required: true, min: 0 },
          { name: "booking_cost_inr", label: "Booking Cost", type: "currency", required: true, min: 0 },
        ],
      };
      return {
        customArrangements: [...state.customArrangements, item],
        arrangementsConfig: {
          ...state.arrangementsConfig,
          [id]: item,
        },
        activeArrangementId: id,
      };
    }),

  setActiveArrangementId: (id) => set({ activeArrangementId: id }),
  setLastCreatedEventId: (id) => set({ lastCreatedEventId: id }),
  resetWizard: () =>
    set({
      wizardStep: 1,
      selectedOccasion: "concert",
      eventDetails: initialDetails,
      arrangementsConfig: {},
      customArrangements: [],
      activeArrangementId: null,
    }),
}));
