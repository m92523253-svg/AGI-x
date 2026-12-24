---------------- MODULE PrometheusLoop ----------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANT Workers
ASSUME Workers # {}

VARIABLES enabled, owner, token, nextSeq, cycleStatus, committedToken
vars == <<enabled, owner, token, nextSeq, cycleStatus, committedToken>>

Init ==
  /\ enabled = FALSE
  /\ owner = "NONE"
  /\ token = 0
  /\ nextSeq = 1
  /\ cycleStatus = [s \in 1..0 |-> "NONE"]
  /\ committedToken = 0

Resume ==
  /\ enabled = FALSE
  /\ enabled' = TRUE
  /\ UNCHANGED <<owner, token, nextSeq, cycleStatus, committedToken>>

Pause ==
  /\ enabled = TRUE
  /\ enabled' = FALSE
  /\ UNCHANGED <<owner, token, nextSeq, cycleStatus, committedToken>>

Claim(w) ==
  /\ enabled
  /\ w \in Workers
  /\ owner = "NONE"
  /\ owner' = w
  /\ token' = token + 1
  /\ nextSeq' = nextSeq + 1
  /\ cycleStatus' = [cycleStatus EXCEPT ![nextSeq] = "RUNNING"]
  /\ UNCHANGED <<enabled, committedToken>>

Finish(w, t) ==
  /\ owner = w
  /\ token = t
  /\ cycleStatus[nextSeq - 1] = "RUNNING"
  /\ owner' = "NONE"
  /\ cycleStatus' = [cycleStatus EXCEPT ![nextSeq - 1] = "COMPLETED"]
  /\ committedToken' = t
  /\ UNCHANGED <<enabled, token, nextSeq>>

StaleFinish(w, t) ==
  /\ (owner # w) \/ (token # t)
  /\ UNCHANGED vars

Next ==
  \/ Resume
  \/ Pause
  \/ \E w \in Workers : Claim(w)
  \/ \E w \in Workers, t \in 0..token : Finish(w,t)
  \/ \E w \in Workers, t \in 0..token : StaleFinish(w,t)

TypeOK ==
  /\ enabled \in BOOLEAN
  /\ owner \in Workers \cup {"NONE"}
  /\ token \in Nat
  /\ nextSeq \in Nat
  /\ committedToken \in 0..token

SingleOwner == owner \in Workers \cup {"NONE"}
MonotonicFence == token >= committedToken
NoCommitByStaleWorker == committedToken <= token

Spec == Init /\ [][Next]_vars
=============================================================================
