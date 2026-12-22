require_ok <- function(ok, why) {
  if (!isTRUE(ok)) stop(why, call. = FALSE)
}

load_square <- function(path = "data/raw/ppauto.rda") {
  env <- new.env(parent = emptyenv())
  require_ok(identical(load(path, envir = env), "ppauto"), "Unexpected dataset")
  x <- as.data.frame(env$ppauto)
  require_ok(nrow(x) == 14600L && ncol(x) == 13L && length(unique(x$GroupCode)) == 146L,
             "Unexpected Schedule P dimensions")
  x$Reserve1997 <- NULL
  validate_keys(x)
  x
}

validate_keys <- function(x) {
  key <- x[c("GroupCode", "AccidentYear", "Lag", "DevelopmentYear")]
  require_ok(!anyNA(key) && !anyDuplicated(key[1:3]), "Duplicate or missing keys")
  require_ok(all(x$AccidentYear %in% 1988:1997 & x$Lag %in% 1:10 &
                 x$AccidentYear + x$Lag - 1 == x$DevelopmentYear), "Invalid dates")
  require_ok(all(table(x$GroupCode) == 100L), "Incomplete square")
  invisible(TRUE)
}

snapshot <- function(x, cutoff) {
  require_ok(length(cutoff) == 1 && cutoff %in% 1995:1997, "Unsupported valuation")
  fields <- c("GroupCode","Company","Single","AccidentYear","DevelopmentYear","Lag",
              "DirectEP","CededEP","NetEP","CumulativePaid","CumulativeIncurred","IBNR")
  v <- x[x$DevelopmentYear <= cutoff, fields]
  v <- v[order(v$GroupCode,v$AccidentYear,v$Lag), ]
  rownames(v) <- NULL
  n <- cutoff - 1987L
  require_ok(all(v$AccidentYear + v$Lag - 1 == v$DevelopmentYear) &&
               all(v$AccidentYear %in% 1988:cutoff & v$Lag %in% 1:n) &&
               !anyDuplicated(v[c("GroupCode","AccidentYear","Lag")]) &&
               all(table(v$GroupCode) == n*(n+1)/2), "Invalid visible triangle")
  require_ok(!anyNA(v) && all(is.finite(as.matrix(v[setdiff(fields,"Company")]))) &&
               all(v$Single %in% 0:1), "Missing or non-finite input")
  require_ok(all(abs(v$DirectEP - v$CededEP - v$NetEP) <= 1), "Premium imbalance")
  ids <- unique(v[c("GroupCode","Company","Single")])
  require_ok(!anyDuplicated(ids$GroupCode), "Changing entity identity")
  ep <- unique(v[c("GroupCode","AccidentYear","NetEP","DirectEP","CededEP")])
  require_ok(nrow(ep) == nrow(ids)*n, "Premium varies across lags")
  v
}

choose_books <- function(v) {
  d <- v[v$Lag == 1 & v$Single == 1, ]
  totals <- aggregate(NetEP ~ GroupCode + Company, d, sum)
  eligible <- totals[!totals$GroupCode %in% d$GroupCode[d$NetEP <= 0], ]
  eligible <- eligible[order(-eligible$NetEP, eligible$GroupCode), ]
  require_ok(nrow(eligible) >= 2 && !anyDuplicated(tolower(trimws(eligible$Company))),
             "Insufficient or ambiguous single entities")
  list(Case = eligible$GroupCode[1], Peers = eligible$GroupCode[-1])
}

make_book <- function(v, ids) {
  require_ok(!anyDuplicated(ids) && length(ids) > 0 && all(ids %in% v$GroupCode),
             "Invalid book membership")
  d <- v[v$GroupCode %in% ids, ]
  years <- 1988:max(v$DevelopmentYear)
  n <- length(years)
  g <- aggregate(cbind(CumulativePaid, CumulativeIncurred, IBNR, NetEP) ~
                   AccidentYear + Lag, d, sum)
  triangle <- function(field) {
    a <- matrix(NA_real_, n, n, dimnames = list(years,paste0("D",seq_len(n))))
    a[cbind(match(g$AccidentYear,years),g$Lag)] <- g[[field]]
    require_ok(all(is.na(a) == (row(a)+col(a)>n+1L)), "Invalid missing cells")
    a
  }
  paid <- triangle("CumulativePaid")
  require_ok(all(paid[!is.na(paid)] >= 0), "Negative cumulative paid in selected book")
  inc <- triangle("CumulativeIncurred")
  bulk <- triangle("IBNR")
  premium <- triangle("NetEP")[,1]
  increments <- paid - cbind(0,paid[,-n,drop=FALSE])
  require_ok(all(premium>0) && all(rowSums(increments,na.rm=TRUE) ==
              paid[cbind(seq_len(n),n:1)]), "Increment reconciliation failed")
  list(years=years, paid=paid, increments=increments, incurred=inc, bulk=bulk,
       reported=inc-bulk, premium=unname(premium))
}
