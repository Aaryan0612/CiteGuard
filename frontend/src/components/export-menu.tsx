import { ChevronDown, Download } from "lucide-react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api";
import { downloadBlob } from "@/lib/clipboard";
import { describeError } from "@/lib/errors";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useExportRun } from "@/lib/queries";
import type { ExportFormat } from "@/types/api";

const FORMATS: Array<{ format: ExportFormat; label: string; hint: string }> = [
  { format: "json", label: "JSON audit file", hint: "Complete run detail" },
  { format: "csv", label: "CSV spreadsheet", hint: "One row per reference" },
  { format: "pdf", label: "PDF audit report", hint: "If this backend build supports PDF" },
];

export function ExportMenu({ runId }: { runId: string }) {
  const exportMutation = useExportRun(runId);

  function handleExport(format: ExportFormat) {
    const toastId = toast.loading(`Preparing ${format.toUpperCase()} export…`);
    exportMutation.mutate(format, {
      onSuccess: (file) => {
        downloadBlob(file.blob, file.filename);
        toast.success(`${format.toUpperCase()} export downloaded`, {
          id: toastId,
          description: file.filename,
        });
      },
      onError: (error) => {
        if (
          format === "pdf" &&
          error instanceof ApiError &&
          [404, 405, 500, 501, 503].includes(error.status)
        ) {
          toast.error("PDF export is not available", {
            id: toastId,
            description:
              "This backend build did not return a PDF. JSON and CSV exports are still available.",
          });
          return;
        }
        const description = describeError(error);
        toast.error(description.title, {
          id: toastId,
          description: description.message,
        });
      },
    });
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="secondary" size="default" disabled={exportMutation.isPending}>
          <Download aria-hidden="true" />
          Export
          <ChevronDown className="size-3.5 text-ink-muted" aria-hidden="true" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>Export this audit</DropdownMenuLabel>
        {FORMATS.map(({ format, label, hint }) => (
          <DropdownMenuItem key={format} onSelect={() => handleExport(format)}>
            <div className="flex flex-col gap-0.5">
              <span className="font-medium">{label}</span>
              <span className="text-2xs text-ink-muted">{hint}</span>
            </div>
          </DropdownMenuItem>
        ))}
        <DropdownMenuSeparator />
        <p className="px-3 py-2 text-2xs leading-relaxed text-ink-muted">
          Exports come from the backend. CiteGuard does not generate report content in the browser.
        </p>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
