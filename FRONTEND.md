# FRONTEND.md — Phase 5B React/TypeScript scaffold

**Status:** Scaffold specification only. Palette and font/design tokens received; source implementation is not started and waits for explicit go-ahead.
**Scope:** React/TypeScript + Vite single-page app that consumes the verified FastAPI model service.
**Non-goals:** No model training, no new models, no LLM/chatbot, no invented data, no authentication, no database, no external API calls at request time.

---

## 1. What the frontend must do

A non-technical user adjusts three inputs and compares three next-month inflation predictions side by side:

1. Persistence
2. Linear Regression
3. Random Forest

The app also shows the historical monthly inflation path, the next-month prediction points, training-range warnings, a model-context banner, the exact interpretation text, and the exact source footer.

The frontend is a **comparison tool**, not an official forecast.

---

## 2. Backend contract

Base URL comes from `VITE_API_BASE_URL`; default during local development:

```text
http://localhost:8000
```

The backend CORS configuration already allows `http://localhost:5173` and `http://localhost:3000`.

### `GET /health`

```json
{ "status": "ok" }
```

### `GET /metadata`

Returns the enriched metadata. The frontend must use it for feature order, ranges, defaults, metrics, and mapping. Do not hardcode these values.

Required shape:

```json
{
  "features": [
    "policy_rate_lag1",
    "usd_ghs_lag1",
    "usd_ghs_lag3",
    "inflation_lag1"
  ],
  "target": "inflation_yoy",
  "train_start": "2021-04-01",
  "train_end": "2023-12-01",
  "test_start": "2024-01-01",
  "test_end": "2025-12-01",
  "feature_mapping": {
    "policy_rate_lag1": { "source": "request", "input": "policy_rate" },
    "usd_ghs_lag1": { "source": "request", "input": "usd_ghs" },
    "usd_ghs_lag3": { "source": "recent_fx", "index": -3 },
    "inflation_lag1": { "source": "request", "input": "inflation_lag1" }
  },
  "feature_ranges": {
    "policy_rate_lag1": { "min": 13.5, "max": 30.0, "latest": 18.0 },
    "usd_ghs_lag1": { "min": 5.7275, "max": 15.9889, "latest": 11.02374 },
    "usd_ghs_lag3": { "min": 5.7275, "max": 15.9889, "latest": 12.1443 },
    "inflation_lag1": { "min": 6.4, "max": 52.1, "latest": 6.4 }
  },
  "ui_inputs": {
    "policy_rate": {
      "feature": "policy_rate_lag1",
      "min": 13.5,
      "max": 30.0,
      "step": 0.25,
      "default": 18.0,
      "label": "Policy rate",
      "unit": "%"
    },
    "usd_ghs": {
      "feature": "usd_ghs_lag1",
      "min": 5.7275,
      "max": 15.9889,
      "step": 0.05,
      "default": 11.27835,
      "label": "USD/GHS exchange rate",
      "unit": "GHS per USD"
    },
    "inflation_lag1": {
      "feature": "inflation_lag1",
      "min": 6.4,
      "max": 52.1,
      "step": 0.1,
      "default": 5.4,
      "label": "Last month's inflation",
      "unit": "%"
    }
  },
  "test_metrics": {
    "persistence": {
      "r2_test": 0.932314,
      "mae_test": 1.266667,
      "rmse_test": 1.63758
    },
    "linear_regression": {
      "r2_test": 0.720429,
      "mae_test": 2.68356,
      "rmse_test": 3.328112
    },
    "random_forest": {
      "r2_test": -0.611595,
      "mae_test": 6.079292,
      "rmse_test": 7.990616
    }
  },
  "latest_observation": {
    "date": "2025-12-01",
    "policy_rate": 18.0,
    "usd_ghs": 11.27835,
    "inflation_lag1": 5.4
  }
}
```

### `POST /predict`

Request:

```json
{
  "policy_rate": 18.0,
  "usd_ghs": 11.27835,
  "inflation_lag1": 5.4
}
```

Response:

```json
{
  "persistence": 5.4,
  "linear_regression": 8.348235203509669,
  "random_forest": 22.268,
  "input_warnings": [
    "inflation_lag1 = 5.40 is outside the training range [6.40, 52.10]."
  ]
}
```

- A valid request returns all three predictions.
- Missing fields or invalid values return HTTP 422.
- `input_warnings` must be displayed verbatim; warnings do not block predictions.
- The frontend must not zero-fill missing inputs or silently substitute values.

### Historical inflation data

Path: `frontend/public/historical_inflation.json`

Shape:

```json
[
  { "date": "2021-04-01", "value": 10.3 },
  { "date": "2021-05-01", "value": 10.4 }
]
```

Generate it from verified data with:

```bash
python backend/prepare_artefacts.py
```

Do not hand-write or invent this file.

---

## 3. Stack and prerequisites

| Layer | Choice |
|---|---|
| Build tool | Vite |
| UI | React + TypeScript |
| Language mode | Strict TypeScript; no `any` in prediction types |
| Charts | Recharts |
| Styling | Tailwind configuration supplied by project owner; no palette values are included in this document |
| HTTP | Native `fetch` |
| State | Local React state and effects; no Redux |

Suggested dependency set (add Tailwind packages when the owner supplies the config):

```json
{
  "dependencies": {
    "react": "19.3.1",
    "react-dom": "19.3.1",
    "recharts": "3.11.3"
  },
  "devDependencies": {
    "@types/react": "19.3.3",
    "@types/react-dom": "19.3.0",
    "@vitejs/plugin-react": "6.3.1",
    "typescript": "7.0.2",
    "vite": "8.4.1"
  }
}
```

Node.js 24+ and npm 11+ are available in the current environment.

---

## 4. Required file tree

```text
frontend/
├── .env.example
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── public/
│   └── historical_inflation.json
└── src/
    ├── main.tsx
    ├── App.tsx
    ├── api.ts
    ├── types.ts
    ├── format.ts
    ├── styles.css                 # Tailwind entry / project styles
    └── components/
        ├── ModelContextBanner.tsx
        ├── InputPanel.tsx
        ├── PredictionCards.tsx
        ├── WarningBanner.tsx
        ├── HistoricalChart.tsx
        └── InterpretationPanel.tsx
```

If Tailwind requires additional config files, add them according to the owner-supplied code. Do not create a separate color system.

---

## 5. Configuration

`.env.example`:

```bash
VITE_API_BASE_URL=http://localhost:8000
```

`vite.config.ts`:

- Enable the React plugin.
- Set the dev server port to `5173`.
- Do not proxy API requests in a way that hides the declared base URL.

`tsconfig.json`:

- `strict: true`
- `noUnusedLocals: true`
- `noUnusedParameters: true`
- `noFallthroughCasesInSwitch: true`
- `moduleResolution: "Bundler"`
- `jsx: "react-jsx"`
- `types: ["vite/client"]`

`index.html` must include a meaningful title and the `#root` element.

---

## 6. TypeScript types

`src/types.ts` must define, at minimum:

```ts
export interface PredictionRequest {
  policy_rate: number;
  usd_ghs: number;
  inflation_lag1: number;
}

export interface PredictionResponse {
  persistence: number;
  linear_regression: number;
  random_forest: number;
  input_warnings: string[];
}

export interface ModelMetrics {
  r2_test: number;
  mae_test: number;
  rmse_test: number;
}

export interface FeatureRange {
  min: number;
  max: number;
  latest: number;
}

export interface UiInput {
  feature: string;
  min: number;
  max: number;
  step: number;
  default: number;
  label: string;
  unit: string;
}

export interface RequestFeatureMapping {
  source: "request";
  input: string;
}

export interface RecentFxFeatureMapping {
  source: "recent_fx";
  index: number;
}

export type FeatureMapping = RequestFeatureMapping | RecentFxFeatureMapping;

export interface LatestObservation {
  date: string;
  policy_rate: number;
  usd_ghs: number;
  inflation_lag1: number;
}

export interface Metadata {
  features: string[];
  target: string;
  train_start: string;
  train_end: string;
  test_start: string;
  test_end: string;
  feature_mapping: Record<string, FeatureMapping>;
  feature_ranges: Record<string, FeatureRange>;
  ui_inputs: {
    policy_rate: UiInput;
    usd_ghs: UiInput;
    inflation_lag1: UiInput;
  };
  test_metrics: {
    persistence: ModelMetrics;
    linear_regression: ModelMetrics;
    random_forest: ModelMetrics;
  };
  latest_observation: LatestObservation;
}

export interface HistoricalPoint {
  date: string;
  value: number;
}
```

No `any` is allowed in these prediction and metadata types.

---

## 7. API layer

`src/api.ts` must expose:

```ts
getMetadata(signal?: AbortSignal): Promise<Metadata>
predict(payload: PredictionRequest, signal?: AbortSignal): Promise<PredictionResponse>
getHistoricalInflation(signal?: AbortSignal): Promise<HistoricalPoint[]>
```

Requirements:

- Read the base URL from `import.meta.env.VITE_API_BASE_URL`, falling back to `http://localhost:8000`.
- Send `Accept: application/json`.
- Send `Content-Type: application/json` for predictions.
- On non-2xx responses, extract FastAPI’s `detail` when available and throw a readable `Error`.
- Validate that `historical_inflation.json` is an array with `{ date: string, value: number }` rows.
- Do not use `any`; use `unknown` plus narrowing for parsed JSON.

---

## 8. App state and interaction

`App.tsx` owns:

| State | Purpose |
|---|---|
| `metadata` | Loaded `/metadata` payload |
| `historical` | Loaded historical inflation points |
| `inputs` | Current `PredictionRequest` values |
| `prediction` | Latest `PredictionResponse` |
| `loading` | Initial metadata/history load |
| `predicting` | Debounced prediction request in flight |
| `error` | Initial-load or prediction error message |

### Initial load

1. Call `getMetadata()` and `getHistoricalInflation()` in parallel.
2. Set inputs from `metadata.latest_observation`:
   - `policy_rate`
   - `usd_ghs`
   - `inflation_lag1`
3. If either request fails, show an explicit error with instructions to start the API on port 8000.
4. Abort in-flight requests on unmount.

### Prediction updates

- Debounce input changes by approximately **300 ms**.
- On every change, POST the current `inputs` to `/predict`.
- Abort the previous request when a new change arrives.
- Keep the last successful prediction visible while a new request is in flight; show an “Updating…” state.
- On failure, clear the prediction and show the error.
- Warnings must come from the API response; do not calculate warnings only in the frontend.

### Input defaults

Use `metadata.latest_observation`, not hardcoded numbers:

```ts
{
  policy_rate: metadata.latest_observation.policy_rate,
  usd_ghs: metadata.latest_observation.usd_ghs,
  inflation_lag1: metadata.latest_observation.inflation_lag1
}
```

The default `inflation_lag1` is 5.4, which is below the training minimum of 6.4. The warning banner should therefore be visible on first load for the default state. This is expected and must not be hidden.

---

## 9. Component specifications

### `ModelContextBanner.tsx`

One line, generated from `/metadata`:

> Model trained on {train_start}–{train_end}. Test metrics: LR R² = {…}, MAE = {…}; RF R² = {…}, MAE = {…}; Persistence R² = {…}, MAE = {…}.

Use three decimal places for metrics. Do not hardcode the numbers.

### `InputPanel.tsx`

Exactly three controls:

1. **Policy rate** — range slider, bounds/step from `ui_inputs.policy_rate`.
2. **USD/GHS exchange rate** — range slider, bounds/step from `ui_inputs.usd_ghs`.
3. **Last month's inflation** — number input, bounds/step from `ui_inputs.inflation_lag1`, prefilled from metadata.

Show current values and units. Show the min/max range beneath sliders. Add a short note explaining the lag mapping:

> Policy rate and USD/GHS enter as current-month values and are used as lag 1 for the next-month target. USD/GHS lag 3 is taken from the prepared monthly history, not from a fourth control.

Do not add a fourth control.

### `PredictionCards.tsx`

Three cards in this order:

1. Persistence
2. Linear Regression
3. Random Forest

Each shows the prediction to **two decimal places** with a percent sign. Show an em dash (`—`) when no prediction is available. Include an “Updating…” state.

### `WarningBanner.tsx`

- Render only when `input_warnings.length > 0`.
- Heading: “Outside the training range”.
- Display every warning string from the API verbatim.
- Make clear that predictions still run but are extrapolations.

### `HistoricalChart.tsx`

- Recharts line of `historical_inflation.json`.
- Three prediction markers at the next month after `latest_observation.date`.
- The next month is computed, not hardcoded: 2025-12-01 → 2026-01-01.
- Historical line and prediction points must have distinct names in the legend.
- Y-axis label: “Inflation, y/y (%)”.
- X-axis labels formatted as short month + year.
- Do not draw a continuous forecast line through the prediction points.

### `InterpretationPanel.tsx`

Render this exact text:

> Model comparison, not a single “best” forecast: the persistence baseline is the strongest performer on the holdout, Linear Regression is the better of the two estimated models, and Random Forest does not show a material non-linear advantage. Use the cards as a comparison of assumptions and errors, not as a precise forecast of the next CPI print.

### Footer

Render this exact text:

> Sources: Bank of Ghana (policy rate, USD/GHS interbank mid rate); Ghana Statistical Service via IMF/StatsGH CPI tracker (headline CPI inflation). StatsGH compilation licensed CC BY 4.0; original publisher terms apply. Predictions are model-based and not official forecasts.

---

## 10. Page composition

Suggested order:

1. Hero / title
2. Model-context banner
3. Two-column main area:
   - Left: input panel
   - Right: warning banner + prediction cards
4. Historical chart
5. Interpretation panel
6. Source footer

Responsive behavior:

- Two columns on wide screens.
- Single column below approximately 900 px.
- Prediction cards stack below approximately 620 px.
- Inputs and text remain readable at 320 px width.

---

## 11. Styling — supplied font and design system

Tailwind CSS v4 is the styling layer. The design system is supplied by the project owner:

```css
@theme {
  /* Fonts */
  --font-sans: "Inter", system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, monospace;

  /* Core palette (Tailwind defaults) */
  --color-slate-50:  #f8fafc;
  --color-slate-400: #94a3b8;
  --color-slate-800: #1e293b;
  --color-slate-900: #0f172a;
  --color-slate-950: #020617;

  --color-indigo-400: #818cf8;
  --color-indigo-500: #6366f1;
  --color-indigo-600: #4f46e5;

  --color-emerald-500: #10b981;
  --color-amber-500:   #f59e0b;
  --color-rose-500:    #f43f5e;
}
```

Implementation rules:

- Import Tailwind with `@import "tailwindcss";` in `src/styles.css`, followed by the exact `@theme` block above.
- Load Inter and JetBrains Mono locally through `@fontsource-variable/inter` and `@fontsource-variable/jetbrains-mono`.
- Use the supplied Tailwind color utilities and font tokens; do not add a second palette.
- Keep all supplied theme code exactly as provided unless a defect requires adjustment.
- Use the dark slate background with indigo interaction accents and emerald/indigo/amber model colours.

**Handoff:** received. Do not replace these tokens with ad-hoc hex values.

---

## 12. Accessibility and UX requirements

- Every input has a visible `<label>` linked by `htmlFor`/`id`.
- Slider outputs are associated with their inputs.
- Error messages use `role="alert"`.
- Warnings and prediction updates are announced politely (`aria-live="polite"`).
- The chart has a visible heading and descriptive text; do not rely on color alone.
- Buttons/controls have visible focus states.
- Loading, empty, and error states are explicit.
- No text is placed inside images.
- The app remains usable with keyboard-only navigation.

---

## 13. Error and loading states

### Initial loading

Show a clear loading state while metadata and history load.

### Initial failure

Show the error message and instruct the user to start the FastAPI service on port 8000, then refresh.

### Prediction failure

Keep the page usable, clear the prediction cards, and show the readable API error.

### Missing historical file

Show a clear error; do not render an empty chart as if it were valid.

---

## 14. Build, run, and verification

From `frontend/`:

```bash
npm install
npm run dev
npm run build
```

Acceptance checks:

- [ ] `npm run build` passes with TypeScript strict mode.
- [ ] No `any` in `types.ts` or prediction response handling.
- [ ] `/metadata` drives feature order, ranges, defaults, and metrics.
- [ ] `/predict` is called after ~300 ms debounce and aborts stale requests.
- [ ] All three cards update.
- [ ] Warnings appear verbatim and do not block predictions.
- [ ] Default state shows the expected `inflation_lag1` extrapolation warning.
- [ ] Historical chart renders and adds three next-month points.
- [ ] Exact interpretation and footer text are present.
- [ ] Layout works at 320 px, 768 px, and desktop widths.
- [ ] Backend CORS requests from `localhost:5173` succeed.
- [ ] No LLM, chatbot, retraining, invented data, or silent defaults.

From the repository root, the backend tests and full suite must still pass:

```bash
.venv/bin/python -m pytest backend/tests -q
.venv/bin/python -m pytest -q
```

---

## 15. Implementation order

1. Create the Vite + React + TypeScript scaffold and strict config.
2. Add `types.ts`, `format.ts`, and `api.ts`.
3. Add the Tailwind/palette handoff when supplied.
4. Build `ModelContextBanner`, `InputPanel`, `PredictionCards`, and `WarningBanner`.
5. Build `HistoricalChart`.
6. Build `InterpretationPanel` and the footer.
7. Wire `App.tsx` state, initial load, debounce, and error handling.
8. Run the backend and frontend together; verify predictions and warnings.
9. Run `npm run build` and the full backend test suite.
10. Update `README.md` and `ROADMAP.md` with the final run instructions.

---

## 16. Definition of done

- `frontend/` exists at the path above with all required source files.
- The app loads metadata and historical data from real artefacts.
- Three controls produce three predictions through the FastAPI service.
- Warnings, model context, chart, interpretation, and footer match this document.
- TypeScript strict build passes.
- Backend tests remain green.
- Palette/Tailwind code is integrated only after the owner supplies it.
- No frontend code is added to the model or backend layers.

---

## 17. Open handoff items

- [x] Project owner supplied the color palette and font/design tokens.
- [x] Tailwind configuration/theme supplied; Tailwind v4 replaces the earlier plain-CSS constraint for this phase.
- [ ] Explicit go-ahead to scaffold the frontend.
- [ ] Generate `frontend/public/historical_inflation.json` when frontend implementation begins.

**Current state:** no `frontend/` source files exist. Only `FRONTEND.md` has been updated.
