source("R/input.R")
# A temporary copy for the independent arithmetic check, only after scoring.
write.csv(load_square(),commandArgs(TRUE)[1],row.names=FALSE)
