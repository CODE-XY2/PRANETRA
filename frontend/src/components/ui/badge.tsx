import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold",
  {
    variants: {
      variant: {
        default: "bg-[#E8F2F8] text-[#12344A] dark:bg-[#1a3346] dark:text-[#d7ebf5]",
        teal: "bg-[#E7F5EE] text-[#075E63] dark:bg-[#123c37] dark:text-[#7de8d7]",
        success: "bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300",
        warning: "bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300",
        danger: "bg-red-100 text-red-800 dark:bg-red-950/70 dark:text-red-300",
        outline: "border border-[#cbd9e3] text-[#203342] bg-white dark:border-[#2a4a60] dark:text-[#d7ebf5] dark:bg-[#12222f]",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export const Badge: React.FC<BadgeProps> = ({ className, variant, ...props }) => (
  <span className={cn(badgeVariants({ variant, className }))} {...props} />
);
