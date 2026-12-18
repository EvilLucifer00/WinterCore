import { create } from "zustand";

export const useGraphStore = create((set) => ({
  selectedNodeId: null,
  selectedEdgeId: null,
  categoryFilter: "all",
  mode: "review",
  draftGraph: null,
  validationResult: null,
  layoutResetCounter: 0,

  setSelectedNodeId: (nodeId) => set({ selectedNodeId: nodeId }),
  setSelectedEdgeId: (edgeId) => set({ selectedEdgeId: edgeId }),
  setCategoryFilter: (categoryFilter) => set({ categoryFilter }),
  setMode: (mode) => set({ mode }),
  setDraftGraph: (draftGraph) => set({ draftGraph }),
  setValidationResult: (validationResult) => set({ validationResult }),
  triggerLayoutReset: () => set((s) => ({ layoutResetCounter: s.layoutResetCounter + 1 })),
}));
