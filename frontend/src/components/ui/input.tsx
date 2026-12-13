import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, type, ...props }, ref) => (
    <input
      type={type}
      className={cn(
        "flex h-10 w-full rounded-lg border border-[#cbd9e3] bg-white px-3 py-2 text-sm text-[#203342] placeholder:text-[#7c8f9e] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488] disabled:cursor-not-allowed disabled:opacity-50 dark:border-[#2a4a60] dark:bg-[#0f1f2b] dark:text-[#e6f2f7] dark:placeholder:text-[#7e9db2]",
        className
      )}
      ref={ref}
      {...props}
    />
  )
);
Input.displayName = "Input";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    className={cn(
      "flex min-h-[84px] w-full rounded-lg border border-[#cbd9e3] bg-white px-3 py-2 text-sm text-[#203342] placeholder:text-[#7c8f9e] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488] disabled:cursor-not-allowed disabled:opacity-50 dark:border-[#2a4a60] dark:bg-[#0f1f2b] dark:text-[#e6f2f7] dark:placeholder:text-[#7e9db2]",
      className
    )}
    ref={ref}
    {...props}
  />
));
Textarea.displayName = "Textarea";

export const Select = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, children, ...props }, ref) => (
    <select
      className={cn(
        "flex h-10 w-full rounded-lg border border-[#cbd9e3] bg-white px-3 py-2 text-sm text-[#203342] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488] disabled:cursor-not-allowed disabled:opacity-50 dark:border-[#2a4a60] dark:bg-[#0f1f2b] dark:text-[#e6f2f7]",
        className
      )}
      ref={ref}
      {...props}
    >
      {children}
    </select>
  )
);
Select.displayName = "Select";
