# import librarys
library(here)
library(arrow)
library(tidyverse)
library(lubridate)

# import dataset
df <- read_feather(here::here("output", "extract", "dataset.arrow"))
issues_full <- read_feather(here::here("output", "extract", "issues.arrow"))
repeat_issues <- issues_full %>% 
  filter(repeat_id != -1)
issues <- issues_full %>% 
  filter(consultation_date >= ymd("2025-01-01"))
repeats <- read_feather(here::here("output", "extract", "repeats.arrow"))

full <- full_join(repeat_issues, repeats, by = c("patient_id", "repeat_id", "medication_type")) %>% 
  select(patient_id, medication_type, repeat_id, everything()) %>% 
  full_join(df, by = "patient_id")

# skim the data
capture.output(
  full %>%
    skimr::skim_without_charts(),
  file = here::here("output", "joined_dataset_skim.txt"),
  split = FALSE
)
capture.output(
  issue_full %>%
    skimr::skim_without_charts(),
  file = here::here("output", "issues_dataset_skim.txt"),
  split = FALSE
)
capture.output(
  repeat_issues %>%
    skimr::skim_without_charts(),
  file = here::here("output", "repeat_issues_dataset_skim.txt"),
  split = FALSE
)
capture.output(
  issues %>%
    skimr::skim_without_charts(),
  file = here::here("output", "incident_issues_dataset_skim.txt"),
  split = FALSE
)
capture.output(
  repeats %>%
    skimr::skim_without_charts(),
  file = here::here("output", "repeats_dataset_skim.txt"),
  split = FALSE
)