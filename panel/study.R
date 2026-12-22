# Exploratory panel after the original 1997 backtest. All amounts in USD 000.
source("R/input.R")
source("R/forecast.R")
out <- commandArgs(TRUE)[1]
save_csv <- function(d,n) write.csv(d,file.path(out,paste0(n,".csv")),row.names=FALSE)
eq <- function(a,b) stopifnot(length(a)==length(b),max(abs(a-b))<1e-6)
bind <- function(z) do.call(rbind,z)
x <- load_square()
v <- snapshot(x,1997)
books <- choose_books(v)
ids <- c(books$Case,books$Peers)
stopifnot(length(ids)==64,ids[1]==14176,!anyDuplicated(ids))
blank <- x
blank[blank$DevelopmentYear>1997,c("NetEP","CumulativePaid","CumulativeIncurred","IBNR")] <- NA
stopifnot(identical(snapshot(blank,1997),v))
B <- 10000L

# Same scaled-Poisson design as the timing sensitivity. This panel uses
# unadjusted triangles with support in every development column.
simulate_paid <- function(z,id) {
  set.seed(as.integer(id)+19970000L,kind="Mersenne-Twister",normal.kind="Inversion",sample.kind="Rejection")
  loc <- which(!is.na(z),arr.ind=TRUE)
  i <- loc[,1]
  j <- loc[,2]
  dat <- data.frame(y=z[loc],a=factor(i),d=factor(j))
  fit <- glm(y~a+d,data=dat,family=quasipoisson(link="log"),
             control=glm.control(epsilon=1e-12,maxit=100))
  stopifnot(fit$converged,fit$rank==19,fit$df.residual==36)
  mu <- fitted(fit)
  scale <- sum((dat$y-mu)^2/mu)/fit$df.residual
  stopifnot(is.finite(scale),scale>0)
  counts <- matrix(rpois(B*length(mu),rep(mu/scale,each=B)),nrow=B)
  cc <- list()
  for(k in 1:10) {
    val <- counts[,j==k,drop=FALSE]
    if(k>1) val <- val+cc[[k-1]][,seq_len(11-k),drop=FALSE]
    cc[[k]] <- val
  }
  risk <- matrix(0,B,10)
  f <- rep(1,B)
  for(k in 9:1) {
    den <- rowSums(cc[[k]][,1:(10-k),drop=FALSE])
    if(any(den==0)) return(NULL)
    f <- f*rowSums(cc[[k+1]])/den
    risk[,11-k] <- cc[[k]][,11-k]*(f-1)
  }
  stopifnot(min(risk)>=-1e-8)
  totals <- rowSums(matrix(scale*rpois(length(risk),pmax(risk,0)),B))
  unname(quantile(totals,c(.025,.975)))
}

assess <- function(id) {
  d <- v[v$GroupCode==id,]
  C <- matrix(NA_real_,10,10)
  C[cbind(d$AccidentYear-1987,d$Lag)] <- d$CumulativePaid
  Z <- C-cbind(0,C[,-10])
  flag <- data.frame(Code=id,NegativeIncrements=sum(Z<0,na.rm=TRUE),
    ZeroPaid=sum(C==0,na.rm=TRUE),Fit="OK",Mack="Unavailable",Simulation="Unavailable")
  matched <- sapply(1:9,function(k) min(colSums(C[seq_len(10-k),k:(k+1),drop=FALSE])))
  if(min(C,na.rm=TRUE)<0 || min(matched)<=0) {
    flag$Fit <- if(min(C,na.rm=TRUE)<0) "Negative paid" else "Empty matched sum"
    return(list(flag=flag))
  }
  fit <- project_book(make_book(v,id))
  pred <- subset(fit$forecast,Method %in% c("CL","BF") & Age<10)
  se <- fit$diagnostics$CLTotalSE
  lo <- hi <- NA_real_
  if(is.finite(se) && se>0 && flag$ZeroPaid==0) flag$Mack <- "OK" else se <- NA_real_
  if(flag$NegativeIncrements>0) flag$Simulation <- "Signed movement" else
    if(flag$ZeroPaid>0) flag$Simulation <- "Zero cumulative" else
      if(any(colSums(Z,na.rm=TRUE)==0)) flag$Simulation <- "Empty age" else {
        q <- simulate_paid(Z,id)
        if(is.null(q)) flag$Simulation <- "Zero denominator" else {
          flag$Simulation <- "OK"
          lo <- q[1]
          hi <- q[2]
        }
      }
  list(flag=flag,pred=data.frame(Code=id,pred),bands=data.frame(Code=id,
     SE=se,Lower=lo,Upper=hi))
}
fits <- lapply(ids,assess)
extract <- function(nm) bind(lapply(fits,"[[",nm))
flags <- extract("flag")
pred <- extract("pred")
bands <- extract("bands")
save_csv(flags,"eligibility")
save_csv(pred,"predictions")
save_csv(bands,"ranges")

# Score after producing all forecasts.
observed <- function(a,k) {
  idx <- paste(x$GroupCode,x$AccidentYear,x$Lag)
  val <- x$CumulativePaid[match(paste(a$Code,a$AY,k),idx)]
  stopifnot(all(is.finite(val)))
  val-a$Paid
}
pred$ToAge <- observed(pred,10)
pred$Next <- observed(pred,pred$Age+1)
stopifnot(!anyDuplicated(pred[c("Code","AY","Method")]))
score <- function(target,young) {
  d <- if(young) subset(pred,Age<=2) else pred
  tab <- bind(lapply(split(d,d$Code),function(a) {
    cl <- subset(a,Method=="CL")
    bf <- subset(a,Method=="BF")
    stopifnot(identical(cl$AY,bf$AY))
    key <- if(target=="Next") "NextPaid" else "Remaining"
    err <- cl[[key]]-cl[[target]]
    alt <- bf[[key]]-bf[[target]]
    data.frame(Code=a$Code[1],Target=target,Cohort=if(young) "Youngest2" else "All",
      Observed=sum(cl[[target]]),CL_Net=sum(err),BF_Net=sum(alt),
      CL_Abs=sum(abs(err)),BF_Abs=sum(abs(alt)))
  }))
  diff <- tab$CL_Abs-tab$BF_Abs
  tab$Closer <- ifelse(abs(diff)<1e-7,"Tie",ifelse(diff<0,"CL","BF"))
  tab
}
s <- rbind(score("ToAge",TRUE),score("ToAge",FALSE),score("Next",TRUE),score("Next",FALSE))
save_csv(s,"scores")
a <- merge(bands,subset(s,Target=="ToAge" & Cohort=="All"),by="Code")
a$CL <- a$Observed+a$CL_Net
a$Z <- a$CL_Net/a$SE
a$MackHit <- abs(a$Z)<=qnorm(.975)
a$SimHit <- a$Observed>=a$Lower & a$Observed<=a$Upper
save_csv(a,"coverage")
base <- read.csv("runs/baseline/summary.csv")
for(t in c("Next","ToAge")) for(h in c("All","Youngest2")) {
  ref <- subset(base,Cutoff==1997 & Book=="Case" & Target==t & Cohort==h)
  one <- subset(s,Code==14176 & Target==t & Cohort==h)
  eq(one$CL_Abs,ref$SumAbsolute[ref$Method=="CL"])
  eq(one$BF_Abs,ref$SumAbsolute[ref$Method=="BF"])
}
# Case book annual cash flow from the original signed triangle.
p <- subset(pred,Code==14176 & Method=="CL")
f <- paid_pattern(make_book(v,14176)$paid)$Link
cash <- bind(lapply(seq_len(nrow(p)),function(r) {
  path <- p$Paid[r]*cumprod(c(1,f[p$Age[r]:9]))
  eq(sum(diff(path)),p$Remaining[r])
  data.frame(AY=p$AY[r],Calendar=1997+seq_len(length(path)-1),Payment=diff(path))
}))
annual <- aggregate(Payment~Calendar,cash,sum)
eq(annual$Payment[1],sum(p$NextPaid))
eq(sum(annual$Payment),sum(p$Remaining))
annual$Extra3 <- annual$Payment*1.03^(annual$Calendar-1997)
annual$Extra5 <- annual$Payment*1.05^(annual$Calendar-1997)
annual$Faster <- annual$Payment
annual$Faster[-1] <- annual$Payment[-1]*.8
annual$Faster[1] <- annual$Payment[1]+.2*sum(annual$Payment[-1])
eq(sum(annual$Faster),sum(annual$Payment))
stopifnot(all(annual$Extra5>=annual$Extra3),all(annual$Extra3>=annual$Payment))
save_csv(annual,"cashflows")
print(table(flags$Fit))
print(table(flags$Simulation))
print(with(s,table(Target,Cohort,Closer)))
print(table(a$MackHit,useNA="always"))
print(table(a$SimHit,useNA="always"))
print(colSums(annual[-1]))
print(annual[1,])
print(aggregate(cbind(CL_Abs,BF_Abs)~Target+Cohort,s,sum))
