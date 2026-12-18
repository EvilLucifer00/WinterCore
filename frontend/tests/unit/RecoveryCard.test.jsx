import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { RecoveryPlanCard } from "@/features/recovery/RecoveryPlanCard";
import { ConstraintViolationCard } from "@/features/recovery/ConstraintViolationCard";
import recoveryFixture from "@/mocks/recovery.json";

describe("Recovery components", () => {
  it("renders rejected candidate with constraint violations", () => {
    const rejected = recoveryFixture.candidates[0];
    render(
      <div>
        <RecoveryPlanCard candidate={rejected} />
        <ConstraintViolationCard candidate={rejected} />
      </div>
    );

    expect(screen.getAllByText(/Move everyone indoors/i)).toHaveLength(2);
    expect(screen.getByText(/Rejected Candidate:/i)).toBeInTheDocument();
    expect(screen.getByText(/Short by 2,000 attendees/i)).toBeInTheDocument();
  });

  it("renders validated recovery strategy", () => {
    const validated = recoveryFixture.candidates[2];
    render(<RecoveryPlanCard candidate={validated} isSelected />);
    expect(screen.getByText(/Split event into two staggered indoor sessions/i)).toBeInTheDocument();
    expect(screen.getByText(/Validated/i)).toBeInTheDocument();
  });
});
