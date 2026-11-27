
import pandas as pd
import numpy as np

rng = np.random.default_rng(42)

# Load tables
meds = pd.read_csv('dummy_tables/medications_raw.csv')
rep_meds = pd.read_csv('dummy_tables/repeat_medications_raw.csv')

# Define study period
index_date = pd.Timestamp('2025-01-01')
last_date = pd.Timestamp('2025-12-31')

# Load eligible dm+d codes from the ehrQL codelist
acute_codes = (
    pd.read_csv('codelists/user-chriswood-example-acute-medications.csv')['code']
    .dropna()
    .tolist()
)

def random_dates(n, start, end):
    """Generate random dates within an inclusive date range."""
    offsets = rng.integers(0, (end - start).days + 1, size=n)
    return start + pd.to_timedelta(offsets, unit='D')

# Generate valid dm+d codes for both tables
meds['dmd_code'] = rng.choice(acute_codes, size=len(meds))
rep_meds['dmd_code'] = rng.choice(acute_codes, size=len(rep_meds))

# Generate medication issue dates
meds['date'] = random_dates(len(meds), index_date, last_date)

# Generate repeat medication dates
rep_meds['date'] = random_dates(len(rep_meds), index_date, last_date)

# Generate repeat start dates on or before their record dates
start_offsets = rng.integers(0, 91, size=len(rep_meds))
rep_meds['start_date'] = (
    rep_meds['date'] - pd.to_timedelta(start_offsets, unit='D')
)

# Generate repeat end dates on or after their record dates
end_offsets = rng.integers(0, 91, size=len(rep_meds))
rep_meds['end_date'] = (
    rep_meds['date'] + pd.to_timedelta(end_offsets, unit='D')
)

# Generate non-negative repeat medication IDs
meds['repeat_medication_id'] = rng.integers(
    0, 1_000_000, size=len(meds)
)
rep_meds['repeat_medication_id'] = rng.integers(
    0, 1_000_000, size=len(rep_meds)
)

# Replace approximately 20% with -1 in medications only
meds.loc[
    rng.random(len(meds)) < 0.20,
    'repeat_medication_id'
] = -1

# Ensure medication statuses survive the ehrQL filter
for df in [meds, rep_meds]:
    df.loc[df['medication_status'] == 6, 'medication_status'] = 0

# Preserve integer-like columns
int_columns = [
    'consultation_id',
    'medication_status',
    'repeat_medication_id',
]

for df in [meds, rep_meds]:
    for col in int_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col], errors='coerce'
            ).astype('Int64')

# Format dates for CSV
meds['date'] = meds['date'].dt.strftime('%Y-%m-%d')

for col in ['date', 'start_date', 'end_date']:
    rep_meds[col] = rep_meds[col].dt.strftime('%Y-%m-%d')

# Save updated tables
meds.to_csv('dummy_tables/medications_raw.csv', index=False)
rep_meds.to_csv(
    'dummy_tables/repeat_medications_raw.csv', index=False
)
