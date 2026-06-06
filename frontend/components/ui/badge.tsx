import * as React from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  color?: string;
}

export function Badge({ className, color, style, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium transition-colors",
        className
      )}
      style={
        color
          ? { backgroundColor: `${color}22`, borderColor: `${color}66`, color, ...style }
          : style
      }
      {...props}
    />
  );
}
