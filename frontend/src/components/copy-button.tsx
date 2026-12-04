import { Copy } from "lucide-react";
import { toast } from "sonner";
import { Button, type ButtonProps } from "@/components/ui/button";
import { copyText } from "@/lib/clipboard";

interface CopyButtonProps extends Omit<ButtonProps, "onClick" | "children"> {
  text: string;
  label?: string;
  successMessage?: string;
  iconOnly?: boolean;
}

export function CopyButton({
  text,
  label = "Copy",
  successMessage = "Copied to clipboard",
  iconOnly = false,
  variant = "secondary",
  size,
  ...props
}: CopyButtonProps) {
  async function handleCopy() {
    try {
      await copyText(text);
      toast.success(successMessage);
    } catch {
      toast.error("Could not copy", {
        description: "Your browser blocked clipboard access. Select the text and copy it manually.",
      });
    }
  }

  return (
    <Button
      type="button"
      variant={variant}
      size={size ?? (iconOnly ? "icon" : "sm")}
      onClick={handleCopy}
      {...props}
    >
      <Copy aria-hidden="true" />
      {iconOnly ? <span className="sr-only">{label}</span> : label}
    </Button>
  );
}
