source("R/input.R")
source("R/score.R")
options(digits=15,scipen=40)
dest <- commandArgs(TRUE)[1]
read_fit <- function(n) read.csv(file.path(dest,paste0(n,".csv")),stringsAsFactors=FALSE)
saved <- list(forecast=read_fit("forecast"),members=read_fit("members"))
result <- score_all(load_square(),saved)
for (nm in names(result)) write.csv(result[[nm]],file.path(dest,paste0(nm,".csv")),row.names=FALSE)
print(subset(result$summary,Cutoff==1997 & Book=="Case" & Cohort=="Youngest2"),
      row.names=FALSE,digits=7)
