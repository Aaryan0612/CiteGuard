import { Skeleton } from "@/components/ui/skeleton";

export function ProviderCoverageSkeleton() {
  return (
    <div className="flex items-center gap-2" aria-hidden="true">
      <Skeleton className="h-3 w-14" />
      <Skeleton className="h-3 w-14" />
      <Skeleton className="h-3 w-10" />
    </div>
  );
}

export function ResultsSkeleton() {
  return (
    <div className="space-y-8">
      <div className="space-y-4 border-b border-line pb-8">
        <Skeleton className="h-9 w-2/3 max-w-xl" />
        <Skeleton className="h-3.5 w-1/2 max-w-md" />
        <div className="flex gap-3">
          <Skeleton className="h-6 w-24" />
          <Skeleton className="h-6 w-28" />
        </div>
      </div>
      <div className="rounded-xl border border-line bg-surface">
        <div className="flex flex-wrap gap-2 border-b border-line p-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-8 w-24" />
          ))}
        </div>
        <div className="space-y-4 p-4">
          {Array.from({ length: 6 }).map((_, index) => (
            <div key={index} className="flex items-center gap-4">
              <Skeleton className="h-4 w-6" />
              <div className="flex-1 space-y-2">
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-3 w-1/3" />
              </div>
              <Skeleton className="h-5 w-24" />
              <Skeleton className="h-5 w-20" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
