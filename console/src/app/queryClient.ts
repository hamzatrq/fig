import { QueryClient } from "@tanstack/react-query";

import { BoardError } from "../api/client";

/** Board data is read again every 10 seconds (EN-501). Refusals are not retried. */
export function makeQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        refetchInterval: 10_000,
        retry: (failures, error) => !(error instanceof BoardError) && failures < 2,
      },
    },
  });
}
