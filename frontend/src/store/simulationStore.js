import { create } from "zustand";

export const useSimulationStore = create((set) => ({
  selectedScenarioId: "venue_unavailable",
  targetNodeId: "outdoor_venue",
  severity: 95,
  activeSimulationId: "sim_001",
  playbackStep: 0,
  isPlaying: false,
  playbackSpeed: 1,
  selectedCandidateId: "plan_003",

  setSelectedScenarioId: (selectedScenarioId, defaultTarget = null, defaultSeverity = null) =>
    set((state) => ({
      selectedScenarioId,
      targetNodeId: defaultTarget || state.targetNodeId,
      severity: defaultSeverity ?? state.severity,
    })),
  setTargetNodeId: (targetNodeId) => set({ targetNodeId }),
  setSeverity: (severity) => set({ severity }),
  setActiveSimulationId: (activeSimulationId) => set({ activeSimulationId }),
  setPlaybackStep: (playbackStep) => set({ playbackStep }),
  setIsPlaying: (isPlaying) => set({ isPlaying }),
  setPlaybackSpeed: (playbackSpeed) => set({ playbackSpeed }),
  setSelectedCandidateId: (selectedCandidateId) => set({ selectedCandidateId }),
  resetPlayback: () => set({ playbackStep: 0, isPlaying: false }),
}));
