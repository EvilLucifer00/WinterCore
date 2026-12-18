"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { customArrangementSchema } from "@/schemas/arrangementSchema";
import { Dialog } from "@/components/ui/dialog";
import { Input, Select } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

export function CustomArrangementForm({ open, onClose, categories = [], onAdd }) {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(customArrangementSchema),
    defaultValues: {
      label: "",
      category: categories[0]?.id || "infrastructure",
      priority: "medium",
      behaviour: "infrastructure",
      capacity: 500,
      booking_cost_inr: 20000,
    },
  });

  const submitHandler = (data) => {
    onAdd(data);
    reset();
    onClose();
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Add Custom Arrangement"
      description="Create an event-specific facility mapped to a supported simulation behavior."
    >
      <form onSubmit={handleSubmit(submitHandler)} className="space-y-4">
        <div className="space-y-1.5">
          <label htmlFor="custom-label" className="text-xs font-medium text-fg">
            Arrangement name
          </label>
          <Input id="custom-label" placeholder="e.g. Medical First-Aid Tent" {...register("label")} />
          {errors.label ? <p className="text-xs text-red-400">{errors.label.message}</p> : null}
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1.5">
            <label htmlFor="custom-cat" className="text-xs font-medium text-fg">
              Checklist category
            </label>
            <Select id="custom-cat" {...register("category")}>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label}
                </option>
              ))}
              <option value="custom">Custom</option>
            </Select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="custom-beh" className="text-xs font-medium text-fg">
              Simulation behaviour
            </label>
            <Select id="custom-beh" {...register("behaviour")}>
              <option value="infrastructure">Infrastructure</option>
              <option value="venue">Venue</option>
              <option value="vendor">Vendor</option>
              <option value="power">Power</option>
              <option value="inventory">Inventory</option>
              <option value="workforce">Workforce</option>
              <option value="transport">Transportation</option>
            </Select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="custom-prio" className="text-xs font-medium text-fg">
              Priority
            </label>
            <Select id="custom-prio" {...register("priority")}>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </Select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="custom-cap" className="text-xs font-medium text-fg">
              Capacity
            </label>
            <Input id="custom-cap" type="number" min={0} {...register("capacity")} />
          </div>
        </div>

        <div className="space-y-1.5">
          <label htmlFor="custom-cost" className="text-xs font-medium text-fg">
            Booking cost (INR)
          </label>
          <Input id="custom-cost" type="number" min={0} {...register("booking_cost_inr")} />
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit">Add Arrangement</Button>
        </div>
      </form>
    </Dialog>
  );
}
