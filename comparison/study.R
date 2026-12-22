# Retrospective challenge. All cash amounts are USD thousands.
source("R/input.R")
dest <- commandArgs(TRUE)[1]
save <- function(x,name) write.csv(x,file.path(dest,paste0(name,".csv")),row.names=FALSE)
bind <- function(x) do.call(rbind,x)
links <- function(C) {
  n <- nrow(C)
  f <- sapply(seq_len(n-1), function(k) {
    i <- seq_len(n-k)
    a <- sum(C[i,k])
    b <- sum(C[i,k+1])
    if(a<=0 || b<=0) return(NA_real_)
    b/a
  })
  c(rev(cumprod(rev(f))),1)
}
predict_one <- function(d,y) {
  n <- y-1987
  triangle <- function(z) {
    a <- matrix(NA_real_,n,n)
    a[cbind(d$AccidentYear-1987,d$Lag)] <- z
    a
  }
  C <- triangle(d$CumulativePaid)
  H <- triangle(d$CumulativeIncurred-d$IBNR)
  p <- 1/rev(links(C))
  q <- 1/rev(links(H))
  if(min(C,na.rm=TRUE)<0 || anyNA(p)) return(NULL)
  stopifnot(!anyNA(q))
  diag <- cbind(1:n,n:1)
  paid <- C[diag]
  repd <- H[diag]
  ep <- triangle(d$NetEP)[,1]
  prior <- sum(paid[1:3]/p[1:3])/sum(ep[1:3])
  cc <- sum(paid)/sum(ep*p)
  data.frame(Year=y,Code=d$GroupCode[1],AY=1988:y,Age=n:1,Premium=ep,
             Paid=paid,Reported=repd,ReportedEnd=repd/q,Incurred=triangle(d$CumulativeIncurred)[diag],
             Prior=prior,CapeRatio=cc,CL=paid*(1/p-1),BF=prior*ep*(1-p),
             Cape=cc*ep*(1-p),ReportedCL=repd/q-paid,
             NegativeReported=any(H<0,na.rm=TRUE),
             PaidBridge=repd/q*(1-p))
}
fit <- function(x,y) {
  v <- snapshot(x,y)
  ids <- unlist(choose_books(v),use.names=FALSE)
  bind(lapply(ids,function(id) predict_one(v[v$GroupCode==id,],y)))
}
x <- load_square()
pred <- bind(lapply(1995:1997,function(y) {
  blank <- x
  blank[blank$DevelopmentYear>y,c("CumulativePaid","CumulativeIncurred","IBNR","NetEP")] <- NA
  a <- fit(blank,y)
  stopifnot(identical(a,fit(x,y)))
  a
}))
a <- subset(pred,Code==14176 & Year==1997)
b <- subset(pred,Age<Year-1987)
key <- function(d,k) paste(d$GroupCode,d$AccidentYear,k)
ix <- match(paste(b$Code,b$AY,b$Year-1987),key(x,x$Lag))
b$Observed <- x$CumulativePaid[ix]-b$Paid
b$TerminalCase <- x$CumulativeIncurred[ix]-x$IBNR[ix]-x$CumulativePaid[ix]
methods <- c("CL","BF","Cape","ReportedCL","PaidBridge")
scores <- bind(lapply(c("All","Youngest2"),function(cohort) {
  z <- if(cohort=="All") b else subset(b,Age<=2)
  bind(lapply(split(z,list(z$Year,z$Code),drop=TRUE),function(g) {
    bind(lapply(methods,function(m) {
      err <- g[[m]]-g$Observed
      data.frame(Year=g$Year[1],Code=g$Code[1],Cohort=cohort,Method=m,
                 Forecast=sum(g[[m]]),Observed=sum(g$Observed),Net=sum(err),
                 Absolute=sum(abs(err)),AgainstCL=sum(abs(g$CL-g$Observed))-sum(abs(err)))
    }))
  }))
}))
out <- bind(lapply(split(scores,list(scores$Year,scores$Cohort,scores$Method),drop=TRUE),function(s) {
  h <- subset(s,Code==14176)
  data.frame(s[1,c("Year","Cohort","Method")],N=nrow(s),Absolute=sum(s$Absolute)/1000,
    Net=sum(s$Net)/1000,Wins=sum(s$AgainstCL>1e-7),Ties=sum(abs(s$AgainstCL)<=1e-7),
    HastingsAbs=h$Absolute/1000,HastingsForecast=h$Forecast/1000)
}))
save(out,"summary")
save(scores,"scores")
save(b,"by_year")
# Reconcile both paid methods to prior insurer scores.
old <- read.csv("runs/panel/scores.csv")
for(m in c("CL","BF")) {
  k <- subset(scores,Year==1997 & Method==m)
  k <- merge(k,subset(old,Target=="ToAge"),by=c("Code","Cohort"))
  stopifnot(nrow(k)==126,max(abs(k$Absolute-k[[paste0(m,"_Abs")]]))<1e-6,
            max(abs(k$Net-k[[paste0(m,"_Net")]]))<1e-6)
}
# Sensitivities for reported CL. Keep year-end case outstanding separate.
s <- subset(b,Year==1997)
# Rank all ten accident years, including 1988, for every fitted insurer.
panel97 <- subset(pred,Year==1997)
stopifnot(length(unique(panel97$Code))==63,all(table(panel97$Code)==10),
          !anyDuplicated(panel97[c("Code","AY")]))
big <- aggregate(Premium~Code,panel97,sum)
largest <- head(big$Code[order(-big$Premium,big$Code)],5)
stopifnot(length(unique(largest))==5)
big$Excluded <- big$Code %in% largest
save(big[order(-big$Premium,big$Code),],"membership")
r <- bind(lapply(c("All","Youngest2"),function(cohort) {
  z <- if(cohort=="All") s else subset(s,Age<=2)
  bind(lapply(c("Original","NonnegativeReported","ExcludeTop5","AbsoluteNet","ReportedEndpoint"),function(rule) {
    h <- switch(rule,NonnegativeReported=subset(z,!NegativeReported),
                ExcludeTop5=subset(z,!Code %in% largest),z)
    if(rule=="ExcludeTop5") stopifnot(length(unique(h$Code))==58,
      setequal(unique(h$Code),setdiff(big$Code,largest)))
    target <- h$Observed+if(rule=="ReportedEndpoint") h$TerminalCase else 0
    score <- function(f) {
      v <- split(f-target,h$Code)
      sapply(v,function(e) if(rule=="AbsoluteNet") abs(sum(e)) else sum(abs(e)))
    }
    diff <- score(h$CL)-score(h$ReportedCL)
    data.frame(Cohort=cohort,Rule=rule,N=length(diff),ReportedWins=sum(diff>1e-7),
      PaidUSDm=sum(score(h$CL))/1000,ReportedUSDm=sum(score(h$ReportedCL))/1000,
      MinGapUSDm=(sum(diff)-max(diff))/1000,TerminalCaseUSDm=sum(h$TerminalCase)/1000)
  }))
}))
save(r,"sensitivity")
print(r,row.names=FALSE)
# Calendar test using moments of the smaller count under equal class probabilities.
calendar <- function(C) {
  n <- ncol(C)
  f <- C[,-1]/C[,-n]
  signs <- apply(f,2,function(x) sign(x-median(x,na.rm=TRUE)))
  d <- bind(lapply(2:n,function(k) {
    vals <- signs[row(signs)+col(signs)==k]
    hi <- sum(vals>0)
    lo <- sum(vals<0)
    count <- hi+lo
    prob <- dbinom(0:count,count,0.5)
    m <- pmin(0:count,count:0)
    u <- sum(m*prob)
    data.frame(Calendar=1987+k,High=hi,Low=lo,Neutral=sum(vals==0),
      Z=min(hi,lo),Expected=u,Variance=sum(prob*(m-u)^2))
  }))
  d
}
v <- snapshot(x,1997)
C <- make_book(v,14176)$paid
d <- calendar(C)
save(d,"calendar")
bounds <- sum(d$Expected)+qnorm(c(.025,.975))*sqrt(sum(d$Variance))
stopifnot(sum(d$Z)==8,sum(d$Expected)==13.25,abs(sum(d$Variance)-3.908203125)<1e-9)
print(c(Z=sum(d$Z),Lower=bounds[1],Upper=bounds[2]))
# Separate post-scoring reconciliation. The posted field is never used to fit.
e <- new.env()
load("data/raw/ppauto.rda",envir=e)
posted <- unique(subset(as.data.frame(e$ppauto),GroupCode==14176)$Reserve1997)
a <- subset(pred,Year==1997 & Code==14176)
stopifnot(length(posted)==1,posted==31378,sum(a$Incurred-a$Paid)==29941)
rec <- data.frame(Posted=posted,Diagonal=sum(a$Incurred-a$Paid),
   Mature=a$Incurred[a$Age==10]-a$Paid[a$Age==10],
   Immature=sum((a$Incurred-a$Paid)[a$Age<10]),Unallocated=posted-sum(a$Incurred-a$Paid))
save(rec,"reconciliation")
print(rec)
print(subset(out,Year==1997),row.names=FALSE)
# Adjacent development rank correlation. Re-rank both columns on shared pairs.
rank_test <- function(C) {
  n <- ncol(C)
  f <- C[,-1]/C[,-n]
  rows <- bind(lapply(2:(n-2),function(k) {
    i <- seq_len(n-k)
    u <- f[i,k-1]
    v <- f[i,k]
    stopifnot(!anyDuplicated(u),!anyDuplicated(v))
    data.frame(Age=k,Pairs=length(i),Weight=length(i)-1,Spearman=cor(u,v,method="spearman"))
  }))
  rows
}
corr <- rank_test(C)
save(corr,"adjacent")
Tstat <- weighted.mean(corr$Spearman, corr$Weight)
se <- 1/sqrt(sum(corr$Weight))
limits <- c(Limit50=qnorm(.75), Limit95=qnorm(.975)) * se
stopifnot(sum(corr$Weight)==28, abs(Tstat)>limits[1], abs(Tstat)<limits[2])
print(c(T=Tstat, limits))
# Exact toy triangle with constant links, plus no future input in any tested fit.
toy <- matrix(c(2,4,8,3,6,NA,5,NA,NA),3,byrow=TRUE)
stopifnot(all(links(toy)==c(4,2,1)),all(links(7*toy)==links(toy)),
          all(calendar(toy)$Z==0),nrow(out)==30,!anyNA(scores),
          nrow(scores)==1930,!anyDuplicated(scores[c("Year","Code","Cohort","Method")]),
          all(abs(scores$Net)<=scores$Absolute+1e-7),
          all(abs(b$ReportedCL+b$Paid-b$ReportedEnd)<1e-6))
