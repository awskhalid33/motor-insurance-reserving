source("R/input.R")
source("R/forecast.R")
options(digits=15,scipen=40)
dest <- commandArgs(TRUE)[1]
x <- load_square()
a <- fit_all(x)
for (nm in names(a)) write.csv(a[[nm]],file.path(dest,paste0(nm,".csv")),row.names=FALSE)
print(a$diagnostics,digits=6,row.names=FALSE)
print(subset(a$members,Book=="Case"),row.names=FALSE)
for (y in 1995:1997) {
  altered <- x
  future <- x$DevelopmentYear > y
  altered[future,c("CumulativePaid","CumulativeIncurred","IBNR","NetEP","CededEP",
                   "DirectEP","Company","Single")] <- NA
  require_ok(identical(fit_at(altered,y),fit_at(x,y)),"Forecast changed with hidden outcomes")
}
cat("Three historical masking checks passed. No future amounts scored in the fit.\n")
