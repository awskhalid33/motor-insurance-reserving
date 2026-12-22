paid_pattern <- function(C) {
  n <- nrow(C)
  j <- seq_len(n-1L)
  require_ok(n >= 5 && ncol(C) == n && all(is.na(C)==(row(C)+col(C)>n+1L)) &&
               all(C[!is.na(C)]>=0), "Expected a non-negative paid triangle")
  S <- f <- sigma2 <- numeric(n-1)
  for (d in j) {
    i <- seq_len(n-d)
    w <- C[i,d]
    require_ok(sum(w)>0 && sum(C[i,d+1])>0, "Non-positive matched sum")
    S[d] <- sum(w)
    f[d] <- sum(C[i,d+1])/S[d]
    if (length(i)>1) sigma2[d] <- if(any(w==0)) NA_real_ else
      sum(w*(C[i,d+1]/w-f[d])^2)/(length(i)-1)
  }
  a <- sigma2[n-3]
  b <- sigma2[n-2]
  sigma2[n-1] <- if (anyNA(c(a,b))) NA_real_ else if (a>0) min(b^2/a, a, b) else 0
  p <- c(1/rev(cumprod(rev(f))), 1)
  data.frame(Age=j, Pairs=n-j, MatchedPaid=S, Link=f, PaidFraction=p[j],
             MackVariance=sigma2, Extrapolated=j==n-1)
}

# Mack (1993), alpha 1. Factor risk is shared across forecast years.
mack_error <- function(C, pat) {
  n <- nrow(C)
  if (anyNA(pat$MackVariance)) return(list(ByYear=rep(NA_real_,n),
    Process=NA_real_, Parameter=NA_real_, Total=NA_real_))
  process <- parameter <- matrix(0, n, n-1)
  for (i in 2:n) {
    d <- (n+1-i):(n-1)
    opening <- C[i,min(d)]
    path <- opening*cumprod(c(1,pat$Link[d]))
    variance <- pat$MackVariance[d]/pat$Link[d]^2
    process[i,d] <- tail(path,1)^2*variance/head(path,-1)
    parameter[i,d] <- tail(path,1)*sqrt(variance/pat$MatchedPaid[d])
  }
  list(ByYear=sqrt(rowSums(process+parameter^2)),
       Process=sqrt(sum(process)), Parameter=sqrt(sum(colSums(parameter)^2)),
       Total=sqrt(sum(process)+sum(colSums(parameter)^2)))
}

project_book <- function(book) {
  C <- book$paid
  N <- nrow(C)
  age <- N:1
  ix <- cbind(seq_len(N),age)
  current <- C[ix]
  case <- book$reported[ix]-current
  pat <- paid_pattern(C)
  p <- c(pat$PaidFraction,1)
  f <- c(pat$Link,1)
  cl <- current/p[age]
  prior <- sum(cl[1:3])/sum(book$premium[1:3])
  se <- mack_error(C,pat)
  common <- data.frame(AY=book$years, Age=age, Horizon=N, Premium=book$premium,
                       Paid=current, Reported=book$reported[ix], CaseOutstanding=case,
                       SourceBulk=book$bulk[ix], PaidFraction=p[age])
  forecast <- function(method,multiplier=1) {
    expected <- book$premium*prior*multiplier
    out <- if (method=="CL") cl-current else expected*(1-p[age])
    step <- if (method=="CL") current*(f[age]-1) else
      expected*(p[pmin(N,age+1)]-p[age])
    data.frame(common,Method=method,Prior=if(method=="CL") NA_real_ else prior*multiplier,
               NextPaid=step,Remaining=out,EndPaid=current+out,AboveCase=out-case,
               MackSE=if(method=="CL") se$ByYear else NA_real_)
  }
  fc <- rbind(forecast("CL"),forecast("BF"),forecast("BF_low",.9),forecast("BF_high",1.1))
  require_ok(all(is.finite(fc$EndPaid)) &&
               all(abs(fc$Reported+fc$AboveCase-fc$EndPaid)<1e-6) &&
               all(fc$Remaining[fc$Age==N]==0), "Projection failed reconciliation")
  list(forecast=fc,pattern=pat,
       diagnostics=data.frame(Prior=prior,NegativeIncrements=sum(book$increments<0,na.rm=TRUE),
        BackwardLinks=sum(pat$Link<1),NegativeCase=sum(case<0),
        CLProcessSE=se$Process,CLParameterSE=se$Parameter,CLTotalSE=se$Total))
}

fit_at <- function(x,cutoff) {
  v <- snapshot(x,cutoff)
  members <- choose_books(v)
  z <- lapply(names(members),function(b) {
    ids <- members[[b]]
    book <- make_book(v,ids)
    fit <- project_book(book)
    fit$members <- unique(v[v$GroupCode %in% ids,c("GroupCode","Company")])
    fit$triangles <- do.call(rbind,lapply(c("paid","increments","incurred","bulk","reported"),
      function(field) {
        mat <- book[[field]]
        tmp <- matrix(NA_real_,nrow(mat),10,dimnames=list(NULL,paste0("D",1:10)))
        tmp[,seq_len(ncol(mat))] <- mat
        data.frame(Measure=field,AY=book$years,tmp)
      }))
    fit$diagnostics <- data.frame(Entities=length(ids),VisibleRows=nrow(v),
      PremiumRoundingRows=sum(v$Lag==1 & (v$DirectEP-v$CededEP!=v$NetEP)),fit$diagnostics)
    lapply(fit,function(a) data.frame(Cutoff=cutoff,Book=b,a,row.names=NULL))
  })
  combine(z)
}

combine <- function(batches) {
  nm <- names(batches[[1]])
  setNames(lapply(nm,function(key) do.call(rbind,lapply(batches,"[[",key))),nm)
}
fit_all <- function(x) combine(lapply(1995:1997, function(y) fit_at(x,y)))
