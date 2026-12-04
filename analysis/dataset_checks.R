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

test <- full_join(repeat_issues, repeats, by = c("patient_id", "repeat_id"))

