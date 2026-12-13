import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg text-sm font-semibold transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488] disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-[#0D9488] text-white hover:bg-[#075E63] shadow-sm",
        navy: "bg-[#12344A] text-white hover:bg-[#0c2636] dark:bg-[#1e4a66] dark:hover:bg-[#275d80] shadow-sm",
        outline:
          "border border-[#cbd9e3] bg-white text-[#12344A] hover:bg-[#E8F2F8] dark:border-[#2a4a60] dark:bg-[#152836] dark:text-[#e6f2f7] dark:hover:bg-[#1e3749]",
        ghost:
          "text-[#203342] hover:bg-[#E8F2F8] dark:text-[#e6f2f7] dark:hover:bg-[#1e3749]",
        danger: "bg-red-600 text-white hover:bg-red-700 shadow-sm",
        soft: "bg-[#E7F5EE] text-[#075E63] hover:bg-[#d5eee1] dark:bg-[#123a35] dark:text-[#7de8d7]",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-8 px-3 text-xs",
        lg: "h-12 px-6 text-base",
        icon: "h-9 w-9",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  )
);
Button.displayName = "Button";
