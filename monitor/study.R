# Retrospective calendar comparison. Use one common window length.
source("R/input.R")
source("R/forecast.R")
out <- commandArgs(TRUE)[1]
x <- load_square()
bind <- function(x) do.call(rbind,x)
save_csv <- function(x,name) write.csv(x,file.path(out,paste0(name,".csv")),row.names=FALSE)
eq <- function(a,b) stopifnot(length(a)==length(b),max(abs(a-b))<1e-6)

window_fit <- function(raw,year,n) {
  v <- snapshot(raw,year)
  v <- v[v$AccidentYear>year-n,]
  ids <- unname(unlist(choose_books(v)))
  bind(lapply(ids,function(id) {
    a <- v[v$GroupCode==id,]
    C <- matrix(NA_real_,n,n)
    C[cbind(a$AccidentYear-year+n,a$Lag)] <- a$CumulativePaid
    stopifnot(all(is.na(C)==(row(C)+col(C)>n+1)))
    if(min(C,na.rm=TRUE)<=0) return(NULL)
    pat <- paid_pattern(C)
    s <- mack_error(C,pat)
    if(!is.finite(s$Total) || s$Total<=0) return(NULL)
    paid <- C[cbind(1:n,n:1)]
    cl <- paid*(c(1,cumprod(rev(pat$Link)))-1)
    # Verify aggregate error independently via a forward recursion.
    balance <- variance <- 0
    for(k in seq_len(n-1)) {
      balance <- balance+paid[n-k+1]
      variance <- variance*pat$Link[k]^2+pat$MackVariance[k]*balance*(1+balance/pat$MatchedPaid[k])
      balance <- balance*pat$Link[k]
    }
    eq(sqrt(variance),s$Total)
    eq(balance-sum(paid[-1]),sum(cl))
    data.frame(Cutoff=year,EndAge=n,Code=id,AY=(year-n+2):year,
               Age=(n-1):1,Paid=paid[-1],Forecast=cl[-1],SE=s$Total)
  }))
}
masked_fit <- function(y,n) {
  z <- x
  z[z$DevelopmentYear>y,c("CumulativePaid","NetEP","Single","IBNR","CumulativeIncurred")] <- NA
  a <- window_fit(z,y,n)
  stopifnot(identical(a,window_fit(x,y,n)))
  a
}
f <- rbind(bind(lapply(1995:1997,masked_fit,n=8)),masked_fit(1997,10))
save_csv(f,"projections")
key <- function(g,a,k) paste(g,a,k,sep="/")
ix <- match(key(f$Code,f$AY,f$EndAge),key(x$GroupCode,x$AccidentYear,x$Lag))
stopifnot(!anyNA(ix),all(x$DevelopmentYear[ix]>f$Cutoff))
f$Actual <- x$CumulativePaid[ix]-f$Paid
f$Error <- f$Forecast-f$Actual
s <- bind(lapply(split(f,f[c("Cutoff","EndAge","Code")],drop=TRUE),function(a) {
  stopifnot(nrow(a)==a$EndAge[1]-1)
  data.frame(a[1,c("Cutoff","EndAge","Code","SE")],
             Forecast=sum(a$Forecast),Observed=sum(a$Actual),Error=sum(a$Error),
             Recent=sum(a$Error[a$Age<=2]),Older=sum(a$Error[a$Age>2]))
}))
s$Z <- s$Error/s$SE
s$Side <- ifelse(s$Z>qnorm(.975),"Below",ifelse(s$Z<qnorm(.025),"Above","Inside"))
eq(s$Error,s$Recent+s$Older)
ref <- subset(read.csv("runs/panel/coverage.csv"),!is.na(Z))
a <- subset(s,EndAge==10)
stopifnot(setequal(ref$Code,a$Code))
for(col in c("Z","SE","Observed")) eq(ref[[col]],a[[col]][match(ref$Code,a$Code)])
common <- Reduce(intersect,split(s$Code,s[c("Cutoff","EndAge")],drop=TRUE))
s$Matched <- s$Code %in% common
save_csv(s,"insurers")
summarise <- function(d,sample) bind(lapply(split(d,d[c("EndAge","Cutoff")],drop=TRUE),function(z) {
  data.frame(Sample=sample,Cutoff=z$Cutoff[1],EndAge=z$EndAge[1],N=nrow(z),
    Below=sum(z$Side=="Below"),Inside=sum(z$Side=="Inside"),Above=sum(z$Side=="Above"),
    MedianZ=median(z$Z),MedianAbsoluteZ=median(abs(z$Z)),Over=sum(z$Error>0),
    Recent=sum(z$Recent),Older=sum(z$Older),Net=sum(z$Error))
}))
results <- rbind(summarise(s,"Available"),summarise(subset(s,Matched),"Matched"))
stopifnot(all(results$Below+results$Inside+results$Above==results$N))
save_csv(results,"windows")
print(results,row.names=FALSE,digits=5)
m <- subset(s,Matched & EndAge==8)
r <- bind(lapply(split(m,m$Code),function(z) {
  stopifnot(nrow(z)==3)
  data.frame(Code=z$Code[1],Below=sum(z$Side=="Below"),Above=sum(z$Side=="Above"),Over=sum(z$Z>0))
}))
save_csv(r,"repetition")
print(colSums(r[-1]>=2))
print(aggregate(cbind(Recent,Older,Error)~Side,a,sum))
