
import pandas as pd
import numpy as np

rng = np.random.default_rng(42)

# --------------------------------------------------
# Load tables
# --------------------------------------------------

meds = pd.read_csv('dummy_tables/medications_raw.csv')
rep_meds = pd.read_csv('dummy_tables/repeat_medications_raw.csv')

# Define date range
index_date = pd.Timestamp('2010-01-01')
last_date = pd.Timestamp('2025-12-31')

# Load eligible dm+d codes
acute_codes = (
    pd.read_csv(
        'codelists/user-chriswood-example-acute-medications.csv',
        dtype={'code': str}
    )['code']
    .dropna()
    .unique()
    .tolist()
)

if len(acute_codes) < 2:
    raise ValueError("At least two dm+d codes are required.")

# --------------------------------------------------
# Generate dates
# --------------------------------------------------

def random_dates(n, start, end):
    """Generate random dates within an inclusive range."""
    offsets = rng.integers(
        0, (end - start).days + 1, size=n
    )
    return start + pd.to_timedelta(offsets, unit='D')


meds['date'] = random_dates(
    len(meds), index_date, last_date
)

rep_meds['date'] = random_dates(
    len(rep_meds), index_date, last_date
)

# Generate repeat start dates before or on record date
start_offsets = rng.integers(
    0, 91, size=len(rep_meds)
)

rep_meds['start_date'] = (
    rep_meds['date'] -
    pd.to_timedelta(start_offsets, unit='D')
)

# Generate repeat end dates after or on record date
end_offsets = rng.integers(
    0, 91, size=len(rep_meds)
)

rep_meds['end_date'] = (
    rep_meds['date'] +
    pd.to_timedelta(end_offsets, unit='D')
)

# --------------------------------------------------
# Generate dm+d codes
# --------------------------------------------------

meds['dmd_code'] = rng.choice(
    acute_codes, size=len(meds)
)

rep_meds['dmd_code'] = rng.choice(
    acute_codes, size=len(rep_meds)
)

# --------------------------------------------------
# Generate repeat medication IDs
# --------------------------------------------------

# Unique IDs for repeat medication records
rep_meds['repeat_medication_id'] = rng.choice(
    np.arange(0, 1_000_000),
    size=len(rep_meds),
    replace=False
)

# Independent IDs for medication issues
# Separate range prevents accidental matches
meds['repeat_medication_id'] = rng.integers(
    1_000_000, 2_000_000, size=len(meds)
)

# --------------------------------------------------
# Assign acute medication issues (20%)
# --------------------------------------------------

acute_mask = rng.random(len(meds)) < 0.20

meds.loc[
    acute_mask, 'repeat_medication_id'
] = -1

# --------------------------------------------------
# Link 70% of non-acute issues within patients
# --------------------------------------------------

match_mask = (
    ~acute_mask &
    (rng.random(len(meds)) < 0.70) &
    meds['patient_id'].isin(rep_meds['patient_id'])
)

# Process each patient separately
for patient_id, patient_meds in (
    meds.loc[match_mask].groupby('patient_id')
):

    # Repeat records belonging to this patient
    patient_repeats = rep_meds.loc[
        rep_meds['patient_id'] == patient_id
    ]

    # Sample repeat records with replacement
    sampled_repeats = patient_repeats.sample(
        n=len(patient_meds),
        replace=True,
        random_state=int(
            rng.integers(0, 1_000_000)
        )
    )

    # Assign matching repeat IDs
    meds.loc[
        patient_meds.index,
        'repeat_medication_id'
    ] = sampled_repeats[
        'repeat_medication_id'
    ].to_numpy()

    # Select 75% to match dm+d codes
    dmd_match_mask = (
        rng.random(len(patient_meds)) < 0.75
    )

    matched_indices = (
        patient_meds.index[dmd_match_mask]
    )

    unmatched_indices = (
        patient_meds.index[~dmd_match_mask]
    )

    sampled_codes = (
        sampled_repeats['dmd_code'].to_numpy()
    )

    # Assign matching dm+d codes
    meds.loc[
        matched_indices, 'dmd_code'
    ] = sampled_codes[dmd_match_mask]

    # Assign deliberately different codes to 25%
    for idx, repeat_code in zip(
        unmatched_indices,
        sampled_codes[~dmd_match_mask]
    ):

        alternative_codes = [
            code for code in acute_codes
            if code != repeat_code
        ]

        meds.loc[idx, 'dmd_code'] = rng.choice(
            alternative_codes
        )

# --------------------------------------------------
# Ensure medication statuses survive ehrQL filtering
# --------------------------------------------------

for df in [meds, rep_meds]:
    if 'medication_status' in df.columns:
        df.loc[
            df['medication_status'] == 6,
            'medication_status'
        ] = 0

# --------------------------------------------------
# Preserve integer-like columns
# --------------------------------------------------

int_columns = [
    'consultation_id',
    'medication_status',
    'repeat_medication_id',
]

for df in [meds, rep_meds]:
    for col in int_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col],
                errors='coerce'
            ).astype('Int64')

# --------------------------------------------------
# Validate repeat medication matching
# --------------------------------------------------

# Join medication issues to repeat records by ID
linked = meds.loc[
    meds['repeat_medication_id'] >= 0
].merge(
    rep_meds[
        [
            'repeat_medication_id',
            'patient_id',
            'dmd_code'
        ]
    ],
    on='repeat_medication_id',
    how='inner',
    suffixes=('_med', '_repeat')
)

if len(linked) > 0:

    # Check patient IDs match
    patient_match_rate = (
        linked['patient_id_med'] ==
        linked['patient_id_repeat']
    ).mean()

    # Check dm+d codes match
    dmd_match_rate = (
        linked['dmd_code_med'] ==
        linked['dmd_code_repeat']
    ).mean()

    print(
        f"Patient ID matching: "
        f"{patient_match_rate:.1%}"
    )

    print(
        f"dm+d code matching: "
        f"{dmd_match_rate:.1%}"
    )

    assert patient_match_rate == 1.0, (
        "Some linked repeat IDs belong to "
        "different patients."
    )

# Report acute issue proportion
acute_rate = (
    meds['repeat_medication_id'] == -1
).mean()

print(f"Acute medication issues: {acute_rate:.1%}")

# --------------------------------------------------
# Format dates
# --------------------------------------------------

meds['date'] = (
    meds['date'].dt.strftime('%Y-%m-%d')
)

for col in ['date', 'start_date', 'end_date']:
    rep_meds[col] = (
        rep_meds[col].dt.strftime('%Y-%m-%d')
    )

# --------------------------------------------------
# Save updated tables
# --------------------------------------------------

meds.to_csv(
    'dummy_tables/medications_raw.csv',
    index=False
)

rep_meds.to_csv(
    'dummy_tables/repeat_medications_raw.csv',
    index=False
)

print("Dummy tables updated successfully.")
