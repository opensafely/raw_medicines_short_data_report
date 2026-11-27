# import librarys
library(here)
library(arrow)
library(tidyverse)
library(ggplot2)
library(lubridate)
library(scales)

# import dataset
df <- read_feather(here::here("output", "extract", "dataset.arrow"))
issues <- read_feather(here::here("output", "extract", "issues.arrow"))
repeats <- read_feather(here::here("output", "extract", "repeats.arrow"))
