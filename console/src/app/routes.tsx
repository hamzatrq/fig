import type { RouteObject } from "react-router";

import { PlaceholderPage } from "../pages/PlaceholderPage";

// One route per screen of the spec (EN-501). Screens replace the placeholder as they are built.
export const routes: RouteObject[] = [{ path: "*", element: <PlaceholderPage /> }];
