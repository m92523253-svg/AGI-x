---------------- MODULE PrometheusLoop ----------------
EXTENDS Naturals, FiniteSets, Sequences, TLC

CONSTANTS Workers, MaxCycles
ASSUME Workers # {} /\ MaxCycles \in Nat /\ MaxCycles >= 1

VARIABLES enabled, owner, token, nextSeq, cycleStatus, committedToken
vars == <<enabled, owner, token, nextSeq, cycleStatus, committedToken>>

Init ==
  /\ enabled = FALSE
  /\ owner = "NONE"
  /\ token = 0
  /\ nextSeq = 1
  /\ cycleStatus = <<>>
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
  /\ nextSeq <= MaxCycles
  /\ w \in Workers
  /\ owner = "NONE"
  /\ owner' = w
  /\ token' = token + 1
  /\ nextSeq' = nextSeq + 1
  /\ cycleStatus' = Append(cycleStatus, "RUNNING")
  /\ UNCHANGED <<enabled, committedToken>>

Finish(w, t) ==
  /\ owner = w
  /\ token = t
  /\ Len(cycleStatus) = nextSeq - 1
  /\ Len(cycleStatus) > 0
  /\ cycleStatus[Len(cycleStatus)] = "RUNNING"
  /\ owner' = "NONE"
  /\ cycleStatus' = [cycleStatus EXCEPT ![Len(cycleStatus)] = "COMPLETED"]
  /\ committedToken' = t
  /\ UNCHANGED <<enabled, token, nextSeq>>

Next ==
  \/ Resume
  \/ Pause
  \/ \E w \in Workers : Claim(w)
  \/ \E w \in Workers, t \in 0..token : Finish(w,t)

TypeOK ==
  /\ enabled \in BOOLEAN
  /\ owner \in Workers \cup {"NONE"}
  /\ token \in 0..MaxCycles
  /\ nextSeq \in 1..(MaxCycles + 1)
  /\ cycleStatus \in Seq({"RUNNING","COMPLETED"})
  /\ committedToken \in 0..token

SingleOwner == owner \in Workers \cup {"NONE"}
MonotonicFence == committedToken <= token
SequenceConsistent == Len(cycleStatus) = nextSeq - 1
LeaseConsistent ==
  owner = "NONE"
  \/ (Len(cycleStatus) > 0 /\ cycleStatus[Len(cycleStatus)] = "RUNNING")
NoUnownedRunning ==
  owner # "NONE" \/ \A i \in 1..Len(cycleStatus): cycleStatus[i] # "RUNNING"

Spec == Init /\ [][Next]_vars
=============================================================================
