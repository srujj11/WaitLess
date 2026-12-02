# WaitLess — 5-Step Local Demo Script

Run the full application locally with **no AWS account**:

### Step 1 — Start the seeded backend and frontend
Open two terminals at `f:\projectsu`:
```powershell
# Terminal 1 (seeded with queue "demo-clinic" owned by "dev-staff-1")
npm run dev:backend

# Terminal 2 (Vite dev server on http://localhost:5173)
npm run dev:frontend
```

### Step 2 — Open the Waiting-Room TV Board (Window 1)
Open `http://localhost:5173/board/demo-clinic`.
- Point out the high-contrast display: **NOW SERVING** (`—`), **NEXT UP** (`A-003`, `A-001`, `A-002` — token codes only, zero visitor names), **Enable chime** button (muted by default), and **Fullscreen** button.

### Step 3 — Join as a Visitor (Window 2 — resize to mobile width)
Open `http://localhost:5173/q/demo-clinic`.
- Enter your name (e.g. `Esha`), optionally tick priority assistance, and click **Get my token**.
- You land on `/t/<tokenId>` showing your big token code (`A-004`), live position, and estimated wait.

### Step 4 — Run the Queue as Staff (Window 3)
Open `http://localhost:5173/staff`.
- You redirect to `/staff/login` → sign in as **`dev-staff-1`**.
- Open **Dr. Rao** (`demo-clinic`) control panel.
- Click **Call next** (or press **`N`**): priority `A-003` moves to **Now serving**, and within 4–5 seconds the **TV Board** updates to `NOW SERVING A-003` (and chimes if enabled!).
- Click **Start** → **Complete** (or press **`C`**) to finish `A-003`, watching the **Summary Strip** (`Served today: 1`) and Esha's visitor screen update automatically.

### Step 5 — Test Edge Cases (Skip / Recall / Pause)
- Call `A-001`, click **Skip**, then **Recall** from the Skipped section.
- Open **Settings** on the queue card to test **Pause** / **Open** / **Close** confirmation.
