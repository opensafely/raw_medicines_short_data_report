# import librarys
library(here)
library(arrow)
library(tidyverse)
library(ggplot2)
library(lubridate)
library(scales)

# import dataset
df <- read_feather(here::here("output", "extract", "dataset.arrow"))
issues_full <- read_feather(here::here("output", "extract", "issues.arrow"))
repeat_issues <- issues_full %>% 
  filter(repeat_id != -1)
issues <- issues_full %>% 
  filter(consultation_date >= ymd("2025-01-01"))
repeats <- read_feather(here::here("output", "extract", "repeats.arrow"))

#test <- full_join(repeat_issues, repeats, by = c("patient_id", "repeat_id", "medication_type")) %>% 
#  select(patient_id, medication_type, repeat_id, everything())

# join datasets
issues_full_df <- full_join(df, issues_full, by = "patient_id")
repeat_issues_df <- full_join(df, issues_full, by = "patient_id")
incident_issues_df <- full_join(df, issues, by = "patient_id")
repeats_df <- full_join(df, issues, by = "patient_id")

# table 2:
