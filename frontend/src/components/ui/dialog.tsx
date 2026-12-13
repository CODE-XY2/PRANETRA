import React from "react";
import { X } from "lucide-react";
import { Button } from "./button";
import { cn } from "@/lib/utils";

interface ModalProps {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: React.ReactNode;
  maxWidth?: string;
}

export const Modal: React.FC<ModalProps> = ({
  open,
  onClose,
  title,
  description,
  children,
  maxWidth = "max-w-lg",
}) => {
  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#12344A]/50 backdrop-blur-[2px] p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className={cn("w-full rounded-xl bg-white shadow-2xl border border-[#dce6ee]", maxWidth)}>
        <div className="flex items-start justify-between border-b border-[#e8eff5] px-5 py-4">
          <div>
            <h3 className="text-lg font-bold text-[#12344A]">{title}</h3>
            {description && <p className="mt-0.5 text-xs text-[#54697a]">{description}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1 text-[#54697a] hover:bg-[#E8F2F8] hover:text-[#12344A]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="max-h-[78vh] overflow-y-auto p-5">{children}</div>
      </div>
    </div>
  );
};

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  variant?: "danger" | "default";
  loading?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  open,
  title,
  message,
  confirmLabel = "Confirm",
  variant = "default",
  loading = false,
  onCancel,
  onConfirm,
}) => (
  <Modal open={open} onClose={onCancel} title={title} maxWidth="max-w-md">
    <p className="text-sm text-[#203342] leading-relaxed">{message}</p>
    <div className="mt-5 flex justify-end gap-2.5">
      <Button variant="outline" onClick={onCancel} disabled={loading}>
        Cancel
      </Button>
      <Button
        variant={variant === "danger" ? "danger" : "default"}
        onClick={onConfirm}
        disabled={loading}
      >
        {loading ? "Processing..." : confirmLabel}
      </Button>
    </div>
  </Modal>
);
