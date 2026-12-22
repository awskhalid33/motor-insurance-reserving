# Post-scoring diagnostics, using aggregate data only. Amounts in USD thousands.
args <- commandArgs(TRUE)
base <- "runs/baseline"
out <- args[1]
stopifnot(dir.exists(out))
read <- function(name) read.csv(file.path(base,paste0(name,".csv")),stringsAsFactors=FALSE)
save_table <- function(x,name) write.csv(x,file.path(out,paste0(name,".csv")),row.names=FALSE)
eq <- function(a,b) stopifnot(length(a)==length(b),max(abs(a-b))<1e-6)
tri <- read("triangles")
scores <- read("by_year")
fc <- read("forecast")
pat <- read("pattern")
diag0 <- read("diagnostics")

# Matched-pair comparisons. The last link has no deletion alternative.
links <- function(C,keep=Inf,omit=0L) {
  n <- nrow(C)
  vapply(1:(n-1),function(k) {
    rows <- setdiff(seq_len(n-k),omit)
    if(is.finite(keep)) rows <- tail(rows,keep)
    if(!length(rows)) return(NA_real_)
    sum(C[rows,k+1])/sum(C[rows,k])
  },numeric(1))
}
project <- function(C,f) {
  n <- nrow(C)
  current <- C[cbind(seq_len(n),n:1)]
  current*(c(1,cumprod(rev(f)))-1)
}
getmat <- function(y,b,m) {
  a <- subset(tri,Cutoff==y & Book==b & Measure==m)
  a <- a[order(a$AY),]
  stopifnot(identical(as.integer(a$AY),1988:y))
  M <- as.matrix(a[,paste0("D",seq_len(nrow(a)))])
  stopifnot(all(is.na(M)==(row(M)+col(M)>nrow(M)+1)))
  M
}
bind <- function(x) do.call(rbind,x)
cases <- list()
for(y in 1995:1997) for(b in c("Case","Peers")) {
  C <- getmat(y,b,"paid")
  n <- nrow(C)
  years <- 1988:y
  f <- links(C)
  p <- subset(pat,Cutoff==y & Book==b)
  eq(f,p$Link)
  orig <- subset(fc,Book==b & Cutoff==y & Method=="CL")
  eq(project(C,f),orig$Remaining)
  stability <- bind(lapply(seq_along(f),function(k) {
    omit <- if(n-k>1) sapply(seq_len(n-k),function(i) links(C,omit=i)[k]) else NA_real_
    data.frame(Cutoff=y,Book=b,From=k,Pairs=n-k,Link=f[k],Latest3=links(C,3)[k],
      OmitLow=min(omit),OmitHigh=max(omit),
      MostInfluentialAY=if(n-k>1) years[which.max(abs(omit-f[k]))] else NA_integer_)
  }))
  stress <- bind(lapply(c(Inf,5,3),function(k) {
    a <- project(C,links(C,k))
    data.frame(Cutoff=y,Book=b,Window=if(is.infinite(k)) "All" else as.character(k),
      AllRemaining=sum(a),Youngest2=sum(tail(a,2)),Change=sum(a-orig$Remaining))
  }))
  cl <- subset(scores,Cutoff==y & Book==b & Target=="ToAge" & Method=="CL")
  bf <- subset(scores,Cutoff==y & Book==b & Target=="ToAge" & Method=="BF")
  stopifnot(identical(cl$AY,bf$AY))
  eq(cl$Observed,bf$Observed)
  share <- orig$PaidFraction[-1]
  actual <- cl$ObservedCumulative
  # CL miss from pace of settlement. BF adds the effect of replacing the CL projection.
  pace <- (cl$Opening-share*actual)/share
  prior <- bf$Forecast-cl$Forecast
  eq(pace,cl$Error)
  eq(pace+prior,bf$Error)
  bridge <- data.frame(Cutoff=y,Book=b,AY=cl$AY,Age=cl$Age,ExpectedPaidShare=share,
    RealisedPaidShare=cl$Opening/actual,AgeEndLossRatio=actual/orig$Premium[-1],
    CLError=pace,BFMinusCL=prior,BFError=bf$Error)
  cases[[length(cases)+1]] <- list(stability=stability,stress=stress,bridge=bridge)
}
for(nm in names(cases[[1]])) save_table(bind(lapply(cases,"[[",nm)),nm)
C <- getmat(1997,"Case","paid")
Z <- getmat(1997,"Case","increments")
eq(sum(Z,na.rm=TRUE),sum(C[cbind(1:10,10:1)]))
negative <- which(Z<0,arr.ind=TRUE)
stopifnot(nrow(negative)==1,negative[1,1]==2,negative[1,2]==9,Z[2,9]==-1)
# Move one unit out of D8 to offset D9, preserving the latest paid.
shift <- Z
shift[2,8:9] <- c(5,0)
floor0 <- Z
floor0[2,9] <- 0
cum <- function(x) t(apply(x,1,cumsum))
est <- function(x) {
  a <- cum(x)
  r <- project(a,links(a))
  c(All=sum(r),Youngest2=sum(tail(r,2)),Latest=sum(x,na.rm=TRUE))
}
eq(est(shift)[3],est(Z)[3])
eq(est(floor0)[3],est(Z)[3]+1)
treat <- as.data.frame(t(sapply(list(Original=Z,Reallocated=shift,ZeroOnly=floor0),est)))
treat$Change <- treat$All-treat$All[1]
save_table(data.frame(Scenario=rownames(treat),treat),"adjustment")

# Exploratory parametric bootstrap. Estimate means on the non-negative
# timing sensitivity. Two-way Poisson means equal the CL projection.
grid <- expand.grid(i=1:10,j=1:10)
grid$x <- as.vector(shift)
vis <- subset(grid,!is.na(x))
future <- subset(grid,is.na(x))
fit <- glm(x~factor(i)+factor(j),family=quasipoisson(link="log"),data=vis,
           control=glm.control(epsilon=1e-12,maxit=100))
stopifnot(fit$converged,fit$rank==19,fit$df.residual==36)
mu <- fitted(fit)
phi <- sum((vis$x-mu)^2/mu)/fit$df.residual
stopifnot(is.finite(phi),phi>0)
eq(as.numeric(tapply(predict(fit,newdata=future,type="response"),future$i,sum)),
   project(cum(shift),links(cum(shift)))[-1])
h <- hatvalues(fit)
adj <- ifelse(h<1-1e-8,(vis$x-mu)/sqrt(phi*mu*pmax(1-h,1e-8)),NA_real_)
res <- data.frame(AY=vis$i+1987,Age=vis$j,Calendar=1986+vis$i+vis$j,
  Observed=vis$x,Expected=mu,Leverage=h,Adjusted=adj)
save_table(res,"residuals")
calendar <- bind(lapply(split(res,res$Calendar),function(d) {
  data.frame(Calendar=d$Calendar[1],N=nrow(d),Observed=sum(d$Observed),
    Expected=sum(d$Expected),Difference=sum(d$Observed-d$Expected),
    MeanResidual=if(all(is.na(d$Adjusted))) NA_real_ else mean(d$Adjusted,na.rm=TRUE))
}))
save_table(calendar,"calendar")
# Simulate independent scaled Poisson cells, then refit links to each upper
# triangle and project its pseudo-diagonal. No negative draws are discarded.
B <- 10000L
set.seed(19971231,kind="Mersenne-Twister",normal.kind="Inversion",sample.kind="Rejection")
counts <- matrix(rpois(B*length(mu),rep(mu/phi,each=B)),nrow=B)
cc <- vector("list",10)
for(k in 1:10) {
  a <- counts[,vis$j==k,drop=FALSE]
  if(k>1) a <- a+cc[[k-1]][,seq_len(ncol(a)),drop=FALSE]
  cc[[k]] <- a
}
risk <- matrix(0,B,10)
factor <- rep(1,B)
for(k in 9:1) {
  denom <- rowSums(cc[[k]][,seq_len(10-k),drop=FALSE])
  stopifnot(all(denom>0))
  factor <- factor*rowSums(cc[[k+1]])/denom
  risk[,11-k] <- cc[[k]][,11-k]*(factor-1)*phi
}
stopifnot(all(is.finite(risk)),min(risk)>=-1e-8)
draw <- matrix(phi*rpois(length(risk),pmax(0,risk)/phi),nrow=B)
observed <- subset(scores,Book=="Case" & Method=="CL" & Cutoff==1997 & Target=="ToAge")
sim <- bind(lapply(c(9,2),function(k) {
  keep <- (11-k):10
  vals <- rowSums(draw[,keep])
  actual <- sum(tail(observed$Observed,k))
  q <- quantile(vals,c(.025,.5,.975),names=FALSE)
  data.frame(Years=k,Draws=B,Dispersion=phi,Observed=actual,Mean=mean(vals),
    SD=sd(vals),MeanMCSE=sd(vals)/sqrt(B),P025=q[1],Median=q[2],P975=q[3],
    PercentBelowObserved=100*mean(vals<actual))
}))
save_table(sim,"simulation")
print(treat)
print(sim)
cat("Post-scoring analysis complete. Baseline retained.\n")
writeLines(R.version.string,file.path(out,"session.txt"))
