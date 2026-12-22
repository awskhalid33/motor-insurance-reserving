score_all <- function(x, saved) {
  forecast <- saved$forecast
  keys <- unique(forecast[c("Cutoff","Book")])
  pieces <- lapply(seq_len(nrow(keys)), function(i) {
    y <- keys$Cutoff[i]
    b <- keys$Book[i]
    members <- subset(saved$members,Cutoff==y & Book==b)$GroupCode
    fc <- subset(forecast,Cutoff==y & Book==b & Age<Horizon)
    later <- x[x$GroupCode %in% members & x$DevelopmentYear>y & x$AccidentYear>1988 & x$AccidentYear<=y,
               c("GroupCode","AccidentYear","Lag","DevelopmentYear","CumulativePaid")]
    actual <- function(next_year) {
      take <- if (next_year) later$DevelopmentYear==y+1 else later$Lag==y-1987
      v <- later[take,]
      require_ok(nrow(v)==length(members)*(y-1988) && !anyDuplicated(v[c("GroupCode","AccidentYear")])
        && all(is.finite(v$CumulativePaid)), "Missing or duplicate outcome")
      sum_paid <- tapply(v$CumulativePaid,v$AccidentYear,sum)
      end <- unname(sum_paid[as.character(fc$AY)])
      step <- if (next_year) fc$NextPaid else fc$Remaining
      require_ok(all(is.finite(end)), "Incomplete scoring years")
      data.frame(Cutoff=y,Book=b,Method=fc$Method,AY=fc$AY,Age=fc$Age,
        Target=if(next_year) "Next" else "ToAge", EndAge=if(next_year) fc$Age+1 else fc$Horizon,
        Opening=fc$Paid,Forecast=step,Observed=end-fc$Paid,
        ForecastCumulative=fc$Paid+step,ObservedCumulative=end,
        Error=fc$Paid+step-end,AbsoluteError=abs(fc$Paid+step-end))
    }
    rbind(actual(TRUE),actual(FALSE))
  })
  by_year <- do.call(rbind,pieces)
  collapse <- function(d,cohort) {
    k <- c("Cutoff","Book","Target","Method")
    do.call(rbind,lapply(split(d,d[k],drop=TRUE),function(a) {
      j <- which.max(a$AbsoluteError)
      data.frame(a[1,k],Cohort=cohort,Years=nrow(a),Forecast=sum(a$Forecast),
                 Observed=sum(a$Observed),Error=sum(a$Error),AbsoluteNet=abs(sum(a$Error)),
                 SumAbsolute=sum(a$AbsoluteError),WorstAY=a$AY[j],WorstError=a$Error[j])
    }))
  }
  agg <- rbind(collapse(by_year,"All"),collapse(subset(by_year,Age<=2),"Youngest2"))
  rownames(agg) <- NULL
  list(by_year=by_year,summary=agg)
}
