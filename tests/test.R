source("R/input.R")
source("R/forecast.R")
source("R/score.R")
checks <- 0
check <- function(ok, label) {
  checks <<- checks+1L
  require_ok(ok,paste("FAILED",label))
}
near <- function(a,b) isTRUE(all.equal(as.numeric(a),as.numeric(b),tolerance=1e-9))
fails <- function(x) inherits(try(x,silent=TRUE),"try-error")
z <- expand.grid(Lag=1:10,AccidentYear=1988:1997,GroupCode=1:5)
z$DevelopmentYear <- z$AccidentYear+z$Lag-1
z$Single <- as.integer(z$GroupCode!=5)
z$Company <- paste("Insurer",z$GroupCode)
z$NetEP <- c(120,120,90,100,5000)[z$GroupCode]
z$NetEP[z$GroupCode==4 & z$AccidentYear==1989] <- 0
z$DirectEP <- z$NetEP+20
z$CededEP <- 20
z$CumulativePaid <- z$NetEP*z$Lag/10
z$CumulativeIncurred <- z$NetEP
z$IBNR <- .4*(z$CumulativeIncurred-z$CumulativePaid)
validate_keys(z)
check(fails(validate_keys(rbind(z,z[1,]))),"duplicate")
check(fails(validate_keys(z[-2,])),"missing")
bad <- z
bad$DevelopmentYear[1] <- 1994
check(fails(validate_keys(bad)),"calendar")
bad <- z
bad$NetEP[1] <- bad$NetEP[1]+1
check(fails(snapshot(bad,1997)),"changing premium")
bad <- z
bad$CededEP[1] <- 0
check(fails(snapshot(bad,1997)),"unbalanced premium")
v <- snapshot(z,1997)
k <- choose_books(v)
check(k$Case==1 && identical(k$Peers,2:3),"tie break, group and zero premium")
b <- make_book(v,k$Case)
check(sum(!is.na(b$paid))==55 && sum(is.na(b$paid))==45,"mask")
check(near(rowSums(b$increments,na.rm=TRUE),12*(10:1)),"incremental")
check(near(b$premium,rep(120,10)),"one premium per AY")
check(near(b$reported[10,1],76.8),"reported incurred")
model <- project_book(b)
check(near(model$pattern$Link,(2:10)/(1:9)),"known pattern")
check(near(model$diagnostics$Prior,1),"BF prior")
check(model$diagnostics$CLTotalSE<1e-6,"deterministic Mack")
fc <- model$forecast
check(near(fc$EndPaid[fc$Method=="CL"],rep(120,10)),"CL")
check(near(fc$EndPaid[fc$Method=="BF"],rep(120,10)),"BF")
check(near(fc$NextPaid[fc$Method=="BF"],c(0,rep(12,9))),"one year BF")
check(near(fc$Remaining[fc$Method=="BF_low" & fc$Age==1],97.2),"relative prior")
a <- b$paid
a[1,1] <- 0
pat <- paid_pattern(a)
check(near(pat$Link[1],2.25) && is.na(mack_error(a,pat)$Total),"zero cell")
a[1,1] <- -1
check(fails(paid_pattern(a)),"negative level")
a[1:9,1] <- 0
check(fails(paid_pattern(a)),"empty denominator")
a <- b$paid
a[1,2] <- 9
check(near(paid_pattern(a)$Link[1],(8*24+9)/108),"keep recovery")
s <- fit_all(z)
t <- score_all(z,s)
check(max(abs(subset(t$by_year,Method %in% c("CL","BF") & Cutoff==1997)$Error))<1e-8,
      "known scores")
check(nrow(t$by_year)==384 && nrow(t$summary)==96,"coverage")
new <- z
new$CumulativePaid[new$GroupCode==1 & new$DevelopmentYear==1998 & new$AccidentYear==1997] <- 33
res <- score_all(new,s)
check(near(subset(res$by_year,Cutoff==1997 & Method=="CL" & AY==1997 &
                    Target=="Next" & Book=="Case")$Error,-9),"error sign")
for (year in 1995:1997) {
  original <- fit_at(z,year)
  alt <- z
  alt[alt$DevelopmentYear>year,c("NetEP","CumulativePaid","CumulativeIncurred","IBNR")] <- NA
  alt$Reserve1997 <- -999
  check(identical(original,fit_at(alt,year)),paste("masked",year))
  check(identical(original,fit_at(z[nrow(z):1,],year)),paste("order",year))
}
cat(checks,"synthetic checks passed.\n")
