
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
# Assign acute medication issues (90%)
# --------------------------------------------------

acute_mask = rng.random(len(meds)) < 0.90

meds.loc[
    acute_mask, 'repeat_medication_id'
] = -1

# --------------------------------------------------
# Link 95% of non-acute issues within patients
# --------------------------------------------------

match_mask = (
    ~acute_mask &
    (rng.random(len(meds)) < 0.95) &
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
# Generate additional atorvastatin medication records
# --------------------------------------------------

# Load atorvastatin dm+d codes
atorvastatin_codes = (
    pd.read_csv(
        'codelists/user-chriswood-example-repeat-medications-atorvastatin.csv',
        dtype={'code': str}
    )['code']
    .dropna()
    .unique()
    .tolist()
)

if not atorvastatin_codes:
    raise ValueError("No atorvastatin dm+d codes found.")

# Number of additional atorvastatin repeat records
n_atorvastatin_repeats = 200

# Number of additional atorvastatin medication issues
n_atorvastatin_issues = 1000

# Sample patients already present in both tables
eligible_patients = np.intersect1d(
    meds['patient_id'].dropna().unique(),
    rep_meds['patient_id'].dropna().unique()
)

if len(eligible_patients) == 0:
    raise ValueError("No patients shared between the tables.")

# Generate additional repeat medication rows
atorvastatin_repeats = rep_meds.sample(
    n=n_atorvastatin_repeats,
    replace=True,
    random_state=42
).copy().reset_index(drop=True)

atorvastatin_repeats['patient_id'] = rng.choice(
    eligible_patients,
    size=n_atorvastatin_repeats
)

atorvastatin_repeats['dmd_code'] = rng.choice(
    atorvastatin_codes,
    size=n_atorvastatin_repeats
)

# Use a separate ID range from existing repeat records
atorvastatin_repeats['repeat_medication_id'] = np.arange(
    2_000_000,
    2_000_000 + n_atorvastatin_repeats
)

# Generate repeat medication dates
atorvastatin_repeats['date'] = random_dates(
    n_atorvastatin_repeats,
    index_date,
    last_date
)

atorvastatin_repeats['start_date'] = (
    atorvastatin_repeats['date'] -
    pd.to_timedelta(
        rng.integers(0, 91, n_atorvastatin_repeats),
        unit='D'
    )
)

atorvastatin_repeats['end_date'] = (
    atorvastatin_repeats['date'] +
    pd.to_timedelta(
        rng.integers(90, 366, n_atorvastatin_repeats),
        unit='D'
    )
)

# --------------------------------------------------
# Generate atorvastatin medication issues
# --------------------------------------------------

atorvastatin_meds = meds.sample(
    n=n_atorvastatin_issues,
    replace=True,
    random_state=43
).copy().reset_index(drop=True)

# 95% repeat issues, 5% acute issues
atorvastatin_acute_mask = (
    rng.random(n_atorvastatin_issues) < 0.05
)

# Sample atorvastatin repeat records for every issue
sampled_repeats = atorvastatin_repeats.sample(
    n=n_atorvastatin_issues,
    replace=True,
    random_state=44
).reset_index(drop=True)

# Ensure repeat issues match the same patient and dm+d code
atorvastatin_meds['patient_id'] = (
    sampled_repeats['patient_id'].to_numpy()
)

atorvastatin_meds['dmd_code'] = (
    sampled_repeats['dmd_code'].to_numpy()
)

atorvastatin_meds['repeat_medication_id'] = (
    sampled_repeats['repeat_medication_id'].to_numpy()
)

# Generate issue dates within the corresponding repeat period
repeat_start = sampled_repeats['start_date']
repeat_end = sampled_repeats['end_date']

date_offsets = (
    (repeat_end - repeat_start).dt.days.to_numpy()
)

random_offsets = np.array([
    rng.integers(0, days + 1)
    for days in date_offsets
])

atorvastatin_meds['date'] = (
    repeat_start +
    pd.to_timedelta(random_offsets, unit='D')
)

# Replace 5% of issues with acute prescriptions
atorvastatin_meds.loc[
    atorvastatin_acute_mask,
    'repeat_medication_id'
] = -1

# Give acute prescriptions independent dates
atorvastatin_meds.loc[
    atorvastatin_acute_mask,
    'date'
] = random_dates(
    atorvastatin_acute_mask.sum(),
    index_date,
    last_date
)

# --------------------------------------------------
# Append atorvastatin records to existing tables
# --------------------------------------------------

rep_meds = pd.concat(
    [rep_meds, atorvastatin_repeats],
    ignore_index=True
)

meds = pd.concat(
    [meds, atorvastatin_meds],
    ignore_index=True
)

# --------------------------------------------------
# Validate atorvastatin prescribing proportions
# --------------------------------------------------

atorvastatin_repeat_rate = (
    ~atorvastatin_acute_mask
).mean()

atorvastatin_acute_rate = (
    atorvastatin_acute_mask
).mean()

print(
    f"Atorvastatin repeat issues: "
    f"{atorvastatin_repeat_rate:.1%}"
)

print(
    f"Atorvastatin acute issues: "
    f"{atorvastatin_acute_rate:.1%}"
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
# Validate prescribing patterns by medication group
# --------------------------------------------------

meds['medication_group'] = np.where(
    meds['dmd_code'].astype(str).isin(atorvastatin_codes),
    'Atorvastatin',
    'Acute codelist'
)

summary = (
    meds.groupby('medication_group')
    .agg(
        total_issues=('repeat_medication_id', 'size'),
        acute_issues=(
            'repeat_medication_id',
            lambda x: (x == -1).sum()
        ),
        repeat_issues=(
            'repeat_medication_id',
            lambda x: (x != -1).sum()
        )
    )
)

summary['acute_pct'] = (
    100 * summary['acute_issues'] / summary['total_issues']
).round(1)

summary['repeat_pct'] = (
    100 * summary['repeat_issues'] / summary['total_issues']
).round(1)

print("\nPrescribing patterns by medication group:")
print(summary)

# Remove temporary column before saving
meds = meds.drop(columns=['medication_group'])

# --------------------------------------------------
# Validate repeat medication linkage and 2025 data
# --------------------------------------------------

study_start = pd.Timestamp('2025-01-01')
study_end = pd.Timestamp('2025-12-31')

# Identify medication groups
meds['medication_group'] = np.where(
    meds['dmd_code'].astype(str).isin(atorvastatin_codes),
    'Atorvastatin',
    'Acute codelist'
)

# Join non-acute medication issues to repeat records
non_acute = meds.loc[
    meds['repeat_medication_id'] != -1
].copy()

linked = non_acute.merge(
    rep_meds[
        [
            'repeat_medication_id',
            'patient_id',
            'dmd_code',
            'start_date',
            'end_date'
        ]
    ],
    on='repeat_medication_id',
    how='left',
    suffixes=('_med', '_repeat'),
    indicator=True,
    validate='many_to_one'
)

# --------------------------------------------------
# Check repeat medication linkage
# --------------------------------------------------

linked['has_repeat_record'] = (
    linked['_merge'] == 'both'
)

matched = linked.loc[
    linked['has_repeat_record']
].copy()

if len(matched) > 0:

    patient_match_rate = (
        matched['patient_id_med'] ==
        matched['patient_id_repeat']
    ).mean()

    dmd_match_rate = (
        matched['dmd_code_med'].astype(str) ==
        matched['dmd_code_repeat'].astype(str)
    ).mean()

    print("\nRepeat medication linkage:")
    print(f"Patient ID matching: {patient_match_rate:.1%}")
    print(f"dm+d code matching: {dmd_match_rate:.1%}")

    assert patient_match_rate == 1.0, (
        "Some repeat IDs link to different patients."
    )

# Percentage of non-acute issues linked to repeat records
linkage_rate = linked['has_repeat_record'].mean()

print(f"Non-acute issues with repeat record: {linkage_rate:.1%}")

# --------------------------------------------------
# Check dates of linked repeat medication issues
# --------------------------------------------------

if len(matched) > 0:

    matched['date'] = pd.to_datetime(matched['date'])
    matched['start_date'] = pd.to_datetime(matched['start_date'])
    matched['end_date'] = pd.to_datetime(matched['end_date'])

    valid_dates = (
        (matched['date'] >= matched['start_date']) &
        (matched['date'] <= matched['end_date'])
    )

    print(
        f"Issues within repeat start/end dates: "
        f"{valid_dates.mean():.1%}"
    )

# --------------------------------------------------
# Validate prescribing patterns during 2025
# --------------------------------------------------

meds_2025 = meds.loc[
    meds['date'].between(study_start, study_end)
].copy()

summary_2025 = (
    meds_2025.groupby('medication_group')
    .agg(
        total_issues=('repeat_medication_id', 'size'),
        acute_issues=(
            'repeat_medication_id',
            lambda x: (x == -1).sum()
        ),
        repeat_issues=(
            'repeat_medication_id',
            lambda x: (x != -1).sum()
        )
    )
)

summary_2025['acute_pct'] = (
    100 *
    summary_2025['acute_issues'] /
    summary_2025['total_issues']
).round(1)

summary_2025['repeat_pct'] = (
    100 *
    summary_2025['repeat_issues'] /
    summary_2025['total_issues']
).round(1)

print("\nPrescribing patterns during 2025:")
print(summary_2025.to_string())

# --------------------------------------------------
# Validate linkage specifically during 2025
# --------------------------------------------------

linked_2025 = linked.loc[
    linked['date'].between(study_start, study_end)
].copy()

print("\nRepeat medication linkage during 2025:")

if len(linked_2025) > 0:

    for group, group_data in linked_2025.groupby(
        'medication_group'
    ):

        group_matched = group_data.loc[
            group_data['has_repeat_record']
        ]

        print(f"\n{group}:")
        print(f"Non-acute issues: {len(group_data)}")
        print(
            f"Linked to repeat record: "
            f"{group_data['has_repeat_record'].mean():.1%}"
        )

        if len(group_matched) > 0:

            patient_rate = (
                group_matched['patient_id_med'] ==
                group_matched['patient_id_repeat']
            ).mean()

            dmd_rate = (
                group_matched['dmd_code_med'].astype(str) ==
                group_matched['dmd_code_repeat'].astype(str)
            ).mean()

            print(f"Patient ID matching: {patient_rate:.1%}")
            print(f"dm+d code matching: {dmd_rate:.1%}")

else:
    print("No non-acute medication issues in 2025.")

# Remove temporary column before saving
meds = meds.drop(columns=['medication_group'])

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
