---
type: Decision
id: DEC-443
title: 'CE-309: the whole gate is not forced after N targeted closes; the engine nags instead (or a 24h buffer after N closes)'
actor: owner
decided: 2026-12-12
session: 2026-12-12c
decision_status: ACCEPTED
body_sha: sha256:15a75e633b191727be8d1654ed1412cdde3876aba2b1b757c57311d0bdb485d1
---

Full gate can't be put off forever - agree but let's have the set number of closes and then a set period of time after that number of closes, maybe 24h of buffer? And the engine can be naggy about it during the buffer, or don't force the gate but just nag constantly, that might be a better idea since sometimes I want to get a lot of small things done and the sum total is tiny
